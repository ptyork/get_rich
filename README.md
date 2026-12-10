<p align="center">
  <img src="https://raw.githubusercontent.com/ptyork/get_rich/main/docs/_images/get-rich-logo-horizontal.png" alt="get-rich" width="500">
</p>

# Interactive terminal prompts for Python, built on Rich

[![PyPI](https://img.shields.io/pypi/v/get-rich)](https://pypi.org/project/get-rich/)
[![Python](https://img.shields.io/pypi/pyversions/get-rich)](https://pypi.org/project/get-rich/)
[![Tests](https://github.com/ptyork/get_rich/actions/workflows/tests.yml/badge.svg)](https://github.com/ptyork/get_rich/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/ptyork/get_rich/blob/main/LICENSE)

<!-- --8<-- [start:overview] -->
`get-rich` adds the interactive half that [Rich](https://github.com/Textualize/rich)
leaves out: arrow-key choosers, checkbox lists, file pickers, text inputs with
validation, multi-line editors, Yes/No buttons, and dialogs that combine them
into one form. Each control draws inline with the rest of your Rich output,
takes Rich markup and styles, and returns a plain Python value when the user
presses Enter.

## Why get-rich

- **Looks like the rest of your app.** Controls render through your Rich
  `Console`, accept Rich markup in titles and choices, and use Rich style
  strings for every color.
- **One line to ask, one value back.** `Input(prompt="Name").run()` returns a
  string, or `None` if the user pressed Esc. No event loop, no app class.
- **Forms, not just prompts.** `Dialog` puts several controls in one frame,
  moves between them with Tab, and returns every value in a dict.
- **Everything is adjustable, nothing is required.** Styles, messages and key
  bindings are plain dictionaries where you name only what you want to change.
  Ten built-in chooser themes get you started.
- **Hooks where you need them.** Validate input, veto a confirmation,
  intercept keys or exit early with plain callbacks.
- **Typed.** Passes `mypy --strict` and ships `py.typed`. `run()` returns the
  exact type for each control, and hooks are typed to the control they belong to.
- **Small.** Rich is the only real dependency. No prompt_toolkit, no curses.

Tested on Linux, macOS and Windows with Python 3.10 to 3.14.

## Installation

```bash
pip install get-rich
```

Install as `get-rich`, import as `get_rich`. Requires Python 3.10+.

To browse interactive demos of every control, each followed by its source code:

```bash
python -m get_rich
```

## Quick start

```python
from get_rich import Chooser, Confirm, Input, MultiChooser

name = Input(prompt="Project name", default_value="my-app").run()
if name is None:
    raise SystemExit("Cancelled")

license, _ = Chooser(
    title_text="License",
    choices=["MIT", "Apache-2.0", "GPL-3.0", "None"],
).run()

extras, _ = MultiChooser(
    title_text="Include",
    choices=["Tests", "Docs", "CI", "Docker"],
    selected_values=["Tests", "CI"],
).run()

answer, _ = Confirm(prompt=f"Create {name}?", choices=["Yes", "No"]).run()
```

Every control returns `None` when the user cancels with Esc or Ctrl+C. Choosers
and `Confirm` return a `(value, index)` pair, which is `(None, None)` on cancel.
`MultiChooser` returns `([], [])` when the user confirms with nothing checked;
pass `min_selected=1` to require at least one.

## The controls

| Control | Asks for | Returns |
|---|---|---|
| `Input` | text after a prompt, masked for passwords; with `multiline=True`, a short message that grows as you type, like a chat box | `str` |
| `TextArea` | longer text in a fixed-size box that scrolls, with word wrap and a scroll bar | `str` |
| `Confirm` | one of a row of buttons, such as Yes / No / Cancel | `(str, int)` |
| `Chooser` | one item from a scrolling list, optionally filtered as you type | `(str, int)` |
| `MultiChooser` | several items, with optional minimum and maximum | `(list[str], list[int])` |
| `ShortcutChooser` | one item by pressing its key (1–9, 0, or your own keys) | `(str, int)` |
| `FileChooser` | a file or directory, with glob patterns and drive switching on Windows | `Path` |
| `Dialog` | several of the above in one form | `dict[str, value]` |

## Dialogs

```python
from get_rich import Chooser, Confirm, Dialog, Input, TextArea

dialog = Dialog(title_text="New user", header_text="Tab moves between fields")
dialog.add_control("name", Input(prompt="Name"))
dialog.add_control("bio", TextArea(header_text="Bio:", height=5, width=60))
dialog.add_control("role", Chooser(header_text="Role:", choices=["Engineer", "Designer", "Product"]))
dialog.add_control("notify", Confirm(prompt="Email updates?", choices=["Yes", "No"]))

result = dialog.run()
# {"name": "Ada", "bio": "...", "role": ("Engineer", 0), "notify": ("Yes", 0)}, or None
```

Each value is what that control's `run()` would have returned.

A dialog takes the same hooks as a control, and they wrap its controls' hooks:
the dialog's `before_run` runs first and its `after_run` last. Its `on_confirm`
runs on Save once every field is valid, so it can check fields against each
other:

```python
dialog = Dialog(on_confirm=lambda values: values["password"] == values["again"])
```

## Validation

Pass one validator or a list. A validator returns `None` or `True` to accept,
`False` to show the default message, or a string to show that message. Raising
`ValueError` works too. The user stays in the control until every validator
passes.

Ready-made validators cover the common cases:

```python
from get_rich import Email, Input, MinLength, Number, Required

email = Input(prompt="Email", validators=[Required(), Email()]).run()
password = Input(prompt="Password", mask_text=True, validators=[Required(), MinLength(8)]).run()
age = Input(prompt="Age", validators=Number(minimum=13, maximum=120, integer=True)).run()
```

`Required`, `MinLength`, `Regex`, `Email` and `Number` each take a `message=`
to show instead of the default. All but `Required` accept an empty value, so a
field stays optional until you add `Required()`.

Your own validator is any function of the value:

```python
code = Input(
    prompt="Team code",
    validators=lambda value: None if value.isupper() else "Use capital letters",
).run()
```

`MultiChooser` validates with `min_selected` and `max_selected`.

## Styles, themes and messages

```python
from get_rich import Chooser, CYBERPUNK

# A built-in theme
Chooser(choices=["Red", "Green", "Blue"], styles=CYBERPUNK).run()

# Or only the keys you want to change
Chooser(
    choices=["Red", "Green", "Blue"],
    styles={"selection_style": "bold black on gold1", "selection_caret": "→"},
    messages={"nav_instructions": "↑/↓ to move"},
).run()
```

Every control's frame can have a `title_text`, `header_text` and
`footer_text`. The header can sit inside or outside the border, on top or to
either side (`styles={"header_location": "outside_left"}`), and the border can
be turned off (`"show_border": False`). `width=None` sizes to fit the content,
`width=0` fills the terminal, and any other number fixes the width.

## Keys and hooks

```python
from get_rich import Chooser, TextArea

# Rebind any action; the actions you don't name keep their keys
Chooser(
    choices=["Forward", "Back", "Left", "Right"],
    keybindings={"up": ["w", "UP_ARROW"], "down": ["s", "DOWN_ARROW"]},
).run()

# Make Enter add a line and Ctrl+D save
TextArea(keybindings={"newline": ["ENTER"], "confirm": ["CTRL_D"]}).run()
```

Each control also accepts `before_run`, `after_run`, `on_change`, `on_key`,
`on_confirm` and `should_confirm` callbacks. `on_key` can swallow or replace a
key before the control handles it, `on_confirm` can reject the user's answer
and keep the control open, and `should_confirm` can submit as soon as the
answer is complete:

```python
pin = Input(prompt="PIN", mask_text=True, max_length=4,
            should_confirm=lambda control: len(control.value) == 4).run()
```
<!-- --8<-- [end:overview] -->

## Documentation

Full documentation: [ptyork.github.io/get_rich](https://ptyork.github.io/get_rich)

## License

MIT. See [LICENSE](https://github.com/ptyork/get_rich/blob/main/LICENSE).
