# Keys and Cancelling

## Default keys

| Action | `Input` / `TextArea` | Choosers | `Confirm` |
|---|---|---|---|
| confirm | Enter | Enter | Enter |
| cancel | Esc, with `cancellable=True` | Esc | Esc, with `cancellable=True` |
| newline | Ctrl+J (`TextArea`, and `Input` with `multiline=True`) | | |
| left / right | ← / → | | ←, ↑, Shift+Tab / →, ↓, Tab |
| up / down | ↑ / ↓ (`TextArea`) | ↑ / ↓ | |
| home / end | Home / End | Home / End | Home / End |
| page_up / page_down | Page Up / Page Down (`TextArea`) | Page Up / Page Down | |
| backspace / delete | Backspace / Delete | Backspace (in the filter) | |
| tab | Tab (`TextArea`, expands to `tab_size` spaces) | | |
| select | | Space (`MultiChooser`) | |

In a `Dialog`, Tab and Shift+Tab move between controls, and Enter moves to
the next one.

## Changing keys

Pass `keybindings` with the actions to change; the rest keep their defaults.
Each action takes a list of keys:

```python
from get_rich import Chooser, TextArea

# W and S as well as the arrows
Chooser(
    choices=["Forward", "Back", "Left", "Right"],
    keybindings={"up": ["w", "UP_ARROW"], "down": ["s", "DOWN_ARROW"]},
).run()

# Enter adds a line, and Ctrl+D saves
TextArea(keybindings={"newline": ["ENTER"], "confirm": ["CTRL_D"]}).run()
```

Key names are the printable character itself (`"q"`, `"Q"`, `"?"`) or one
of: `ENTER`, `TAB`, `SHIFT_TAB`, `ESC`, `BACKSPACE`, `SPACE`, `UP_ARROW`,
`DOWN_ARROW`, `LEFT_ARROW`, `RIGHT_ARROW`, `HOME`, `END`, `PAGE_UP`,
`PAGE_DOWN`, `INSERT`, `DELETE`, `F1` to `F12`, `CTRL_A` to `CTRL_Z`, and
`CTRL_` with an arrow, `HOME`, `END`, `PAGE_UP`, `PAGE_DOWN` or `DELETE`.
Not every terminal sends every combination; Ctrl+Enter usually arrives as
`CTRL_J`.

For a key that does something other than an existing action, use an
[`on_key` hook](validation.md#reacting-to-keys).

## Cancelling

Esc cancels a control only if it's `cancellable`, and its footer says so with
"Esc Cancel". `run()` then returns `None` (or `(None, None)`), and the control
leaves nothing on screen, even with `transient=False`.

| Control | Cancellable by default |
|---|---|
| `Chooser`, `MultiChooser`, `ShortcutChooser`, `FileChooser` | yes: backing out of a menu is expected |
| `Input`, `TextArea`, `Confirm` | no: they ask a question, so `run()` always returns an answer |
| `Dialog` | yes, if it has a cancel button (a `Button` without `on_press`) for Esc to press |

Pass `cancellable=True` or `cancellable=False` to change it. In a chooser
with filtering, the first Esc clears the filter text and the next one
cancels. Inside a `Dialog`, Esc also clears a focused chooser's filter text
first, and otherwise presses the dialog's cancel button.

Ctrl+C is never a cancel: it raises `KeyboardInterrupt`, like `input()` and
every other Python program, after putting the terminal back to normal.

!!! note "Platform notes"
    - **Windows:** Works in Windows Terminal, PowerShell and `cmd.exe`. Git Bash
      / Mintty PTYs on Windows aren't supported by Python's `msvcrt` (use
      Windows Terminal or `winpty`). Multi-line paste sends Enter (`\r`) per
      line rather than bracketed paste.
    - **macOS and Linux:** Uses `termios` with bracketed paste enabled only on
      attached TTYs (so prompting on `stderr` never pollutes captured `stdout`).
    - **Legacy / non-UTF consoles:** Multi-line dialog focus brackets and
      chooser markers automatically degrade to ASCII (`|`, `(*)` / `( )`,
      `[x]` / `[ ]`).

## Testing with scripted keys

`run()` takes a `reader`: anything with a `read_key()` method that returns the
next key name, used as a context manager. Pass one with a list of keys to
test your prompts without a terminal:

```python
from io import StringIO

from rich.console import Console
from get_rich import Chooser, Input


class ScriptedKeys:
    def __init__(self, *keys: str) -> None:
        self.keys = list(keys)

    def __enter__(self) -> "ScriptedKeys":
        return self

    def __exit__(self, *exc: object) -> None:
        pass

    def read_key(self) -> str:
        return self.keys.pop(0)


def quiet_console() -> Console:
    return Console(file=StringIO())


def test_pick_second_color() -> None:
    chooser = Chooser(choices=["Red", "Green", "Blue"], console=quiet_console())
    assert chooser.run(reader=ScriptedKeys("DOWN_ARROW", "ENTER")) == ("Green", 1)


def test_name_is_required() -> None:
    name = Input(validators=lambda value: bool(value.strip()), console=quiet_console())
    # Enter on an empty name is rejected, so the control waits for more keys.
    assert name.run(reader=ScriptedKeys("ENTER", "A", "d", "a", "ENTER")) == "Ada"
```

A space is `"SPACE"`. The `Console(file=StringIO())` keeps the drawing out of
your test output.

To read keys yourself, `get_key_reader()` returns the reader the controls
use, for the current platform:

```python
from get_rich import get_key_reader

with get_key_reader() as keys:
    key = keys.read_key()  # "a", "ENTER", "CTRL_S", ...
```
