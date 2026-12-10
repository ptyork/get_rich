# Changelog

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
