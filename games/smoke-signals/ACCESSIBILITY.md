# Accessibility

What Smoke Signals does so that everyone can play it, and what it doesn't do yet. If something stops you from playing,
please [open an issue](https://github.com/togetherings-org/edugame-hub/issues/new/choose) and say what you use (a keyboard, a screen
reader, a phone ...): we'd like to fix it.

Smoke Signals plays on an Edugame Hub games page. It isn't made with Edugame Kit, so the kit's Options and list
of keys don't apply: its colours follow the device's light or dark setting.

## What Smoke Signals does

- **Time:** the host chooses the timer for the whole game, including **No timer** (the host decides when to stop waiting).
- **Keyboard:** joining a game and writing a guess or a prompt work with the keyboard (Enter sends).
- **Text size:** text is sized in `rem` (almost everywhere).
- **Motion:** movement stops when the device asks for less motion.

## Known gaps

- **Drawing:** drawing needs a mouse, a finger, or a pen; there's no way to draw with the keyboard.
- **Screen readers:** the drawings can't be described to someone who can't see them, so guessing a drawing needs sight.

## Not checked yet

- **Contrast** and **colour:** the drawing colours and the page's colours against what the kit's games meet.
