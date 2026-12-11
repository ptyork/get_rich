<p align="center">
  <img src="https://raw.githubusercontent.com/ptyork/get_rich/main/docs/_images/get-rich-logo-horizontal.png" alt="get-rich" width="500">
</p>

# Interactive menus, prompts, and forms for Python — built on Rich

[![PyPI](https://img.shields.io/pypi/v/get-rich)](https://pypi.org/project/get-rich/)
[![Python](https://img.shields.io/pypi/pyversions/get-rich)](https://pypi.org/project/get-rich/)
[![Tests](https://github.com/ptyork/get_rich/actions/workflows/tests.yml/badge.svg)](https://github.com/ptyork/get_rich/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/ptyork/get_rich/blob/main/LICENSE)

<!-- --8<-- [start:overview] -->
**Somewhere between `input()` and a full-screen app.** get-rich gives
command-line scripts interactive controls: arrow-key menus, checkbox lists,
file pickers, validated text fields, a text editor and forms. Each is one call
that draws in place and returns a plain Python value.

## Simple prompts

<p align="center">
  <img src="https://raw.githubusercontent.com/ptyork/get_rich/main/docs/_images/walkthrough-prompts.gif" alt="A script asking for a project name, a license, some options and a confirmation" width="680">
</p>

```python
from get_rich import Chooser, Confirm, Input, MultiChooser

name = Input(prompt="Project name", transient=False).run()
chosen_license, _ = Chooser(title_text="License", choices=["MIT", "Apache-2.0", "GPL-3.0"]).run()
extras, _ = MultiChooser(title_text="Include", choices=["Tests", "Docs", "CI", "Docker"]).run()
answer, _ = Confirm(prompt=f"Create {name}?", choices=["Yes", "No"]).run()
```

## Multi-valued forms

<p align="center">
  <img src="https://raw.githubusercontent.com/ptyork/get_rich/main/docs/_images/walkthrough-dialog.gif" alt="Filling in a form: a validation error, then a successful save" width="680">
</p>

```python
from get_rich import Chooser, Confirm, Dialog, Email, Input, MultiChooser, Required

dialog = Dialog(title_text="New user")
dialog.add_control("name", "Name", Input(validators=Required()))
dialog.add_control("email", "Email", Input(validators=[Required(), Email()]))
dialog.add_control("role", "Role", Chooser(choices=["Engineer", "Designer", "Product"]))
dialog.add_control("topics", "Newsletters", MultiChooser(choices=["Releases", "Security", "Events"]))
dialog.add_control("admin", "Admin", Confirm(choices=["Yes", "No"], default_index=1))

values = dialog.run()  # a dict of every answer, or None if cancelled
```

## Why get-rich

`input()` and `rich.prompt` ask one line at a time. A TUI framework like
[Textual](https://textual.textualize.io/) can do anything, but your script
becomes an app with widgets, layouts and an event loop. get-rich sits in
between.

- **A function call, not an app.** `Chooser(choices=branches).run()` returns
  `("main", 0)`. Use it in any script or Click, Typer or argparse command.
- **Inline.** Controls draw below your output and clear when answered, or
  stay on screen with `transient=False`.
- **Validation.** `Required`, `MinLength`, `Regex`, `Email` and `Number`
  validators, or any function.
- **Good-looking defaults, fully customizable.** 22 built-in themes, and
  every color, border, symbol, key binding and message can be changed with a
  dict. Renders through your Rich `Console`.
- **Testable and typed.** Pass scripted keys to `run()` in tests. Checked
  with `mypy --strict`.
- **Portable.** Built on Rich, without `prompt_toolkit` or `curses`. Tested on
  Linux, macOS and Windows with Python 3.10 to 3.14.

## How it compares

| Library | Ask with one call | Built on Rich | Native Windows | Multi-field forms | Best for |
|---|---|---|---|---|---|
| **get-rich** | Yes | Yes | Yes | Yes (`Dialog`) | Menus, file pickers, text areas and forms in Rich CLIs |
| `rich.prompt` | Yes | Yes | Yes | No | Single-line text and choice prompts |
| [beaupy](https://github.com/petereon/beaupy) | Yes | Yes | Yes | No | Lightweight menus and inputs |
| [questionary](https://github.com/tmbo/questionary) / [InquirerPy](https://github.com/kazhala/InquirerPy) | Yes | No (`prompt_toolkit`) | Yes | No | Inquirer.js-style prompt sequences |
| [simple-term-menu](https://github.com/IngoMeyer441/simple-term-menu) | Yes | No | No | No | Minimal Unix selection menus |
| [Textual](https://textual.textualize.io/) | No (custom App class + event loop) | Yes | Yes | Yes | Full TUI applications |

## Installation

```bash
pip install get-rich
```

To browse demos of every control, each followed by its source:

```bash
python -m get_rich
```

Or without installing:

```bash
uvx get-rich
```

## The controls

| Control | Asks for | `run()` returns |
|---|---|---|
| `Input` | a line of text, or a few lines like a chat box | `str` |
| `TextArea` | longer text in a scrolling box | `str` |
| `Confirm` | one of a row of answers, such as Yes / No | `(str, int)` |
| `Chooser` | one item from a list, optionally filtered | `(str, int)` |
| `MultiChooser` | several items, with checkboxes | `(list[str], list[int])` |
| `ShortcutChooser` | one item by pressing its key | `(str, int)` |
| `FileChooser` | a file or folder | `Path` |
| `Dialog` | several of the above in one form | `dict` |
| `Note` | nothing; shows a warning, hint or status line | `None` |

A cancelled control returns `None`, or `(None, None)` where it would return a
tuple.

<!-- --8<-- [end:overview] -->

## Documentation

The guide and API reference: [ptyork.github.io/get_rich](https://ptyork.github.io/get_rich)

## License

MIT. See [LICENSE](https://github.com/ptyork/get_rich/blob/main/LICENSE).
