# API Reference

The [guide](../getting-started.md) explains how the pieces fit together, with
examples. These pages list every class, argument and key.

Everything is imported from the package root: `from get_rich import Chooser, Input, ...`.

## Controls

**[Controls](controls.md)**: each one is created with keyword arguments and
shown with `run()`.

- `Input`: one line of text
- `TextArea`: several lines of text
- `Confirm`: one of a row of answers, such as Yes / No
- `Chooser`: one item from a list, optionally filtered
- `MultiChooser`: several items from a list
- `ShortcutChooser`: one item by key press
- `FileChooser`: a file or directory
- `Note`: text the user doesn't answer: a warning, hint or status line
- `BaseControl`: the arguments and hooks every control shares

**[Dialog](dialog.md)**: several controls in one form.

## Customizing

**[Styles](styles.md)**: dictionaries of Rich style strings and layout
options, the 22 built-in themes and the four note presets.

**[Messages](messages.md)**: footer instructions, error texts and labels.

**[Validators](validators.md)**: `Required`, `MinLength`, `Regex`, `Email` and
`Number`, ready to pass to `Input` and `TextArea`.

**[Keys](keys.md)**: reading keys yourself, and the key names used in
`keybindings`.
