"""
Loading cards from the collection and turning them into what the study page
shows. This module only depends on `anki`, not `aqt`, so it can run on a
background thread and be tested without the GUI.
"""

from __future__ import annotations

import os
import re
from typing import Any

from anki.cards import Card
from anki.collection import Collection, SearchNode
from anki.consts import MODEL_CLOZE
from anki.sound import AV_REF_RE, SoundOrVideoTag
from anki.utils import strip_html_media

# Anki's divider between the repeated front and the answer: <hr id=answer>,
# with or without quotes and possibly with other attributes
ANSWER_SPLIT_RE = re.compile(r"<hr\b[^>]*?\bid\s*=\s*[\"']?answer\b[^>]*>", re.I)
SOUND_RE = re.compile(r"\[sound:([^\]]+)\]")
TYPE_ANS_RE = re.compile(r"\[\[type:(?:(cloze|nc):)?([^\]]*)\]\]")
CLOZE_RE = re.compile(r"\{\{c\d+::(.*?)(?:::[^}]*)?\}\}", re.S)
FONT_FACE_RE = re.compile(r"@font-face\s*\{[^}]*\}", re.I)
IMPORT_RE = re.compile(r"@import\s+[^;]+;", re.I)


def build_search(col: Collection, deck_name: str, conf: dict[str, Any]) -> str:
    parts: list[str | SearchNode] = [SearchNode(deck=deck_name)]
    if not conf.get("include_suspended"):
        parts.append("-is:suspended")
    extra = (conf.get("search_filter") or "").strip()
    if extra:
        parts.append(extra)
    return col.build_search_string(*parts)


def _av_indices(text: str) -> list[int]:
    return [int(m.group(3)) for m in AV_REF_RE.finditer(text)]


def _field_audio(text: str) -> list[SoundOrVideoTag]:
    # basename only: never let a deck point the player at arbitrary paths
    return [SoundOrVideoTag(filename=os.path.basename(n)) for n in SOUND_RE.findall(text)]


def _type_answers(card: Card, text: str, answer_side: bool) -> str:
    """Replace {{type:Field}} placeholders.

    On the front they're removed (there's nothing to type into). On the back,
    Anki's reviewer shows the field through its typed-answer comparison, so
    with the placeholder simply removed a "type in the answer" card would have
    an empty back. Show the field's contents instead.
    """
    if not answer_side:
        return TYPE_ANS_RE.sub("", text)
    note = card.note()

    def repl(m: re.Match) -> str:
        kind, field = m.group(1), m.group(2)
        if kind == "cloze" or field not in note.keys():
            return ""  # cloze answers are already revealed in the text
        return f'<div class="qz-typed">{note[field]}</div>'

    return TYPE_ANS_RE.sub(repl, text)


def _clean(col: Collection, html: str) -> str:
    html = AV_REF_RE.sub("", html)
    html = SOUND_RE.sub("", html)
    return col.media.escape_media_filenames(html)


def _answer_only(answer: str, question: str) -> str:
    """The back of a card without the front repeated on it.

    Most back templates start with {{FrontSide}} and a divider; everything
    after the divider is the answer. Templates without the divider still
    repeat the front, so take it out where it appears. Otherwise Match would
    show the question on both tiles of a pair, and Flashcards would show it
    again on the back.
    """
    parts = ANSWER_SPLIT_RE.split(answer, maxsplit=1)
    if len(parts) > 1:
        return parts[1]
    q = question.strip()
    if q and q in answer:
        rest = answer.replace(q, "", 1)
        # drop a plain line or rule left between the two halves
        rest = re.sub(r"^\s*(?:<br\s*/?>|<hr[^>]*>|\s)+", "", rest, flags=re.I)
        if _visible(rest):
            return rest
    return answer


def _search_text(html: str) -> str:
    text = strip_html_media(_strip_cloze(html)).replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", text).strip()


def _visible(html: str) -> bool:
    return bool(re.sub(r"<[^>]+>|&nbsp;|\s", "", html)) or "<img" in html.lower()


def _strip_cloze(text: str) -> str:
    return CLOZE_RE.sub(r"\1", text)


def side_fields(conf: dict[str, Any], side: str) -> list[str]:
    """The fields chosen for one side ("front" or "back"). Several can be
    chosen; settings from before that hold a single name."""
    names = conf.get(f"{side}_fields")
    if isinstance(names, list):
        return [str(n) for n in names if n]
    one = conf.get(f"{side}_field") or ""
    return [one] if one else []


def deck_content(conf: dict[str, Any], deck_name: str) -> dict[str, Any]:
    """This deck's card content settings: templates, or which fields go on
    each side. Kept per deck, since decks have different fields; a deck
    without its own settings uses the last ones chosen anywhere."""
    saved = (conf.get("deck_content") or {}).get(deck_name)
    if isinstance(saved, dict):
        return {
            "content_mode": "fields" if saved.get("mode") == "fields" else "templates",
            "front_fields": side_fields({"front_fields": saved.get("front")}, "front"),
            "back_fields": side_fields({"back_fields": saved.get("back")}, "back"),
        }
    return {
        "content_mode": "fields" if conf.get("content_mode") == "fields" else "templates",
        "front_fields": side_fields(conf, "front"),
        "back_fields": side_fields(conf, "back"),
    }


def _fields_html(note: Any, names: list[str]) -> str:
    """The chosen fields of a note, each in its own block, empty ones left out."""
    return "".join(
        f'<div class="qz-field">{note[n]}</div>' for n in names if _visible(note[n]) or SOUND_RE.search(note[n])
    )


def card_payload(
    col: Collection, card: Card, conf: dict[str, Any]
) -> tuple[dict, dict, bool]:
    """Return (data for the page, audio tags kept in Python, whether the
    chosen fields were used) for one card."""
    note = card.note()
    notetype = card.note_type()
    keys = note.keys()
    front = [n for n in side_fields(conf, "front") if n in keys]
    back = [n for n in side_fields(conf, "back") if n in keys]

    used_fields = conf.get("content_mode") == "fields" and bool(front) and bool(back)
    if used_fields:
        q_raw, a_raw = _fields_html(note, front), _fields_html(note, back)
        q_audio, a_audio = _field_audio(q_raw), _field_audio(a_raw)
        q_html = _clean(col, _strip_cloze(q_raw))
        a_html = _clean(col, _strip_cloze(a_raw))
        q_label, a_label = ", ".join(front), ", ".join(back)
    else:
        out = card.render_output(reload=True)
        q_text = out.question_text
        a_text = _answer_only(out.answer_text, q_text)
        q_audio = [out.question_av_tags[i] for i in _av_indices(q_text) if i < len(out.question_av_tags)]
        a_audio = [out.answer_av_tags[i] for i in _av_indices(a_text) if i < len(out.answer_av_tags)]
        q_html = _clean(col, _type_answers(card, q_text, False))
        a_html = _clean(col, _type_answers(card, a_text, True))
        q_label, a_label = "Front", "Back"

    data = {
        "id": card.id,
        "nid": card.nid,
        "ord": card.ord,
        "css": str(notetype["id"]),
        "q": q_html,
        "a": a_html,
        "qLabel": q_label,
        "aLabel": a_label,
        "qAudio": bool(q_audio),
        "aAudio": bool(a_audio),
        # plain text of each note field and the tags, for searching in the card picker
        "fields": {name: _search_text(note[name]) for name in keys},
        "tags": " ".join(note.tags),
    }
    return data, {"q": q_audio, "a": a_audio}, used_fields


def _new_position(card: Card) -> int | None:
    """Anki's new-card position: what Browse → Reposition sets. A card still
    new has it as its due number; a studied card remembers the position it
    had (Anki 2.1.50 and later), older studied cards don't know it."""
    if card.type == 0:  # new
        return card.odue if card.odid else card.due
    return getattr(card, "original_position", None)


def order_cards(cards: list[Card]) -> list[Card]:
    """Cards in Anki's new-card order, so repositioning in Browse changes the
    order here too. A card whose position isn't known keeps its place among
    the cards created around it."""
    cards.sort(key=lambda c: (c.nid, c.ord))  # creation order first
    keyed = []
    last = -(10**12)
    for i, card in enumerate(cards):
        pos = _new_position(card)
        if pos is None:
            pos = last  # just after the card created before it
        else:
            last = pos
        keyed.append((pos, i, card))
    keyed.sort(key=lambda t: (t[0], t[1]))
    return [card for _, _, card in keyed]


def collect_cards(col: Collection, deck_name: str, conf: dict[str, Any]) -> dict:
    conf = {**conf, **deck_content(conf, deck_name)}
    query = build_search(col, deck_name, conf)
    cards = [col.get_card(cid) for cid in col.find_cards(query)]
    if (conf.get("study") or {}).get("anki_order"):
        cards = order_cards(cards)  # Options → Follow Anki's card order
    else:
        cards.sort(key=lambda c: (c.nid, c.ord))  # the order notes were added

    if conf.get("one_card_per_note"):
        # Each cloze card has different content, so only collapse siblings of
        # standard note types (e.g. a "Basic (and reversed)" pair).
        seen: set[int] = set()
        unique = []
        for card in cards:
            if card.note_type()["type"] == MODEL_CLOZE:
                unique.append(card)
            elif card.nid not in seen:
                seen.add(card.nid)
                unique.append(card)
        cards = unique

    out_cards: list[dict] = []
    css_by_type: dict[str, str] = {}
    audio: dict[int, dict[str, list]] = {}
    fallbacks = 0
    use_fields = conf.get("content_mode") == "fields"

    field_nids: set[int] = set()
    for card in cards:
        if card.nid in field_nids:
            continue  # sibling of a note already shown by its fields: identical
        notetype = card.note_type()
        key = str(notetype["id"])
        if key not in css_by_type:
            css_by_type[key] = notetype.get("css", "")
        data, tags, used_fields = card_payload(col, card, conf)
        if used_fields:
            field_nids.add(card.nid)
        elif use_fields:
            fallbacks += 1
        if tags["q"] or tags["a"]:
            audio[card.id] = tags
        out_cards.append(data)

    field_names: list[str] = []
    for mid in css_by_type:
        for fld in (col.models.get(int(mid)) or {}).get("flds", []):
            if fld["name"] not in field_names:
                field_names.append(fld["name"])

    return {
        "cards": out_cards,
        "fieldNames": field_names,
        "css": {k: IMPORT_RE.sub("", v) for k, v in css_by_type.items()},
        "documentCss": document_css(css_by_type.values()),
        "audio": audio,
        "fallbacks": fallbacks,
    }


def document_css(sheets: Any) -> str:
    """Rules that must live in the main document rather than per card.

    Fonts declared inside a shadow root are ignored by the browser, and
    @import is only valid at the top of a stylesheet, so both are lifted out
    of the note types' CSS and placed in the page head.
    """
    imports: list[str] = []
    faces: list[str] = []
    for css in sheets:
        for rule in IMPORT_RE.findall(css):
            if rule not in imports:
                imports.append(rule)
        for rule in FONT_FACE_RE.findall(css):
            if rule not in faces:
                faces.append(rule)
    return "\n".join(imports + faces)
