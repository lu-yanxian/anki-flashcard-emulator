Most of these are set from the add-on's own windows, so you rarely need to edit them here.

- `content_mode`: `"templates"` shows cards the way Anki's reviewer renders them; `"fields"` shows the fields in `front_fields` on one side and `back_fields` on the other (several fields can go on each side). `front_field` / `back_field` are the single-field settings from older versions.
- `deck_content`: each deck's own choice, set from the setup window or from Options → Card content; decks not listed here use `content_mode`, `front_fields` and `back_fields`.
- `search_filter`: extra Anki search text added to the deck search, e.g. `tag:lesson3` or `-is:new`.
- `one_card_per_note`: if true, sibling cards (e.g. reverse cards) are skipped so each note appears once. Cloze cards are always kept, since each one asks something different.
- `include_suspended`: include suspended cards in the session.
- `tag_name`: the tag used by "Tag cards I'm still learning" (Options). Default `quizlet::still-learning`.
- `study.theme`: `"classic"` (the default, light), `"classic-dark"`, `"pittsburgh"`, `"tokyo"`, `"edinburgh"` or `"sapporo"`. Pick one in Options, or press T to cycle.
- `study.effects`: which themes have their background effect switched on, for example `{"sapporo": true}`. All off by default.
- `study.sapporo_dark`: `true` gives Sapporo dark ink cards with cream text instead of snow and steel. Off by default.
- `study.shuffle`: start rounds in a shuffled order (the Shuffle button in the window does the same).
- `study.track_progress`: in Flashcards, sort each card into Know or Still learning.
- `study.starred_only`: study only the cards you've starred.
- `study.track_stats`: keep statistics (cards answered, time studied, streaks) for the Stats screen. On by default; stored in `user_files/<profile>/stats.json`.
- `study.add_from`: where Add 5, 10 and 20 in the card picker (and "Add cards" at the end of a round) start: `"last"` (after the furthest chosen card in deck order, the default) or `"recent"` (after the card selected most recently).
- `study.add_random`: when `true`, Add 5, 10 and 20 (and "Add cards" at the end of a round) pick unticked cards at random from the whole deck, ignoring `add_from` (default `false`). This is the **Random** box in the card picker.
- `study.clock_visible`: whether the running timer and stopwatch show their times in the top bar (`true`, the default). When `false` they keep running out of sight (the **Hide** switch).
- `study.clock_minutes`: the timer length last chosen, in minutes (default `25`).
- `study.search_in`: what the card picker's search looks in: `""` for both sides (the default), `"front"`, `"back"`, `"tags"`, or the name of a note field such as `"field:Pinyin"`.
- `study.fit_text`: Overflow sizing. When `true` (the default), a flashcard side whose text would run onto a second line is sized down until it fits, but no further than `study.fit_floor`.
- `study.fit_floor`: the smallest Overflow sizing may go, as a percentage of the chosen text size, from 50 to 90 (default 70).
- `study.fit_sides`: which sides Overflow sizing applies to: `"front"`, `"back"` or `"both"` (the default). These are the card's own sides, whichever is shown first.
- `study.mode`: `"flashcards"`, `"learn"`, `"write"` or `"match"`, the mode the window opens in (it remembers the last one you used).
- `study.front_size` / `study.back_size`: the default text sizes (60–500%) for decks you haven't adjusted. Sizes changed in Options are saved for that deck only (`user_files/<profile>/deck_sizes.json`).
- `study.start_side`: `"front"` or `"back"`, whichever is shown first. In Learn and Write it's the side you're asked about; you answer with the other one.
- `study.learn_types`: `"both"` (choices first, then typing), `"mc"` (choices only) or `"written"` (typing only).
- `study.any_line`: in Learn and Write, accept any one line of the answer, or one item of a list like "a; b". Turn off to require the whole answer.
- `study.auto_advance`: move on automatically after a right answer.
- `study.tag_still_learning`: tag notes you miss with `tag_name`, and remove the tag once you know them.
- `study.match_pairs`: pairs per Match game (4, 6 or 8).
- `study.choose_on_open`: start each session on the card picker with your last selection for that deck.
- `study.autoplay_audio`: play a side's audio as soon as it's shown.

Stars, card selections, saved sessions, results history and Match times are stored per Anki profile under `user_files/<profile>/`, which survives add-on updates.

Answer checking ignores case, spacing, punctuation, Tibetan tsheg and shad, pinyin tone marks or numbers, and traditional/simplified character differences. Tibetan can be typed in Wylie. The traditional/simplified table comes from hanziconv by Bernard Yue (Apache License 2.0).
