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
| tab | Tab (`TextArea`) | | |
| select | | Space (`MultiChooser`) | |

In a `Dialog`, Tab and Shift+Tab move between controls, and Enter moves to
the next one.

## Changing keys

Pass `keybindings` with the actions to change. Each takes a list of keys:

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

Key names are a printable character (`"q"`, `"Q"`, `"?"`) or one of:
`ENTER`, `TAB`, `SHIFT_TAB`, `ESC`, `BACKSPACE`, `SPACE`, `UP_ARROW`,
`DOWN_ARROW`, `LEFT_ARROW`, `RIGHT_ARROW`, `HOME`, `END`, `PAGE_UP`,
`PAGE_DOWN`, `INSERT`, `DELETE`, `F1` to `F12`, `CTRL_A` to `CTRL_Z`, and
`CTRL_` with an arrow, `HOME`, `END`, `PAGE_UP`, `PAGE_DOWN` or `DELETE`.
Ctrl+Enter usually arrives as `CTRL_J`.

For other keys, use an [`on_key` hook](validation.md#reacting-to-keys).

## Cancelling

Esc cancels choosers, and dialogs that have a cancel button. `Input`,
`TextArea` and `Confirm` need `cancellable=True`, and `cancellable=False`
stops a chooser being cancelled. A cancelled control returns `None`, or
`(None, None)` where it would return a tuple.

In a chooser with filter text, the first Esc clears the filter.

## Testing with scripted keys

`run()` takes a `reader`: a context manager with a `read_key()` method. Pass
one that returns a list of keys to test prompts without a terminal:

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
    # The first Enter is rejected, so the control reads more keys.
    assert name.run(reader=ScriptedKeys("ENTER", "A", "d", "a", "ENTER")) == "Ada"
```

A space is `"SPACE"`.

To read keys yourself, use `get_key_reader()`:

```python
from get_rich import get_key_reader

with get_key_reader() as keys:
    key = keys.read_key()  # "a", "ENTER", "CTRL_S", ...
```
