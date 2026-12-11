# Changelog

## 0.2.0

### Added

- `get-rich` console script entry point alongside `get_rich` (so `uvx get-rich`
  works out of the box), with `--help` and `--version` support.
- `tab_size` (default `4`, or `None` to keep literal `\t`) and `max_height` on
  `TextArea`, plus a configurable `"tab"` keybinding action.
- Automatic ASCII fallbacks on legacy Windows / non-UTF consoles for multi-line
  dialog focus brackets (`|`) and chooser markers (`(*)` / `( )` and `[x]` /
  `[ ]`).
- macOS `UF_HIDDEN` flag detection in `FileChooser(exclude_hidden=True)`.
- `F1`–`F12` support in `_WindowsKeyReader`.

- A user guide: Getting Started, Controls, Dialogs, Validation and Hooks,
  Styling, Keys and Cancelling, and Recipes, with screenshots and animated
  walkthroughs. `scripts/doc_images.py` regenerates the images.
- `Note`: plain text for a warning, hint or status line. In a `Dialog`, Tab
  skips it and it isn't in the values; set `note.text` to change it, from
  `on_change` for example. On its own, `run()` prints it. Presets
  `NOTE_DANGER` (×, white on red), `NOTE_WARNING` (!, black on yellow),
  `NOTE_SUCCESS` (✓, white on green) and `NOTE_INFO` (i only) set a glyph and
  colors; `NoteStyles` adds `glyph`, `glyph_style`, `glyph_position`,
  `text_style` and `padding`. Controls have a `FOCUSABLE` class attribute,
  which a `Dialog` checks.
- `min_width` and `max_width` on every control, bounding the width of a
  control that sizes to its content. `min_width` stops a `FileChooser`
  resizing as you change folders.
- 12 more themes: `PAPER` (black on white), `DRACULA`, `NORD`,
  `GRUVBOX_DARK`, `GRUVBOX_LIGHT`, `SOLARIZED_DARK`, `SOLARIZED_LIGHT`,
  `CATPPUCCIN_MOCHA`, `CATPPUCCIN_LATTE`, `TOKYO_NIGHT`, `MONOKAI` and
  `ONE_DARK`. `THEMES` maps every theme's name to it.
- Themes style a dialog's buttons and focus brackets: each sets a
  `button_style` and `focus_bracket_style`, and the new `ThemeStyles` type
  (chooser styles plus those two) describes a theme.
- `Dialog` draws control labels: `add_control(name, label, control)`. Labels
  sit in a column on the left so every control lines up, or above each
  control with the new `label_position` style (`left` or `above`); left falls
  back to above when the dialog is too narrow. A label of `None` lets a
  control span the full width with its own header. New styles `label_style`
  and `active_label_style` (bold by default) style the labels.
- Inactive styles: a control is inactive while another control in a
  `Dialog` has focus, and when it prints its final answer after closing.
  Choosers and `Confirm` then use `inactive_selection_style` (default
  `bold`, so the highlight loses its background bar), and `Input` and
  `TextArea` use `inactive_input_style` (default: unchanged for `Input`; no
  background for `TextArea`). An inactive chooser hides its caret when it
  shows markers, and an inactive `Confirm` shows its answer as `( Yes )`
  (`inactive_selected_prefix` and `inactive_selected_suffix`), so the arrows
  only ever mark the cursor. `Dialog` passes its `inactive_selection_style` to
  controls that kept the default, and every built-in theme sets one.
- Selection markers on every chooser: `show_selection_markers`,
  `selected_marker` and `unselected_marker`. `Chooser` uses `●`/`○` radio
  buttons with markers off by default; `MultiChooser` uses its `☒`/`☐`
  checkboxes, on by default. A `Dialog` turns them on for its choosers.
- `Dialog` draws Save and Cancel as buttons, padded on a background (new
  `button_style`, default `white on grey30`), with `► ◄` on the focused one.
  Neither looks chosen while the buttons don't have focus, and tabbing to them
  always lands on Save. New message `button_choose_instructions`.
- `Dialog` takes a `selection_style` for its focused Save/Cancel button, which
  choosers and `Confirm` controls inside also use unless they set their own.
  The chooser presets (`OCEAN_BLUE`, `CYBERPUNK`, ...) now work as dialog
  styles and theme the whole dialog.
- The dialog's footer shows the focused control's keys, after
  "Tab/Shift+Tab Switch Field" and before "Esc Cancel", instead of under
  each control: `↑↓ Navigate` for choosers, plus `Space Toggle` for a
  `MultiChooser`, `←→ Choose` for a `Confirm` and the Save/Cancel buttons
  (with `Enter Select`), and `Ctrl+J New Line` for a `TextArea`. New messages:
  `toggle_instructions` (choosers), `choose_instructions` (`Confirm`),
  `newline_instructions` (`Input`, `TextArea`) and the dialog's
  `button_confirm_instructions`. The dialog's `confirm_instructions` is gone.
- A standalone `MultiChooser`'s footer now includes `Space Toggle`.

- `on_confirm` can return a string to reject the answer and show that string
  as the error, on every control. Returning False still rejects without a
  message.
- `Dialog` error modes, set with the `error_mode` style: `inline` (the
  default) shows each control's error under it; `summary` lists them above
  the buttons, worded by the new `field_error` message. Errors added without
  a field show above the buttons.
- Dialog buttons: `Dialog(buttons=[Button(label, on_press), ...])`. A button's
  `on_press(dialog)` returns False to keep the dialog open, or anything else
  to close it and become what `run()` returns; a button without `on_press`
  cancels. `dialog.pressed` is the label of the button that closed it. The
  defaults are `Button("Save", Dialog.save)` (check every control, return the
  values) and `Button("Cancel")`. The first button is the default: Enter on
  the last field moves to it and `should_confirm` presses it; Esc presses the
  first cancel button.
- `Dialog` methods for button handlers: `validate()` (check every control,
  show the errors, focus the first failure), `add_error(message, field=None)`
  and `control(name)`.

### Changed

- **Cancelling is consistent.** Every control takes `cancellable`. Choosers
  (all four) can be cancelled with Esc, as before, and now also with
  `transient=False`. `Input`, `TextArea` and `Confirm` can't by default: they
  ask a question, so `run()` always returns an answer unless you pass
  `cancellable=True`. The footer shows "Esc Cancel" (the new shared
  `cancel_instructions` message) whenever Esc works. A chooser's first Esc
  clears any filter text. Before, Esc cancelled every control unless
  `transient=False`, which silently made it required.
- **Ctrl+C raises `KeyboardInterrupt`** instead of cancelling, like `input()`
  and every other Python program. It was ignored with `transient=False`.
- No control is ever taller than the terminal: long lists and text scroll.
  `height=0` fills the terminal, like `width=0`. A `TextArea` without a
  `height` grows with its text until the terminal is full.
- Inside a `Dialog`, a control with no `height` or `max_height` is capped at
  8 rows (the new `control_max_height` style), so one long list can't take
  over the dialog.
- The built-in themes use fixed colors instead of the terminal's palette
  names, so they look the same in every terminal, and all pass WCAG AA
  contrast (text 4.5:1, borders 3:1) in truecolor and 256 colors. Several had
  nearly invisible parts, like `OCEAN_BLUE`'s footer (1.2:1). `BUBBLEGUM` and
  `CREAMSICLE` are now dark text on a light pink or cream background, and
  `BUBBLEGUM`'s header and footer match its text instead of being white.
- The caret's default style is `"blink"` (was `"blink bright_white"`), so the
  block takes the text's color and shows on light backgrounds too.
- A dialog's `focus_bracket_style` defaults to `"bold"` (was
  `"bold bright_white"`), so the brackets take the text's color and show on
  light backgrounds too.
- The demos (`python -m get_rich`) are reorganized and rewritten: one-line
  descriptions, self-contained code, and new demos for `on_key`, control
  `on_confirm`, `TextArea` limits and scrolling, scrolling lists, dialog
  buttons and live updates. Each control has a theme demo, and "Themes" on
  the main menu redraws a chooser in whichever theme you pick.
- The built-in themes are accepted by `Input`, `TextArea` and `Confirm` (they
  worked, but type checkers rejected them).
- A dialog's footer names the button Esc presses ("Esc Discard");
  `cancel_instructions` takes `{button}`. A dialog without a cancel button
  can't be cancelled: Esc does nothing there (it used to close the dialog).
- `MultiChooser`'s `checkbox_checked` and `checkbox_unchecked` styles are
  now `selected_marker` and `unselected_marker`, shared by every chooser.
- `add_control` takes a label: `add_control(name, label, control)`. Inside a
  dialog, a labelled control's own prompt, header and title are hidden.
- The focused dialog control is easier to spot: brackets in the margins
  mark it (`[` `]` beside a one-line control, tall `⎡⎢⎣` `⎤⎥⎦` around a
  taller one; new `show_focus_brackets` and `focus_bracket_style` styles).
  `active_control_background` is now empty by default (was `on grey23`);
  when set, it reaches the border and shows behind the control too.
  Save/Cancel are centered.
- Controls in a dialog inherit its `body_style` instead of getting a copy,
  so a focused row's background is no longer hidden behind them.
- The default `mask_char` for passwords is `•` (was `*`).
- Enter on a dialog control checks it and, if it passes, moves to the next
  control (from the last one, to Save).
- The focus brackets also mark the Save/Cancel row when it has focus.
- `prompt` is optional on `Input` and `Confirm` (default `""`), since a
  dialog label replaces it.
- The dialog's own footer hint now reads "Tab/Shift+Tab Switch Field".
- Dialog separators are one style, `control_separator`: a string repeated to
  draw a line between controls (`"-"`, `"─"`, `"=-"`), empty for none. It
  replaces `show_control_separator` and `control_separator_char`;
  `control_separator_style` stays.
- Save in a `Dialog` checks every control, shows all their errors at once and
  focuses the first that failed. Before, it stopped at the first failure and
  showed its message twice: under the field and again under the dialog, or
  in an overlay.
- After a failed Save, each edit checks that control again, so its error
  updates as the user types. Errors no longer clear just because a key was
  pressed; the dialog's own error clears on any edit.
- A control's own `error_mode` is ignored inside a `Dialog`. Before, an
  overlay error on a one-line field rendered as an empty box.

### Removed

- `Dialog`'s `on_confirm`. Checks across fields go in a Save button's
  `on_press` instead, using `dialog.validate()` and `dialog.add_error()`.

### Fixed

- `height` and `max_height` count every line of a header, not just one, so a
  long or multi-line header no longer makes a chooser taller than asked.
- A theme's background now shows on a borderless `Input`; without a border
  nothing applied `body_style` to it.
- `max_length` on `TextArea` and `Input(multiline=True)` limits the whole
  text, line breaks included, as documented. It was ignored for multiline
  text.
- A chooser's highlight fills the whole width of the control again. It
  stopped at the end of the choices whenever the title, header or footer was
  wider, and with `width=0`, because Rich caps a table's expansion at its
  `min_width`. `ShortcutChooser`'s highlight never reached past its text.
- Pressing Enter in an `Input` or `TextArea` inside a dialog no longer hides
  its caret for good. Controls now hide the caret only when they lose focus
  or close.
- A dialog with labels could come out wider than the terminal, squeezing the
  label column.
- In `overlay` error mode, the key that dismisses the error is no longer also
  handled. Before, pressing Down to close a chooser's error also moved the
  highlight.
- POSIX key reading: multi-byte UTF-8 input (accented letters, symbols, CJK,
  emoji) is now read completely instead of dropped byte-by-byte; VT100/CSI/SS3
  escape sequences are parsed incrementally so rapid keys, key-repeat and
  keystrokes after bracketed paste are no longer dropped; bracketed-paste
  escapes are only written to attached TTYs; `termios` is always restored on
  error; closed stdin raises `EOFError` instead of spinning.
- Windows key reading: literal `'à'` (`\xe0`) and standalone NUL no longer hang
  waiting for a second scan code; UTF-16 surrogate pairs (emoji) are combined
  instead of leaking lone surrogates.
- Multiline `TextBuffer` normalizes `\r\n` and `\r` line endings and strips
  control characters from pasted blocks.
- `FileChooser`: filenames, paths and volume labels with `[...]` brackets no
  longer trigger Rich markup errors or corrupt selection; Windows drive-root
  `choose_dirs=True` no longer confuses `SELECT` with other drives;
  `GetVolumeInformationW` suppresses Windows critical-error dialogs; unreadable
  directories (`PermissionError`) show an error instead of crashing; empty
  filters, `"   ("` filenames, generator `glob`s, initial `auto_filter=True`
  sizing, clearing filter text on folder entry, and `FileChooser.value` inside
  a `Dialog` are all fixed.
- `Dialog`: `transient=False` no longer prints twice or leaves active focus
  chrome; `FileChooser` navigates folders on Enter and validates cleanly on
  Save; first `Esc` clears a focused chooser's filter text; explicit child
  widths are preserved during auto-sizing.
- `Input`: custom `mask_char` styles now apply, and `prompt` preserves Rich
  markup.
- `TextArea`: `height=None` with `wrap=True` now grows to fit wrapped visual
  rows, and `Page Up`/`Page Down` move by visual rows without spurious
  `on_change` calls.
- `Chooser` and `ShortcutChooser`: duplicate choice labels can be navigated and
  selected; auto shortcuts cap at 10 items instead of overwriting earlier keys;
  custom markers pad by cell width; `SUNSET_ORANGE` uses a 1-cell non-emoji
  caret (`◆`).
- Light themes: secondary accents (`shortcut_prefix_style`, `full_path_style`,
  `scroll_indicator_style` and `control_separator_style`) follow the theme's
  `footer_style` / `border_style` unless overridden, passing WCAG AA contrast
  on every theme.
- Error messages containing unbalanced `[` / `]` brackets render safely instead
  of raising `MarkupError`.

## 0.1.2

### Added

- Ready-made validators for `Input` and `TextArea`: `Required`, `MinLength`,
  `Regex`, `Email` and `Number` (with optional `minimum`, `maximum` and
  `integer`). Each takes a custom `message`. All but `Required` accept an
  empty value, so a field stays optional until `Required()` is added.
- `should_confirm(control)` hook on every control. Return True to confirm
  without waiting for the confirm key, for example on the fourth digit of a
  PIN. Validators and `on_confirm` still run.
- Hooks on `Dialog`: `before_run`, `after_run`, `on_change`, `on_key`,
  `on_confirm` and `should_confirm`, each called with the dialog. They wrap
  the controls' hooks: the dialog's `before_run` runs first and its
  `after_run` last. The dialog's `on_confirm(values, dialog)` runs on Save
  after every field passes, for checks across fields.
- Logo and icon for the README and the docs site.

### Changed

- Controls inside a `Dialog` now get their `before_run` and `after_run`
  calls, and their `result` is set before `after_run`. Before, both hooks
  were silently skipped.

### Fixed

- A field's error inside a `Dialog` now clears on the next key, as it does
  outside one. Before, it stayed on screen after the value was fixed.

### Removed

- `should_exit`. It cancelled the control and nothing used it; return the
  cancel key from `on_key` to close a control early.

## 0.1.1

### Changed

- `on_confirm` now receives the answer first, in the shape `run()` returns
  it, then the control: `(value, index, control)` for `Chooser` and
  `ShortcutChooser`, `(values, indices, control)` for `MultiChooser`, and
  `(path, control)` for `FileChooser`, matching `Input`, `TextArea` and
  `Confirm`. Like those, it may take fewer arguments. Choosers used to pass
  only the control.
- `Dialog.run()` is typed as returning `dict[str, Any] | None`.

### Added

- Type information: the package passes `mypy --strict` and ships `py.typed`.
  `run()` returns the exact type for each control, and hook arguments are
  typed to their control.
- `ShortcutChooser` accepts `on_confirm`.
- `ChooserStyles` lists `checkbox_checked` and `checkbox_unchecked`.

### Fixed

- `keybindings` accepts any mapping, so `{"up": ["w"]}` type-checks.
- `MultiChooser` accepts `ChooserStyles` and `ChooserMessages` (including the
  built-in themes) for `styles` and `messages` when type-checked.

## 0.1.0

First tagged release.

### Controls

- `Input`: single-line text entry with a prompt, default value, masked
  (password) entry, maximum length and validators.
- `TextArea`: multi-line text editor with word wrap, scrolling, line and length
  limits and validators. Enter confirms and Ctrl+J adds a line; both are
  rebindable.
- `Confirm`: inline button row such as Yes/No or OK/Cancel, with a default.
- `Chooser`: scrollable single-choice list with optional type-to-filter.
- `MultiChooser`: checkbox list with minimum and maximum selection counts.
  Confirming with nothing checked returns `([], [])`; cancelling returns
  `(None, None)`.
- `ShortcutChooser`: choose with a single key press (numbers by default, or your
  own keys), with or without a confirming Enter.
- `FileChooser`: file or directory picker with glob patterns, hidden and dunder
  filtering, and drive switching on Windows.
- `Dialog`: combines any of the controls above into one form, moved through with
  Tab and Shift+Tab, that returns every value at once.

### Shared by every control

- Frames with optional title, header and footer; the header can sit inside or
  outside the border, on top or to either side.
- Automatic, fixed or full-terminal width, and fixed or maximum height.
- Styles and messages passed as plain dictionaries, overriding only the keys
  you name. Ten ready-made chooser themes (`OCEAN_BLUE`, `CYBERPUNK`,
  `MATRIX` and more).
- Rebindable keys for every action.
- Hooks: `before_run`, `after_run`, `on_change`, `on_key`, `on_confirm` and
  `should_exit`.
- Validation messages shown below the control or as an overlay.
- Cross-platform key reading on Linux, macOS and Windows, including arrows,
  Home/End, Page Up/Down, function keys and Ctrl combinations.
- `python -m get_rich` (or the `get_rich` command) opens a browser of
  interactive demos that prints each demo's source after it runs.
