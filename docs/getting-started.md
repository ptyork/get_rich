# Getting Started

This page installs get-rich, asks a first question, and covers what every
control has in common: what `run()` returns, what Esc does, and how controls
fit in with the rest of your output.

## Installation

get-rich is on PyPI as `get-rich` and imports as `get_rich`. It needs Python
3.10 or later.

=== "pip"
    ```bash
    pip install get-rich
    ```

=== "uv"
    ```bash
    uv add get-rich
    ```

=== "poetry"
    ```bash
    poetry add get-rich
    ```

To see every control in action, run the demo browser. Each demo shows its
source code when it finishes, ready to copy:

```bash
python -m get_rich
```

Or run it directly without installing via `uv`:

```bash
uvx get-rich
```

## A first question

```python
from get_rich import Chooser

color, index = Chooser(title_text="Pick a color", choices=["Red", "Green", "Blue"]).run()
print(f"You picked {color}")
```

`run()` draws the control below whatever is already on screen, handles keys
until the user answers, removes the control and returns the answer. There's
no app to start and nothing to clean up: the next line of your script runs as
soon as the user presses Enter.

## What comes back

Each control returns a plain Python value, typed for that control:

| Control | `run()` returns | If cancelled |
|---|---|---|
| `Input`, `TextArea` | `str` | `None` |
| `Confirm`, `Chooser`, `ShortcutChooser` | `(value, index)` | `(None, None)` |
| `MultiChooser` | `(values, indices)` | `(None, None)` |
| `FileChooser` | `Path` | `None` |
| `Dialog` | whatever the pressed button returns: by default a `dict` of every control's value | `None` |
| `Note` | `None` (it only shows text) | |

A `MultiChooser` confirmed with nothing ticked returns `([], [])`; pass
`min_selected=1` to require at least one.

## Cancelling

Esc backs out of a menu: the choosers can be cancelled, and then return
`(None, None)` (or `None` for a `FileChooser`). `Input`, `TextArea` and
`Confirm` ask a question, so Esc does nothing and `run()` always returns an
answer. Pass `cancellable=True` or `False` to change either:

```python
from get_rich import Input

name = Input(prompt="Name", cancellable=True).run()
if name is None:
    raise SystemExit("Cancelled")
```

The footer says "Esc Cancel" whenever Esc works. Ctrl+C is never a cancel: it
raises `KeyboardInterrupt`, the same as at an `input()` prompt. See
[Keys and Cancelling](keys.md) for the details.

## Working alongside your output

Controls draw with a Rich `Console`. Pass your own with `console=` so they
share its settings, such as its width or a recording console:

```python
from rich.console import Console
from get_rich import Confirm

console = Console()
console.print("[bold]Deploying[/bold] web-1, web-2 and web-3")
answer, _ = Confirm(prompt="Continue?", choices=["Yes", "No"], console=console).run()
```

By default a control disappears once answered, so the screen holds only what
your script prints. With `transient=False` the answered control stays, as a
record of the question and the answer:

```python
from get_rich import Input

host = Input(prompt="Host", default_value="localhost", transient=False).run()
```

```
Host> db.example.com
```

A cancelled control always disappears.

!!! note "get-rich needs a keyboard"
    Controls read keys straight from the terminal. In CI, a cron job or with
    piped input there's nobody to answer, so take values from arguments or
    environment variables there and prompt only when `sys.stdin.isatty()`.

## What's next

- See every control in the [Controls](controls.md) tour.
- Put several questions in one form with a [Dialog](dialogs.md).
- Check answers with [validators](validation.md).
- Make it yours with [themes and styles](styling.md).
