# Flashcard Emulator for Anki

A straightforward, easy to use, and very powerful add-on allowing you to study any deck like actual flashcards, complete with a match game, learn mode, write mode, built-in timer + stopwatch, and statistics.

Study any Anki deck the way you would on Quizlet: flip through Flashcards, work through Learn and Write, or race the clock in Match. It works for anything you keep in Anki, whether that's vocabulary, anatomy, case law or capital cities. Choose exactly which cards to study, grow the set as you learn, and pick through six different themes.

Studying here never changes Anki's scheduling. Reviews, due dates and stats stay exactly as they were.

![Flashcards in the Classic theme](docs/flashcards-classic.png)

## Modes

- **Flashcards.** Flip with a click, Space, or ↑ / ↓ (the arrow sets which way the card turns). Sort each card into *Know* or *Still learning* with ← / →, or drag it sideways. At the end of a round, review the ones you missed, add the next 10 cards to the set you're learning, or go back to choose cards.
- **Learn.** Multiple choice first, then typed answers, in small rounds. A card counts as learned after two right answers in a row, and missed cards come back a little later.
- **Write.** Type every answer, then retry the ones you missed.
- **Match.** Pair up terms against the clock (4, 6 or 8 pairs), with a wrong pick adding a one-second penalty. Your best time and recent games are kept per deck.

![Learn in Classic Dark](docs/learn-classic-dark.png)

## Choosing cards

The card picker lets you tick individual cards, search them (on both sides, one side, a single note field such as Pinyin, or tags; accents and capitals don't matter), or use **Add 5**, **Add 10**, **Add 20**, **Add starred**, **Add review** (cards you'd learned and have since forgotten) and **Add all** (every card shown, so with a search it adds just the matches). Turn on **Random** to make Add 5, 10 and 20 pick cards from anywhere in the deck. Shift-click a card to add it and every card between it and the nearest chosen card above it (or from the top), so you can add an exact number of cards. The selection is remembered per deck. Cards are listed in the order their notes were added; turn on **Follow Anki's card order** in Options to use Anki's new-card order instead, so **Reposition** in Browse rearranges them.

Add 5, 10 and 20 pick up after the furthest card you've chosen, so it's easy to work through a section in the middle of a deck; flip the switch next to the buttons and they continue after the card you selected last instead. **Undo** (or **Z**) takes back the last change to your selection. Each row has a star button to star or unstar the card, and a pencil button that opens it in Anki's Browse window.

![The card picker in Pittsburgh with the falling leaves on](docs/picker-pittsburgh.png)

## Set A and set B

Working through a long deck and want a quick detour? Flip the **Set A / Set B** switch next to "Choose cards" (or press **B**) to put your chosen cards aside as set A and pick a few others as set B, ticked in a second colour. Study set B, then switch back and set A is exactly as you left it. Both sets are remembered for each deck, and set A's cards stay marked with a thin bar while you're in set B.

## Switching decks

Click the deck name in the top-left corner, or press **D**, to switch to another deck without closing the window. Your decks are listed as a tree, with a search box at the top. Your place in the current deck is saved, and the new deck opens with your theme, mode and timer as they were. Any extra search from the setup window is left behind, so the new deck shows all its cards.

## Statistics

Press **P**, click **Stats**, or choose *Flashcard Emulator → Stats* in Anki's menu bar to see how you're doing, for the deck you're studying or across all your decks:

- **Cards learned** in the deck, and how many need review (learned, then missed), are still being learned or haven't been studied yet. A card counts as learned once you get it right twice in a row.
- **Day streak** and how many of the last 30 days you practised.
- **Time studied**, counted only while you're actively answering.
- **Accuracy**, an **activity calendar** of the last 26 weeks, cards answered each day for the last two weeks (with how many were newly learned, forgotten, and reviewed after being forgotten), and a breakdown by mode with your best Match times.
- With **All decks**, a table of every deck you've studied: cards learned, answers, time and when you last studied it.

Statistics are kept only on your computer, and you can turn them off in **Options**.

![The Stats screen in Sapporo with the snow on](docs/stats-sapporo.png)

## Timer and stopwatch

Click **Timer** in the top bar (or press **K**) to set a timer, start a stopwatch, or both at once. The timer has one-click **5**, **10**, **25** and **30 minute** buttons, or type any length. While they run, their times show in the top bar; switch on **Hide** to hide them while they keep running. Both pause while you're choosing cards and carry on when you go back, unless you turn off **Auto-pause**. When the timer ends you'll hear a chime, and the time shows in the top bar (even if hidden) with the Timer button blinking red until you click it.

## Answer checking

Typed answers are forgiving where it makes sense:

- Case, spacing, punctuation and accents are ignored, so `cafe` matches *café*.
- Small typos are accepted, and the correct spelling is shown so you can see what you missed.
- When an answer has several lines, or a list like "red; crimson", any one of them counts. You can turn this off to require the whole answer.
- Words in brackets are optional, so `run` matches *(to) run*.

You can always overrule the check with **I was right** or **Count it as wrong**. A few extra rules apply to some languages.[^languages]

## Themes

Pick a theme in **Options**, or press **T** to cycle through them.

- **Classic** (the default) and **Classic Dark**
- **Pittsburgh**: cream, soft gold and plum, with the city's bridges along the bottom
- **Tokyo**: night cobalt, dark cards with a shrine-red edge, glossy aqua buttons
- **Edinburgh**: grey stone, limestone cards, oak buttons, old-style type
- **Sapporo**: ink-black and snow, with an optional dark-card mode

Each city theme has an optional background animation, off until you switch it on: falling leaves and river light (Pittsburgh), night trains on elevated tracks (Tokyo), rain in the fog (Edinburgh) and snowfall (Sapporo). The animations stay off when your system asks for reduced motion.

![Tokyo with the night trains on](docs/flashcards-tokyo.png)

![Match in Edinburgh](docs/match-edinburgh.png)

## Other features

- **Text size per side.** Set the front and back text sizes (up to 500%) separately in Options; they're remembered for each deck. With **Overflow sizing** on, a card whose text would run onto a second line is sized down so it fits, but no smaller than a limit you set (70% by default). It can apply to the front, the back or both.
- **Stars.** Star cards (S), then study only the starred ones.
- **Resume.** If you close the window mid-session, you can pick up where you left off next time.
- **Optional "still learning" tag.** When this is on in Options, notes you miss get a tag (`quizlet::still-learning` by default), and it comes off once you know them. This is the only change the add-on can make to your collection, and Anki's Undo reverses it.
- **Card templates, audio, images, MathJax and template scripts** work as they do in Anki's reviewer. Or, in **Options → Card content**, choose which fields go on each side instead, several per side if you like. The choice is remembered for each deck.
- **Edit.** Press E to open the current card in Browse. Your edits show up in the study window straight away.

## Install

**From AnkiWeb (recommended):** in Anki, go to *Tools → Add-ons → Get Add-ons…* and enter the code **478330694**, then restart Anki. The add-on's AnkiWeb page is [here](https://ankiweb.net/shared/info/478330694).

**From a release:** download the latest `flashcard_emulator_v….ankiaddon` file and open it with Anki (or use *Tools → Add-ons → Install from file…*). Restart Anki.

**From the source:** copy this folder into Anki's add-ons folder (*Tools → Add-ons → View Files*) as `quizlet_emulator`, then restart Anki. Keeping that folder name means updates replace the add-on in place and keep your saved data.

Then open it from the **Flashcard Emulator** menu in Anki's menu bar, from **Tools → Flashcard Emulator…**, or from the gear menu next to any deck.

Works with Anki 23.10 and newer.

## Keys

Keyboard shortcuts can be switched off for a while with the small **On/Off** box next to *Keys* in Options.

| Key | Action |
| --- | --- |
| Space, click | Flip |
| ↑ / ↓ | Flip upward / downward |
| ← / → | Previous / next, or Still learning / Know when tracking progress |
| Enter | Study, Answer, Continue, Restart Flashcards |
| S | Star |
| R | Play audio |
| E | Edit in Browse |
| Z | Undo |
| C | Choose cards |
| F, L, W, M | Flashcards, Learn, Write, Match |
| 1–4 | Pick a choice in Learn |
| O | Options |
| T | Next theme |
| P | Stats |
| K | Timer and stopwatch |
| D | Switch deck |
| B | Switch between set A and set B (choosing cards) |
| Backspace | Back (choosing cards) |
| Shift-click | Fill in cards to card selected (choosing cards) |

## Your data

Stars, card selections, saved sessions, results history, statistics, Match times and per-deck text sizes are stored per Anki profile in the add-on's `user_files` folder, which Anki keeps when the add-on is updated. Settings are in the add-on's config (*Tools → Add-ons → Config*); `config.md` describes each one.

## Building the .ankiaddon

```
python3 build_ankiaddon.py
```

This writes `flashcard_emulator_v<version>.ankiaddon` next to the script (the version comes from `human_version` in `manifest.json`), leaving out the README, screenshots, your `user_files` data and other files Anki doesn't need.

## Credits

The theme fonts are under the SIL Open Font License, and the traditional/simplified Chinese character table comes from hanziconv by Bernard Yue (Apache License 2.0). See `CREDITS.txt` and the `licenses` folders in the add-on repo.

## Feedback

This add-on is a work in progress and is currently receiving frequent updates.

If you have any complaints or suggestions, I would greatly appreciate them.

[^languages]: **Chinese:** pinyin tone marks and tone numbers are optional, ü can be typed as `v` or `u:`, and traditional and simplified characters count as the same. **Tibetan:** answers can be typed in Wylie, and tsheg and shad are ignored.
