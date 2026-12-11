<p align="center">
  <img src="https://raw.githubusercontent.com/ptyork/get_rich/main/docs/_images/get-rich-logo-horizontal.png" alt="get-rich" width="500">
</p>

# Interactive menus, prompts, and forms for Python — built on Rich

[![PyPI](https://img.shields.io/pypi/v/get-rich)](https://pypi.org/project/get-rich/)
[![Python](https://img.shields.io/pypi/pyversions/get-rich)](https://pypi.org/project/get-rich/)
[![Tests](https://github.com/ptyork/get_rich/actions/workflows/tests.yml/badge.svg)](https://github.com/ptyork/get_rich/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/ptyork/get_rich/blob/main/LICENSE)

<!-- --8<-- [start:overview] -->
**Somewhere between `input()` and a full-screen app.** `get-rich` gives your
command-line scripts real interactive controls: arrow-key menus, checkbox
lists, file pickers, validated text fields, a text editor and multi-field
forms. Each one is a single call that draws in place, waits for an answer and
returns a plain Python value. Then your script carries on, and its output
scrolls on as before.

## Simple prompts

Each question is one call that returns the answer:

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

A `Dialog` puts several controls in one form, with labels, Tab between fields
and validation when the user saves:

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

Scripts often need a little more than a line of text from the user: pick a
branch, tick a few options, fill in three fields, confirm. `input()` and
`rich.prompt` ask one line at a time, with no arrow-key lists or forms. A
TUI framework like [Textual](https://textual.textualize.io/) can do anything,
even run inline, but it turns your script into an app with widgets, layouts
and an event loop. get-rich sits in between.

- **A function call, not an app.** `Chooser(choices=branches).run()` returns
  `("main", 0)`. No event loop, no async, no app class: drop a prompt into any
  script or Click, Typer or argparse command.
- **Stays in the flow of your terminal.** Controls draw below your output and
  disappear when answered, or stay as a record of the answer if you prefer.
  Nothing takes over the screen, so it works cleanly across Linux, macOS,
  Windows and over SSH.
- **Forms when one question isn't enough.** A `Dialog` lines up several
  controls with labels, moves between them with Tab, checks every field when
  the user saves and returns all the values in a dict.
- **Validation built in.** Ready-made `Required`, `MinLength`, `Regex`,
  `Email` and `Number` validators, or any function. The user can't leave a
  field with a bad answer, and sees why.
- **Sharp out of the box, deeply customizable.** Renders through your Rich
  `Console` with Rich markup, carefully crafted defaults and 22 themes verified
  for WCAG AA contrast (in both truecolor and 256-color terminals) — while every
  color, border, symbol, layout, key binding and message string can be tailored
  with plain dicts.
- **Testable and typed.** Pass scripted keys to `run()` to test your prompts
  without a terminal. Passes `mypy --strict`, and `run()` returns the exact
  type for each control.
- **Small and portable.** Pure Python built directly on Rich — no
  `prompt_toolkit`, no `curses`. Tested on Linux, macOS and Windows with Python
  3.10 to 3.14.

## How it compares

| Library | Ask with one call | Built on Rich | Native Windows | Multi-field forms | Best for |
|---|---|---|---|---|---|
| **`get-rich`** | Yes | Yes | Yes | Yes (`Dialog`) | Rich CLIs needing menus, file pickers, text areas, or inline forms |
| `rich.prompt` | Yes | Yes | Yes | No | Simple single-line text or choice prompts |
| [`beaupy`](https://github.com/petereon/beaupy) | Yes | Yes | Yes | No | Lightweight single-question Rich menus and inputs |
| [`questionary`](https://github.com/tmbo/questionary) / [`InquirerPy`](https://github.com/kazhala/InquirerPy) | Yes | No (`prompt_toolkit`) | Yes | No | `Inquirer.js`-style prompt sequences without Rich |
| [`simple-term-menu`](https://github.com/IngoMeyer441/simple-term-menu) / `curses` | Yes | No | No (POSIX) | No | Minimal Unix-only selection menus |
| [`Textual`](https://textual.textualize.io/) | No (custom App class + event loop) | Yes | Yes | Yes | Full TUI applications, dashboards, mouse-driven UIs |

`get-rich` is the only one with both: every question is one call, and a
`Dialog` gathers several into one form. If you're already using Rich (or
Typer) and want arrow-key menus, a file picker, a text editor, or a validated
form without pulling in `prompt_toolkit`, fighting `curses` on Windows, or
rewriting your script as an app, `get-rich` is built for that spot. For an app
that runs until the user quits (a dashboard, an editor, anything with a
mouse), use Textual — and in CI or with piped input, take answers from CLI
arguments instead.

## Installation

```bash
pip install get-rich
```

Install as `get-rich`, import as `get_rich`. Then browse a demo of every
control, each followed by its source code:

```bash
python -m get_rich
```

Or try it without installing using `uv`:

```bash
uvx get-rich
```

## The controls

| Control | Asks for | `run()` returns |
|---|---|---|
| `Input` | a line of text, masked for passwords, or a few lines like a chat box | `str` |
| `TextArea` | longer text in a scrolling box | `str` |
| `Confirm` | one of a row of answers, such as Yes / No | `(str, int)` |
| `Chooser` | one item from a list, filtered as you type if you like | `(str, int)` |
| `MultiChooser` | several items, with checkboxes | `(list[str], list[int])` |
| `ShortcutChooser` | one item by pressing its key | `(str, int)` |
| `FileChooser` | a file or folder | `Path` |
| `Dialog` | several of the above in one form | `dict` |
| `Note` | nothing: it shows a warning, hint or status line | `None` |

Cancelled choosers return `(None, None)`; cancelled `FileChooser` and `Dialog` return `None`.

<!-- --8<-- [end:overview] -->

## Documentation

The guide and API reference: [ptyork.github.io/get_rich](https://ptyork.github.io/get_rich)

## License

MIT. See [LICENSE](https://github.com/ptyork/get_rich/blob/main/LICENSE).
