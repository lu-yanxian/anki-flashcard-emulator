"""
Anki Flashcard Emulator.

Opens any deck as Quizlet-style study modes: Flashcards (flip and sort into
"Know" / "Still learning"), Learn (adaptive multiple choice, then typed
answers), Write (typed answers) and Match (a timed matching game), with a card
picker for choosing which cards a session uses.

Nothing here touches Anki's scheduling: reviews, due dates and stats are left
exactly as they were. The only change it can make to your collection is the
optional "still learning" tag, which you turn on in Options.
"""

from __future__ import annotations

import copy
import json
import os
import time
from typing import Any

from anki.collection import Collection, OpChanges
from anki.utils import ids2str
from aqt import dialogs, gui_hooks, mw
from aqt.operations import CollectionOp, QueryOp
from aqt.qt import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QKeyEvent,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QRadioButton,
    QVBoxLayout,
    QTimer,
    QWidget,
    Qt,
    qconnect,
)
from aqt.sound import av_player
from aqt.utils import restoreGeom, saveGeom, showWarning, tooltip
from aqt.webview import AnkiWebView

from . import stats as qstats
from .cards import build_search, card_payload, collect_cards, deck_content

ADDON_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(ADDON_DIR, "web")
USER_DIR = os.path.join(ADDON_DIR, "user_files")
MODULE = __name__

DEFAULTS: dict[str, Any] = {
    "last_deck": "",
    "content_mode": "templates",
    "front_field": "",
    "back_field": "",
    "front_fields": [],
    "back_fields": [],
    "deck_content": {},
    "search_filter": "",
    "one_card_per_note": True,
    "include_suspended": False,
    "tag_name": "quizlet::still-learning",
    "study": {
        "anki_order": False,
        "shuffle": False,
        "start_side": "front",
        "track_progress": True,
        "starred_only": False,
        "front_size": 180,
        "back_size": 140,
        "mode": "flashcards",
        "match_pairs": 6,
        "choose_on_open": True,
        "autoplay_audio": False,
        "theme": "classic",
        "effects": {},
        "sapporo_dark": False,
        "learn_types": "both",
        "any_line": True,
        "auto_advance": True,
        "tag_still_learning": False,
        "track_stats": True,
        "add_from": "last",
        "add_random": False,
        "shortcuts": True,
        "clock_visible": True,
        "clock_pause_picker": True,
        "clock_minutes": 25,
        "search_in": "",
        "fit_text": True,
        "fit_floor": 70,
        "fit_sides": "both",
    },
}

# Keep open viewers alive (Qt would otherwise garbage-collect them).
_open_viewers: list["FlashcardViewer"] = []


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------


def get_config() -> dict[str, Any]:
    conf = copy.deepcopy(DEFAULTS)
    stored = mw.addonManager.getConfig(MODULE) or {}
    for key, value in stored.items():
        if key == "study" and isinstance(value, dict):
            conf["study"].update(value)
        else:
            conf[key] = value
    return conf


def write_config(conf: dict[str, Any]) -> None:
    mw.addonManager.writeConfig(MODULE, conf)


def set_deck_content(conf: dict[str, Any], deck_name: str, mode: str, front: list, back: list) -> None:
    """Remember a deck's card content, and make it the default for decks
    that haven't been given their own."""
    entry = {"mode": mode}
    if front:
        entry["front"] = list(front)
    if back:
        entry["back"] = list(back)
    old = conf.get("deck_content") or {}
    conf["deck_content"] = {**old, deck_name: entry}
    conf["content_mode"] = mode
    if front:
        conf["front_fields"] = list(front)
    if back:
        conf["back_fields"] = list(back)


# ---------------------------------------------------------------------------
# Saved data: stars, selections, best Match times
#
# Card and deck ids are only unique within one collection, so everything is
# kept per Anki profile (user_files/<profile>/...). Selections and best times
# are keyed by deck id so they survive renaming a deck.
# ---------------------------------------------------------------------------


def _profile_dir() -> str:
    name = (mw.pm.name if mw.pm else None) or "default"
    safe = "".join(ch if ch.isalnum() or ch in " -_." else "_" for ch in name).strip() or "default"
    return os.path.join(USER_DIR, safe)


def _read_json(name: str) -> dict:
    for path in (os.path.join(_profile_dir(), name), os.path.join(USER_DIR, name)):
        # second path: files written by the first version, before profiles
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            return {}
    return {}


def _write_json(name: str, data: dict) -> None:
    folder = _profile_dir()
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _deck_entry(data: dict, did: int, deck_name: str) -> Any:
    return data.get(str(did), data.get(deck_name))


def load_stars() -> set[int]:
    try:
        return {int(c) for c in _read_json("stars.json").get("cids", [])}
    except (ValueError, TypeError):
        return set()


def save_stars(stars: set[int]) -> None:
    _write_json("stars.json", {"cids": sorted(stars)})


def load_selection(did: int, deck_name: str) -> list[int]:
    ids = _deck_entry(_read_json("selections.json"), did, deck_name)
    try:
        return [int(i) for i in ids] if isinstance(ids, list) else []
    except (ValueError, TypeError):
        return []


def load_side_set(did: int) -> dict:
    """The card picker's second set: which set is in use ("main" or "side")
    and the cards of the other one, kept aside until you switch back."""
    entry = _read_json("sidesets.json").get(str(did))
    if not isinstance(entry, dict):
        return {"active": "main", "other": []}
    try:
        other = [int(i) for i in entry.get("other") or []]
    except (ValueError, TypeError):
        other = []
    return {"active": "side" if entry.get("active") == "side" else "main", "other": other}


def save_side_set(did: int, active: str, other: list[int]) -> None:
    data = _read_json("sidesets.json")
    if active == "main" and not other:
        data.pop(str(did), None)  # nothing kept aside
    else:
        data[str(did)] = {"active": active, "other": sorted(set(other))}
    _write_json("sidesets.json", data)


def save_selection(did: int, deck_name: str, cids: list[int]) -> None:
    data = _read_json("selections.json")
    data.pop(deck_name, None)
    if cids:
        data[str(did)] = sorted(set(cids))
    else:
        data.pop(str(did), None)
    _write_json("selections.json", data)


def load_match_best(did: int, deck_name: str) -> dict[str, float]:
    entry = _deck_entry(_read_json("match_best.json"), did, deck_name)
    if not isinstance(entry, dict):
        return {}
    try:
        return {str(k): float(v) for k, v in entry.items()}
    except (ValueError, TypeError):
        return {}


def save_match_best(did: int, deck_name: str, pairs: str, seconds: float) -> None:
    data = _read_json("match_best.json")
    entry = load_match_best(did, deck_name)
    old = entry.get(pairs)
    if old is None or seconds < old:
        entry[pairs] = seconds
        data.pop(deck_name, None)
        data[str(did)] = entry
        _write_json("match_best.json", data)


def load_match_history(did: int) -> list:
    entry = _read_json("match_history.json").get(str(did), [])
    return [e for e in entry if isinstance(e, list) and len(e) == 3] if isinstance(entry, list) else []


def add_match_history(did: int, pairs: int, seconds: float) -> None:
    data = _read_json("match_history.json")
    entry = load_match_history(did)
    entry.append([pairs, seconds, int(time.time())])
    data[str(did)] = entry[-40:]
    _write_json("match_history.json", data)


SIZE_KEYS = ("front_size", "back_size")


def load_deck_sizes(did: int) -> dict:
    entry = _read_json("deck_sizes.json").get(str(did))
    if not isinstance(entry, dict):
        return {}
    out = {}
    for key, lo, hi in (("front_size", 60, 500), ("back_size", 60, 500)):
        try:
            out[key] = min(hi, max(lo, int(entry[key])))
        except (KeyError, ValueError, TypeError):
            pass
    return out


def save_deck_sizes(did: int, sizes: dict) -> None:
    data = _read_json("deck_sizes.json")
    data[str(did)] = {k: int(sizes[k]) for k in SIZE_KEYS if k in sizes}
    _write_json("deck_sizes.json", data)


def load_session(did: int) -> dict | None:
    entry = _read_json("sessions.json").get(str(did))
    return entry if isinstance(entry, dict) else None


def save_session(did: int, session: dict | None) -> None:
    data = _read_json("sessions.json")
    if session:
        session["ts"] = int(time.time())
        data[str(did)] = session
    else:
        data.pop(str(did), None)
    _write_json("sessions.json", data)


# Per-card results across sessions: {cid: [misses, times seen, correct streak, ever learned,
# day forgotten (only while it needs review)]}
def load_history() -> dict[str, list]:
    data = _read_json("history.json").get("cards", {})
    return data if isinstance(data, dict) else {}


def save_history(cards: dict[str, list]) -> None:
    _write_json("history.json", {"cards": cards})


# Daily statistics: {"days": {date: {deck id: counters}}} (see stats.py)
STATS_VERSION = 2


def _stats_days() -> dict:
    """The stored daily statistics, brought up to date. Version 1 (v1.24)
    counted a card forgotten and then reviewed under both Forgotten and
    Reviewed; from version 2 a reviewed card comes off the Forgotten count.
    Forgotten was only recorded from v1.24, so on any day with both, the
    reviews are taken off the forgotten count once."""
    data = _read_json("stats.json")
    days = data.get("days") if isinstance(data.get("days"), dict) else {}
    if data.get("v", 1) < STATS_VERSION:
        for decks in days.values():
            for rec in decks.values():
                if isinstance(rec, dict) and rec.get("f") and rec.get("r"):
                    rec["f"] = max(0, rec["f"] - rec["r"])
        _write_json("stats.json", {"v": STATS_VERSION, "days": days})
    return days


def load_stats() -> dict:
    return _stats_days()


def add_stats(delta: dict) -> None:
    if not delta:
        return
    days = _stats_days()
    _write_json("stats.json", {"v": STATS_VERSION, "days": qstats.merge_delta(days, delta)})


def load_celebrated(did: int) -> int:
    try:
        return int(_read_json("celebrations.json").get(str(did), 0))
    except (ValueError, TypeError):
        return 0


def save_celebrated(did: int, total: int) -> None:
    data = _read_json("celebrations.json")
    data[str(did)] = int(total)
    _write_json("celebrations.json", data)


def stats_for(deck_id: int | None, conf: dict[str, Any]) -> dict:
    deck_name = mw.col.decks.name_if_exists(deck_id) if deck_id else ""
    return qstats.build_stats(
        mw.col, load_stats(), load_history(), deck_id or None,
        include_suspended=bool(conf.get("include_suspended")),
        match_best=load_match_best(deck_id, deck_name) if deck_id else None,
        tracking=bool(conf["study"].get("track_stats", True)),
        celebrated=load_celebrated(deck_id) if deck_id else 0,
    )


# ---------------------------------------------------------------------------
# Setup dialog
# ---------------------------------------------------------------------------


class SetupDialog(QDialog):
    def __init__(self, preselect_deck_id: int | None = None) -> None:
        super().__init__(mw)
        self.setWindowTitle("Flashcard Emulator")
        self.setMinimumWidth(460)
        self.conf = get_config()

        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)

        self.deck_combo = QComboBox()
        decks = mw.col.decks.all_names_and_ids(skip_empty_default=True, include_filtered=True)
        self.deck_names = [d.name for d in decks]
        self.deck_combo.addItems(self.deck_names)
        target = None
        if preselect_deck_id:
            target = mw.col.decks.name_if_exists(preselect_deck_id)
        target = target or self.conf.get("last_deck") or mw.col.decks.current()["name"]
        if target in self.deck_names:
            self.deck_combo.setCurrentIndex(self.deck_names.index(target))
        form.addRow("Deck", self.deck_combo)

        self.search_edit = QLineEdit(self.conf.get("search_filter", ""))
        self.search_edit.setPlaceholderText("Optional, e.g. tag:lesson3 or -is:new")
        form.addRow("Extra search", self.search_edit)

        self.one_per_note = QCheckBox("One card per note (skip reverse / sibling cards)")
        self.one_per_note.setChecked(bool(self.conf["one_card_per_note"]))
        self.include_susp = QCheckBox("Include suspended cards")
        self.include_susp.setChecked(bool(self.conf["include_suspended"]))
        form.addRow("", self.one_per_note)
        form.addRow("", self.include_susp)

        self.mode_templates = QRadioButton("Show cards as Anki renders them (templates)")
        self.mode_fields = QRadioButton("Pick the fields for each side")
        group = QButtonGroup(self)
        group.addButton(self.mode_templates)
        group.addButton(self.mode_fields)
        self.mode_templates.setChecked(True)
        mode_box = QVBoxLayout()
        mode_box.addWidget(self.mode_templates)
        mode_box.addWidget(self.mode_fields)
        mode_widget = QWidget()
        mode_widget.setLayout(mode_box)
        mode_box.setContentsMargins(0, 0, 0, 0)
        form.addRow("Card content", mode_widget)

        # several fields can go on each side: tick them
        self.front_list = QListWidget()
        self.back_list = QListWidget()
        fields_row = QHBoxLayout()
        for label, lst in (("Front", self.front_list), ("Back", self.back_list)):
            lst.setMaximumHeight(110)
            col_box = QVBoxLayout()
            col_box.addWidget(QLabel(label))
            col_box.addWidget(lst)
            fields_row.addLayout(col_box, 1)
        self.fields_widget = QWidget()
        self.fields_widget.setLayout(fields_row)
        fields_row.setContentsMargins(0, 0, 0, 0)
        form.addRow("", self.fields_widget)

        self.note_label = QLabel(
            "Study sessions here don't affect Anki's scheduling or review history."
        )
        self.note_label.setWordWrap(True)
        self.note_label.setStyleSheet("color: gray;")
        layout.addWidget(self.note_label)

        buttons = QDialogButtonBox()
        self.start_btn = buttons.addButton("Start", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(QDialogButtonBox.StandardButton.Cancel)
        qconnect(buttons.accepted, self.accept)
        qconnect(buttons.rejected, self.reject)
        layout.addWidget(buttons)

        qconnect(self.deck_combo.currentIndexChanged, lambda _: self.refresh_fields())
        qconnect(self.mode_fields.toggled, lambda _: self.update_enabled())
        self.refresh_fields()
        self.update_enabled()

    def refresh_fields(self) -> None:
        col = mw.col
        deck_name = self.deck_combo.currentText()
        content = deck_content(self.conf, deck_name)  # remembered per deck
        if content["content_mode"] == "fields":
            self.mode_fields.setChecked(True)
        else:
            self.mode_templates.setChecked(True)
        did = col.decks.id_for_name(deck_name)
        names: list[str] = []
        if did:
            dids = col.decks.deck_and_child_ids(did)
            mids = col.db.list(
                "select distinct n.mid from cards c join notes n on c.nid = n.id "
                f"where c.did in {ids2str(dids)} or c.odid in {ids2str(dids)}"
            )
            for mid in mids:
                notetype = col.models.get(mid)
                if not notetype:
                    continue
                for fld in notetype["flds"]:
                    if fld["name"] not in names:
                        names.append(fld["name"])
        for lst, saved, default_idx in (
            (self.front_list, content["front_fields"], 0),
            (self.back_list, content["back_fields"], 1),
        ):
            chosen = [n for n in saved if n in names]
            if not chosen and len(names) > default_idx:
                chosen = [names[default_idx]]
            lst.clear()
            for name in names:
                item = QListWidgetItem(name)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if name in chosen else Qt.CheckState.Unchecked)
                lst.addItem(item)

    @staticmethod
    def _checked(lst: QListWidget) -> list[str]:
        return [
            lst.item(i).text()
            for i in range(lst.count())
            if lst.item(i).checkState() == Qt.CheckState.Checked
        ]

    def update_enabled(self) -> None:
        self.fields_widget.setEnabled(self.mode_fields.isChecked())

    def accept(self) -> None:
        deck_name = self.deck_combo.currentText()
        if not deck_name:
            return
        conf = self.conf
        conf["last_deck"] = deck_name
        conf["search_filter"] = self.search_edit.text().strip()
        conf["one_card_per_note"] = self.one_per_note.isChecked()
        conf["include_suspended"] = self.include_susp.isChecked()
        mode = "fields" if self.mode_fields.isChecked() else "templates"
        front, back = self._checked(self.front_list), self._checked(self.back_list)
        if mode == "fields" and not (front and back):
            showWarning("Tick at least one field for the front and one for the back.", parent=self)
            return
        set_deck_content(conf, deck_name, mode, front, back)
        try:
            build_search(mw.col, deck_name, conf)
        except Exception as err:  # invalid search syntax
            showWarning(f"The extra search couldn't be read:\n{err}", parent=self)
            return
        write_config(conf)
        super().accept()
        start_session(deck_name, conf)


# ---------------------------------------------------------------------------
# Viewer window
# ---------------------------------------------------------------------------


def _read_web(name: str) -> str:
    with open(os.path.join(WEB_DIR, name), encoding="utf-8") as f:
        return f.read()


def _json_for_script(data: Any) -> str:
    # Safe to embed inside <script>: no "</script>" or HTML comment openers.
    return (
        json.dumps(data, ensure_ascii=False)
        .replace("</", "<\\/")
        .replace("<!--", "<\\u0021--")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


class FlashcardViewer(QDialog):
    GEOM_KEY = "quizlet_emulator_viewer"

    def __init__(
        self, deck_name: str, payload: dict, conf: dict[str, Any], open_stats: bool = False
    ) -> None:
        super().__init__(None, Qt.WindowType.Window)
        self.silentlyClose = True  # let Anki close it when the profile unloads
        self.conf = conf
        self._closed = False
        self._switching = False

        # results history, saved in the background
        self.history = load_history()
        self._hist_timer = QTimer(self)
        self._hist_timer.setSingleShot(True)
        qconnect(self._hist_timer.timeout, self._save_history)

        # daily statistics, added up here and written with the history
        self._stat_delta: dict[str, dict[str, dict]] = {}

        # optional "still learning" tag: desired state per note, applied in batches
        self._tag_want: dict[int, bool] = {}
        self._tag_timer = QTimer(self)
        self._tag_timer.setSingleShot(True)
        qconnect(self._tag_timer.timeout, self._flush_tags)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.web = AnkiWebView(parent=self, title="quizlet_emulator")
        self.web.set_bridge_command(self.on_bridge, self)
        layout.addWidget(self.web)

        self.resize(1000, 760)
        restoreGeom(self, self.GEOM_KEY)

        self._load(deck_name, payload, open_stats=open_stats)
        _open_viewers.append(self)
        self.show()
        self.activateWindow()

    def _load(
        self, deck_name: str, payload: dict, open_stats: bool = False, clock: Any = None
    ) -> None:
        """Show a deck in this window: on opening, and again when switching decks."""
        conf = self.conf
        self.setWindowTitle(f"Flashcard Emulator: {deck_name}")
        self.deck_name = deck_name
        self.deck_id = int(mw.col.decks.id_for_name(deck_name) or 0)
        self.audio: dict[int, dict[str, list]] = payload.pop("audio")
        self.loaded_ids = {c["id"] for c in payload["cards"]}
        self.cards_by_id = {c["id"]: c for c in payload["cards"]}
        self.edited: set[int] = set()  # cards opened in Browse from here
        # undo only reaches back within the deck on screen
        self._hist_undo: dict[int, Any] = {}
        self._stat_undo: dict[int, tuple] = {}
        self._tag_undo: dict[int, Any] = {}
        self._session_days: set[str] = set()  # a switched-to deck counts a session of its own

        data = {
            "deckName": deck_name,
            "decks": [
                d.name
                for d in mw.col.decks.all_names_and_ids(skip_empty_default=True, include_filtered=True)
            ],
            "openStats": open_stats,
            "content": deck_content(conf, deck_name),
            "fieldNames": payload.get("fieldNames", []),
            "clock": clock,
            "cards": payload["cards"],
            "css": payload["css"],
            "night": False,  # set by the chosen theme (viewer.js applyTheme)
            "settings": conf["study"],
            "stars": sorted(load_stars() & self.loaded_ids),
            "matchBest": load_match_best(self.deck_id, deck_name),
            "selection": [
                cid for cid in load_selection(self.deck_id, deck_name) if cid in self.loaded_ids
            ],
            "history": {
                str(cid): self.history[str(cid)] for cid in self.loaded_ids if str(cid) in self.history
            },
            "session": load_session(self.deck_id),
            "sideSet": load_side_set(self.deck_id),
            "deckSizes": load_deck_sizes(self.deck_id),
            "matchHistory": load_match_history(self.deck_id),
            "tagName": conf.get("tag_name") or DEFAULTS["tag_name"],
            "baseUrl": mw.serverURL(),
            "mathjax": True,
            "documentCss": payload["documentCss"],
        }
        font_base = f"/_addons/{mw.addonManager.addonFromModule(MODULE)}/web/fonts/"
        head = (
            f"<style>{payload['documentCss']}</style>"
            f"<style>{_read_web('fonts/fonts.css').replace('__FONTBASE__', font_base)}</style>"
            f"<style>{_read_web('viewer.css')}</style>"
            f"<style>{_read_web('themes.css')}</style>"
            f"<style>{_read_web('stats.css')}</style>"
        )
        body = (
            _read_web("viewer.html")
            + f"<script>window.QZ_DATA = {_json_for_script(data)};</script>"
            + "".join(
                f"<script>{_read_web(name)}</script>"
                for name in ("hanzi_fold.js", "answers.js", "study.js", "effects.js", "stats.js", "viewer.js")
            )
        )
        self.web.stdHtml(body, css=[], js=[], head=head, context=self, default_css=False)
        # keys go to the page straight away, also after switching decks
        self.web.setFocus()

    def _set_content(self, mode: str, front: list[str], back: list[str]) -> None:
        """Options → Card content: show this deck's cards with their templates
        or with the chosen fields, and redraw every loaded card in place."""
        if mode == "fields" and not (front and back):
            return
        set_deck_content(self.conf, self.deck_name, mode, front, back)
        saved = get_config()
        set_deck_content(saved, self.deck_name, mode, front, back)
        write_config(saved)
        conf = {**self.conf, **deck_content(self.conf, self.deck_name)}
        ids = list(self.cards_by_id)

        def op(col: Collection) -> tuple[list[dict], dict, int]:
            updates, audio, fallbacks = [], {}, 0
            for cid in ids:
                try:
                    card = col.get_card(cid)
                except Exception:  # deleted since
                    continue
                data, tags, used = card_payload(col, card, conf)
                if mode == "fields" and not used:
                    fallbacks += 1
                updates.append(data)
                audio[cid] = tags
            return updates, audio, fallbacks

        def on_done(result: tuple[list[dict], dict, int]) -> None:
            if self._closed:
                return
            updates, audio, fallbacks = result
            self.audio.update(audio)
            self.cards_by_id.update({u["id"]: u for u in updates})
            self.web.eval(
                f"window.qzUpdateCards && window.qzUpdateCards({_json_for_script(updates)});"
                f"window.qzContentApplied && window.qzContentApplied({fallbacks});"
            )

        QueryOp(parent=self, op=op, success=on_done).run_in_background()

    def _switch_deck(self, deck_name: str, clock: Any, reload: bool = False) -> None:
        """Load another deck in this window. The extra search from the setup
        window belonged to the old deck, so the new one shows all its cards.
        With reload, load this same deck again (e.g. in a new card order),
        keeping its search."""

        def failed(msg: str) -> None:
            self._switching = False
            if not self._closed:
                self.web.eval(f"window.qzSwitchFailed && window.qzSwitchFailed({_json_for_script(msg)});")

        if self._switching:
            return
        if not mw.col.decks.id_for_name(deck_name):
            failed("That deck no longer exists.")
            return
        self._switching = True
        # save everything from the deck being left, as closing the window would
        if self._hist_timer.isActive() or self._stat_delta:
            self._hist_timer.stop()
            self._save_history()
        if self._tag_timer.isActive():
            self._tag_timer.stop()
            self._flush_tags(now=True)
        av_player.stop_and_clear_queue()

        conf = copy.deepcopy(self.conf)
        if not reload:
            conf["search_filter"] = ""

        def on_done(payload: dict) -> None:
            if self._closed:
                return
            if not payload["cards"]:
                failed(f"No cards in {deck_name.split('::')[-1]}.")
                return
            self._switching = False
            if not reload:
                self.conf["search_filter"] = ""
                saved = get_config()
                saved["last_deck"] = deck_name
                saved["search_filter"] = ""
                write_config(saved)
            self._load(deck_name, payload, clock=clock)

        def on_fail(err: Exception) -> None:
            failed(f"Couldn't load that deck: {err}")

        QueryOp(
            parent=self,
            op=lambda col: collect_cards(col, deck_name, conf),
            success=on_done,
        ).failure(on_fail).run_in_background()

    # Messages from the page: "qz:<action>:<args>"
    def on_bridge(self, cmd: str) -> Any:
        if not cmd.startswith("qz:") or self._closed or not mw.col:
            return None
        _, action, arg = (cmd.split(":", 2) + [""])[:3]
        try:
            self._handle(action, arg)
        except (ValueError, TypeError, KeyError):
            pass  # malformed message from the page; ignore it
        return None

    def _handle(self, action: str, arg: str) -> None:
        if action == "settings":
            # text sizes are kept per deck (decksize), not in the shared settings
            new = {k: v for k, v in json.loads(arg).items() if k not in SIZE_KEYS}
            self.conf["study"].update(new)
            conf = get_config()
            conf["study"].update(new)
            write_config(conf)
        elif action == "star":
            cid_str, _, state = arg.partition(":")
            cid = int(cid_str)
            stars = load_stars()  # re-read in case another window changed it
            if state == "1":
                stars.add(cid)
            else:
                stars.discard(cid)
            save_stars(stars)
        elif action == "play":
            cid_str, _, side = arg.partition(":")
            tags = self.audio.get(int(cid_str), {}).get(side, [])
            if tags:
                av_player.play_tags(tags)
        elif action == "stopaudio":
            av_player.stop_and_clear_queue()
        elif action == "clockdone":
            QApplication.alert(self)  # flash the taskbar if the window isn't in front
        elif action == "matchbest":
            pairs, _, secs = arg.partition(":")
            save_match_best(self.deck_id, self.deck_name, str(int(pairs)), round(float(secs), 1))
        elif action == "selection":
            cids = [int(c) for c in json.loads(arg)]
            # keep chosen cards that this session's search didn't load
            kept = [
                c for c in load_selection(self.deck_id, self.deck_name) if c not in self.loaded_ids
            ]
            save_selection(self.deck_id, self.deck_name, kept + cids)
        elif action == "sideset":
            info = json.loads(arg)
            save_side_set(
                self.deck_id,
                "side" if info.get("active") == "side" else "main",
                [int(c) for c in info.get("other") or []],
            )
        elif action == "matchtime":
            pairs, _, secs = arg.partition(":")
            add_match_history(self.deck_id, int(pairs), round(float(secs), 1))
            self._bump(g=1)
        elif action == "content":
            info = json.loads(arg)
            self._set_content(
                "fields" if info.get("mode") == "fields" else "templates",
                [str(n) for n in info.get("front") or []],
                [str(n) for n in info.get("back") or []],
            )
        elif action == "reload":  # e.g. after changing the card order
            info = json.loads(arg)
            self._switch_deck(self.deck_name, info.get("clock"), reload=True)
        elif action == "switchdeck":
            info = json.loads(arg)
            self._switch_deck(str(info["deck"]), info.get("clock"))
        elif action == "studytime":
            self._bump(s=min(600.0, max(0.0, float(arg))))
        elif action == "stats":
            # "deck": the deck this window studies; "all"; or another deck's id
            deck = None if arg == "all" else int(arg) if arg.isdigit() else self.deck_id
            data = stats_for(deck, self.conf)
            self.web.eval(f"window.qzShowStats && window.qzShowStats({_json_for_script(data)});")
        elif action == "celebrated":
            # celebrated:<deck id>:<cards in the deck>
            did_s, _, total_s = arg.partition(":")
            save_celebrated(int(did_s), int(total_s))
        elif action == "decksize":
            save_deck_sizes(self.deck_id, json.loads(arg))
        elif action == "session":
            save_session(self.deck_id, json.loads(arg) if arg and arg != "null" else None)
        elif action == "result":
            # result:<cid>:<1 known | 0 missed>:<1 if the tag may come off>:<mode>
            cid_s, ok_s, untag_s, mode = (arg.split(":") + ["0", "0", ""])[:4]
            self._record(int(cid_s), ok_s == "1", untag_s == "1", mode)
        elif action == "unresult":
            self._unrecord(int(arg))
        elif action == "edit":
            cid = int(arg)
            self.edited.add(cid)
            dialogs.open("Browser", mw, search=(f"cid:{cid}",))

    # ---- results history and the optional tag

    def _tracking(self) -> bool:
        return bool(self.conf["study"].get("track_stats", True))

    def _bump(self, mode: str = "", sign: int = 1, date: str | None = None, **counters: float) -> None:
        """Add to today's statistics for this deck (written with the history)."""
        if not self._tracking() or not self.deck_id:
            return
        rec = self._stat_delta.setdefault(date or qstats.today(), {}).setdefault(str(self.deck_id), {})
        for key, n in counters.items():
            rec[key] = rec.get(key, 0) + sign * n
        if mode in qstats.MODES:
            modes = rec.setdefault("m", {})
            modes[mode] = modes.get(mode, 0) + sign
        self._hist_timer.start(1500)

    def _record(self, cid: int, ok: bool, untag: bool, mode: str = "") -> None:
        key = str(cid)
        prev = self.history.get(key)
        miss, seen, streak = (prev or [0, 0, 0])[:3]
        ever = qstats.was_learned(prev)
        was_learned = streak >= qstats.LEARNED_STREAK
        seen += 1
        if ok:
            streak += 1
        else:
            miss += 1
            streak = 0
        ever = ever or streak >= qstats.LEARNED_STREAK
        # 5th item: the day this card was forgotten, while it still needs review
        forgot_on = prev[4] if prev and len(prev) > 4 else None
        entry = [miss, seen, streak, int(ever)]
        self.history[key] = entry
        self._hist_undo[cid] = prev
        self._hist_timer.start(1500)

        if self._tracking():
            day = qstats.today()
            # learned for the first time / learned again after forgetting / forgotten
            became = not was_learned and streak >= qstats.LEARNED_STREAK
            learned = int(became and not qstats.was_learned(prev))
            relearned = int(became and qstats.was_learned(prev))
            forgot = int(was_learned and not ok)
            # A card is forgotten or reviewed, not both: reviewing it takes it
            # off the forgotten count of the day it was forgotten.
            unforget = forgot_on if relearned and forgot_on else None
            if relearned and not forgot_on:
                # forgotten before the day was recorded (v1.24): take it off
                # the latest day that still has a forgotten card for this deck
                unforget = self._latest_forgot_day()
            if forgot:
                entry.append(day)
            elif not relearned and forgot_on:
                entry.append(forgot_on)
            new_session = day not in self._session_days
            self._session_days.add(day)
            self._bump(mode=mode, a=1, c=int(ok), l=learned, r=relearned, f=forgot, n=int(new_session))
            if unforget:
                self._bump(f=-1, date=unforget)
            self._stat_undo[cid] = (day, int(ok), learned, relearned, forgot, mode, unforget)

        if self.conf["study"].get("tag_still_learning") and cid in self.cards_by_id:
            nid = self.cards_by_id[cid]["nid"]
            self._tag_undo[cid] = (nid, self._tag_want.get(nid))
            if not ok:
                self._tag_want[nid] = True
            elif untag:
                self._tag_want[nid] = False
            self._tag_timer.start(1200)

    def _latest_forgot_day(self) -> str | None:
        did = str(self.deck_id)
        totals: dict[str, float] = {}
        for date, decks in load_stats().items():
            totals[date] = (decks.get(did) or {}).get("f", 0)
        for date, decks in self._stat_delta.items():
            totals[date] = totals.get(date, 0) + (decks.get(did) or {}).get("f", 0)
        days = [d for d, n in totals.items() if n > 0]
        return max(days) if days else None

    def _unrecord(self, cid: int) -> None:
        key = str(cid)
        if cid in self._stat_undo:
            day, ok, learned, relearned, forgot, mode, unforget = self._stat_undo.pop(cid)
            self._bump(mode=mode, sign=-1, date=day, a=1, c=ok, l=learned, r=relearned, f=forgot)
            if unforget:
                self._bump(f=1, date=unforget)
        if cid in self._hist_undo:
            prev = self._hist_undo.pop(cid)
            if prev is None:
                self.history.pop(key, None)
            else:
                self.history[key] = prev
            self._hist_timer.start(1500)
        if cid in self._tag_undo:
            nid, want = self._tag_undo.pop(cid)
            if want is None:
                self._tag_want.pop(nid, None)
            else:
                self._tag_want[nid] = want
            self._tag_timer.start(1200)

    def _save_history(self) -> None:
        try:
            on_disk = load_history()
            on_disk.update(self.history)  # keep other decks' entries from other windows
            save_history(on_disk)
            delta, self._stat_delta = self._stat_delta, {}
            add_stats(delta)
        except OSError:
            pass

    def _flush_tags(self, now: bool = False) -> None:
        """Apply pending tag changes. `now` runs them straight away on this
        thread: used when the window closes, since Anki may be closing the
        collection right after."""
        if not self._tag_want or not mw.col:
            return
        tag = self.conf.get("tag_name") or DEFAULTS["tag_name"]
        want = dict(self._tag_want)
        self._tag_want.clear()
        self._tag_undo.clear()

        def op(col):
            add, remove = [], []
            for nid, on in want.items():
                try:
                    has = col.get_note(nid).has_tag(tag)
                except Exception:
                    continue
                if on and not has:
                    add.append(nid)
                elif not on and has:
                    remove.append(nid)
            if not add and not remove:
                return OpChanges()
            pos = col.add_custom_undo_entry("Flashcard Emulator: still-learning tag")
            if add:
                col.tags.bulk_add(add, tag)
            if remove:
                col.tags.bulk_remove(remove, tag)
            return col.merge_undo_entries(pos)

        if now:
            try:
                op(mw.col)
            except Exception:
                pass
            return
        CollectionOp(parent=mw, op=op).run_in_background(initiator=self)

    # Edits made in Browse show up here without reopening the window.
    def refresh_edited(self) -> None:
        if self._closed or not self.edited or not mw.col:
            return
        conf = get_config()
        conf["study"] = self.conf["study"]
        conf.update(deck_content(self.conf, self.deck_name))
        updates = []
        for cid in list(self.edited):
            try:
                card = mw.col.get_card(cid)
            except Exception:  # deleted since
                self.edited.discard(cid)
                continue
            data, tags, _ = card_payload(mw.col, card, conf)
            self.audio[cid] = tags
            updates.append(data)
        if updates:
            self.web.eval(f"window.qzUpdateCards && window.qzUpdateCards({_json_for_script(updates)});")

    # Esc belongs to the page (closing panels); never let it close the window.
    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            event.accept()
            return
        super().keyPressEvent(event)

    def reject(self) -> None:
        # Qt calls this for Esc and for the close button alike. Esc is already
        # kept from getting here (keyPressEvent and the page), so whatever
        # arrives is a real request to close.
        self.close()

    def closeEvent(self, event: Any) -> None:  # noqa: N802 (Qt naming)
        if not self._closed:
            if self._hist_timer.isActive() or self._stat_delta:
                self._hist_timer.stop()
                self._save_history()
            if self._tag_timer.isActive():
                self._tag_timer.stop()
                self._flush_tags(now=True)
            self._closed = True
            av_player.stop_and_clear_queue()
            saveGeom(self, self.GEOM_KEY)
            self.web.cleanup()
            if self in _open_viewers:
                _open_viewers.remove(self)
        # Accept directly: QDialog's own closeEvent routes through reject(),
        # which used to leave the window open and blank.
        event.accept()
        self.deleteLater()


# ---------------------------------------------------------------------------
# Entry points and hooks
# ---------------------------------------------------------------------------


def start_session(deck_name: str, conf: dict[str, Any], open_stats: bool = False) -> None:
    def on_done(payload: dict) -> None:
        if not payload["cards"]:
            tooltip("No cards matched that deck and search.", parent=mw)
            return
        if payload["fallbacks"]:
            tooltip(
                f"{payload['fallbacks']} card(s) didn't have both chosen fields, "
                "so they're shown with their templates instead.",
                period=5000,
                parent=mw,
            )
        FlashcardViewer(deck_name, payload, conf, open_stats)

    def on_fail(err: Exception) -> None:
        showWarning(f"Couldn't load the deck:\n{err}")

    QueryOp(
        parent=mw,
        op=lambda col: collect_cards(col, deck_name, conf),
        success=on_done,
    ).failure(on_fail).with_progress("Preparing flashcards…").run_in_background()


def open_setup(deck_id: int | None = None) -> None:
    if not mw.col:
        return
    SetupDialog(deck_id).exec()


def on_deck_options_menu(menu: QMenu, deck_id: int) -> None:
    action = menu.addAction("Flashcard Emulator…")
    qconnect(action.triggered, lambda: open_setup(deck_id))


def on_operation(changes: Any, handler: Any) -> None:
    if getattr(changes, "note_text", False):
        for viewer in list(_open_viewers):
            viewer.refresh_edited()


def on_profile_close() -> None:
    # The collection is about to close; viewers can't work without it.
    for viewer in list(_open_viewers):
        viewer.close()


def open_stats() -> None:
    """Stats from Anki's menu bar: in the open study window if there is one,
    otherwise in a new one for the deck studied last."""
    if not mw.col:
        return
    if _open_viewers:
        viewer = _open_viewers[-1]
        if viewer.isMinimized():
            viewer.showNormal()
        viewer.show()
        viewer.raise_()
        viewer.activateWindow()
        viewer.web.setFocus()
        viewer.web.eval("window.qzOpenStats && window.qzOpenStats();")
        return
    conf = get_config()
    deck_name = conf.get("last_deck") or ""
    if deck_name and mw.col.decks.id_for_name(deck_name):
        start_session(deck_name, conf, open_stats=True)
    else:
        open_setup()  # nothing studied yet: pick a deck first


_menus_added = False


def add_menus() -> None:
    # Called once every add-on has loaded, so the Tools item lands at the
    # bottom of that menu whatever this add-on's folder is called.
    global _menus_added
    if _menus_added:
        return
    _menus_added = True
    tools = mw.form.menuTools.addAction("Flashcard Emulator…")
    qconnect(tools.triggered, lambda: open_setup())

    # a menu of its own in the menu bar, just before Help
    menu = QMenu("Flashcard Emulator", mw)
    start = menu.addAction("Flashcard Emulator…")
    qconnect(start.triggered, lambda: open_setup())
    stats = menu.addAction("Stats")
    qconnect(stats.triggered, open_stats)
    help_menu = getattr(mw.form, "menuHelp", None)
    if help_menu is not None:
        mw.form.menubar.insertMenu(help_menu.menuAction(), menu)
    else:
        mw.form.menubar.addMenu(menu)


def setup() -> None:
    # lets the study window load the bundled theme fonts from Anki's web server
    mw.addonManager.setWebExports(MODULE, r"web/fonts/.*\.woff2")
    # Add-ons load in folder-name order, and an AnkiWeb install's folder is a
    # number, so adding the menu item now would put it in the middle of the
    # Tools menu. Waiting until the main window is ready (after every add-on
    # has loaded) keeps it at the bottom.
    gui_hooks.main_window_did_init.append(add_menus)
    gui_hooks.deck_browser_will_show_options_menu.append(on_deck_options_menu)
    gui_hooks.operation_did_execute.append(on_operation)
    gui_hooks.profile_will_close.append(on_profile_close)


setup()
