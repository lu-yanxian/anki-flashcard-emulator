# Changelog

## v1.40

- **Fix:** in set B, Add 5/10/20 started from the top of the deck. They now continue after the furthest card in set A (or in set B, if that's further) and skip cards already in set A.

## v1.39

- **Auto-pause** switch in the timer menu, next to Hide (on by default): turn it off to keep the timer and stopwatch running while you choose cards.
- Typing a length in the timer's **Other** box shows it on the timer straight away.

## v1.38

- In the card picker, **Enter** studies the chosen cards and **Backspace** goes back, unless you're typing in a box or a button has focus.

## v1.37

- **T, K, P, D and O work in the card picker** (next theme, timer, Stats, switch deck, Options). They're ignored while you type in the search box or any other text field.
- **Shortcuts on/off.** A small box next to Options → Keys turns keyboard shortcuts off for a while (on by default). Esc, typing in answer and search boxes, and clicking still work.

## v1.36

- **Shift-click** in the card picker now adds the clicked card and every card between it and the nearest chosen card above it (or from the top of the deck), whatever you clicked before. With card 3 chosen, shift-clicking card 6 adds 4, 5 and 6.

## v1.35

- On set B, the Study button takes set B's colour in Tokyo (red) and Edinburgh, and turns ice blue in Sapporo (set B is already white there).
- Edinburgh's set B colour is now claret, easier to tell from set A's tan.
- **Shift-click** is listed with the keyboard shortcuts in Options.

## v1.34

- **Set A and set B.** A switch in the card picker (or **B**) puts your chosen cards aside as set A and lets you pick a second set, in a second theme colour, for a quick detour. Switch back and set A is as you left it; both are remembered per deck.
- **Shift-click** now selects from the card you selected last (by click or an Add button) to the one you click, even straight after opening the picker.

## v1.33

- **Anki's card order is now optional** (Options → All modes → *Follow Anki's card order*), and off by default: cards are back in the order their notes were added, as before v1.32. Turning it on lists cards in Anki's new-card order, so Reposition in Browse rearranges them.

## v1.32

- **Cards follow Anki's order.** Cards are listed in Anki's new-card order, so using **Reposition** in Browse changes their order here too (in the card picker, Add 5/10/20, and unshuffled study). Cards you've already studied keep the position they had when they were new.

## v1.31

- **Card content in Options.** Show cards with their templates or with chosen fields, and pick several fields for each side from a dropdown. Cards update straight away, and the choice is remembered for each deck. The setup window lets you tick several fields per side too.

## v1.30

- Keyboard shortcuts work straight away after switching decks or opening Stats from the menu bar (the study page now takes keyboard focus).
- **D** (Switch deck) is listed with the other shortcuts in Options.

## v1.29

- Changing theme no longer shows a pop-up with the theme's name.

## v1.28

- **Stats:** removed the explanation under the cards bar, so the page is shorter and fits without scrolling in more window sizes.
- **Themed scroll bars:** thinner, rounded and tinted to match each theme, everywhere in the add-on.

## v1.27

- **Switch decks without leaving.** Click the deck name in the top-left corner (or press **D**) to pick another deck from a list of all your decks, with a search box. Your place in the current deck is saved, and the new deck opens in the same window with your theme, mode and any running timer or stopwatch carried over.
- **Flashcard Emulator menu** in Anki's menu bar, just before Help, with **Flashcard Emulator…** and **Stats** (opens Stats straight away, in the open study window or for the deck you studied last). The Tools menu item is still there too.
- When the full deck path doesn't fit in the top bar, it shows just the deck's own name.

## v1.26

- **Flashcard Emulator…** goes back to the bottom of the Tools menu. Installed from AnkiWeb, the add-on was loading earlier than before and its menu item ended up in the middle.

## v1.25

- **Stats:**
  - A card now counts as either **forgotten** or **reviewed**, never both: once you learn a forgotten card again it moves from Forgotten to Reviewed. Counts from v1.24 that were double-counted are repaired automatically the first time Stats loads.
  - The two-week chart now stacks **Newly learned**, **Forgotten**, then **Reviewed**, and the Tokyo theme uses red for newly learned, deep red for reviewed and lavender for forgotten.
  - The activity calendar's hover text is shorter ("3 reviewed", "2 forgotten").
- **Choose cards** link at the end of every round, under the other buttons.
- The card picker's **Cancel** button is now **Back**, since it takes you back to the round you were in without restarting it.
- The Undo arrow on the flashcard screen now lines up with its text.

## v1.24

- **Needs review.** Cards you'd learned and then missed are now counted separately from cards you're still learning. The Stats cards bar has a **Needs review** part (in a colour picked for each theme), and the Cards learned tile shows how many are waiting for review. From now on the add-on records whether each card has ever been learned; for older answers it's worked out where the history proves it.
- **Two-week chart:** each day's bar now shows how many cards were **newly learned**, **reviewed** (learned again after being forgotten) and **forgotten**, in each theme's own colours. Newly learned now counts first-time learning only.
- **Card picker:**
  - **Add review** adds the cards that need review. **Add trouble** has been removed.
  - The switch now chooses between continuing **after the last card** (furthest down the deck) and **after the last selected** card. It keeps a colour in both positions and no longer moves when its label changes.
  - A **star button** on each row stars or unstars the card without ticking it.
  - **Undo** (or **Z**) takes back the last change to your selection.

## v1.23

- **Card picker: Random.** A small **Random** box next to the "Add after last card" switch makes Add 5, 10 and 20 pick unticked cards from anywhere in the deck (only from search matches, if you've searched). The **Add cards** button at the end of a round picks at random too.
- **Add all shown** is now just **Add all**, and the picker's buttons are a little tighter, so the whole row fits on one line.
- Fixed the card picker's search box in the Tokyo, Edinburgh and Sapporo themes, where the text area and the "Both sides" dropdown looked like two separate boxes.

## v1.22

- **Shuffling:**
  - A new round (Restart, Review still learning, Add cards, Retry in Write) no longer starts with the card you just saw.
  - Turning shuffle on partway through no longer brings the same card straight back.
  - Sibling cards from the same note (cloze deletions, or reverse cards if you keep them) are spread at least three cards apart where possible, so one doesn't give away the next.

## v1.21

- **Stats: cards learned each day.** The last-two-weeks chart now shows how many cards you newly learned each day (in green, inside each day's bar), with totals underneath. Hovering over a day on the activity calendar shows it too, and the Cards learned tile shows how many you learned this week.

## v1.20

- **Overflow sizing** can now be applied to just the front, just the back, or both sides.
- Its settings are grouped in their own small panel under the text size sliders: the switch, **Apply to** (Front / Back / Both) and **Limit**.

## v1.19

- **Overflow sizing.** In Flashcards, a side whose text would run onto a second line at your chosen size is sized down until each line fits, but not below a limit you set (70% of your chosen size by default; anywhere from 50% to 90%). Other cards keep the size you set. The switch and its limit slider sit under the text size sliders in Options; it's on by default.

## v1.18

- **Card picker search.** The filter box is now a search box with a dropdown for where to look: both sides, the front, the back, any of the deck's note fields (such as Pinyin or English), or tags. Searching ignores accents and capitals (`mingtian` finds míngtiān) and matches traditional characters to simplified ones. The choice is remembered.

## v1.17

- **Timer:** when time's up, the Timer button now blinks red instead of wiggling. With reduced motion turned on in your system, it stays red instead.

## v1.16

- **Timer and stopwatch:** both pause while you're choosing cards and carry on when you go back.
- When the timer ends it now shows in the top bar even if hidden, until you click it.
- The show/hide switch is now just **Hide**, and nothing shows on the Timer button while the times are hidden.

## v1.15

- **Timer and stopwatch.** A new **Timer** button in the top bar (or press **K**) opens a timer and a stopwatch that can run at the same time, in every mode. The timer has 5, 10, 25 and 30 minute buttons and takes any other length. Running times show in the top bar, or can be hidden while they keep running. When the timer ends, a chime plays, the button rings until you click it, and Anki's taskbar icon flashes if the window is behind others.

## v1.14

- **Stats** now opens from the card picker too. "Back to choosing cards" returns you to the picker with your selection as you left it.
- Removed **Tools → Flashcard Emulator Stats…** from Anki's main window. Stats are on the Stats button (or **P**) in the study window.

## v1.13

- **Card picker:** the add-from option is now a single small switch beside the Add buttons. It reads **Add after last card** when on (the default) and **Add from start of deck** when off.

## v1.12

- **Card picker:** Add 5, Add 10 and Add 20 now continue after the last card you chose, so you can work through a section in the middle of a deck. A new switch under the buttons sets them to add **after the last chosen card** (the default) or **from the start**. With nothing chosen they start at the first card, and if they reach the end of the deck they carry on from the top. The **Add cards** button at the end of a round follows the same switch.
- **Card picker:** each row has a small pencil button that opens the card in Anki's Browse window for editing.

## v1.11

- **Statistics.** A new Stats screen (press **P** or click **Stats**) shows your progress for the deck you're studying or for all decks: cards learned, day streak, days practised, time studied, accuracy, a 26-week activity calendar, cards answered over the last two weeks, a breakdown by mode with best Match times, and (for all decks) a table of every deck you've studied.
- **Tools → Flashcard Emulator Stats…** opens the same statistics from Anki's main window, with a deck picker.
- Statistics are on by default and can be turned off in Options. Card progress comes from your answer history, so it includes cards you studied before this version; days, time and streaks are recorded from v1.11 on.

## v1.10

- **Flashcards:** when you finish a set, the main button (and the one Enter presses) is now **Start over** / **Restart flashcards**, so you repeat the same cards by default. **Add cards** is still there next to it.

## v1.9

- **Match, Learn and Write:** for note types whose back shows the front field again (after Anki's divider), the front is now taken out wherever it would give the answer away: Match answer tiles, Learn's answer choices, Write's answer checking, and the question when you study back-to-front. Flipping a card in Flashcards still shows the whole back, front included.

## v1.8

- **Card picker:** checkboxes now always match the selection. Clicking the box itself, rather than the row, used to leave it showing the opposite.
- **Match:** answer tiles no longer show the front of the card. Backs are now cut cleanly from note types whose back template repeats the front without Anki's usual divider, which also fixes the back in Flashcards.
- **Card picker:** new **Add 5** button, next to Add 10 and Add 20.
- The version number now shows in Anki's Add-ons list.
