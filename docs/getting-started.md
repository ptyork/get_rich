# Getting Started

## Installation

get-rich needs Python 3.10 or later.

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

To browse demos of every control, each followed by its source:

```bash
python -m get_rich
```

On Windows, use Windows Terminal, PowerShell or `cmd.exe`. Git Bash's mintty
terminal isn't supported.

## A first question

```python
from get_rich import Chooser

color, index = Chooser(title_text="Pick a color", choices=["Red", "Green", "Blue"]).run()
print(f"You picked {color}")
```

`run()` draws the control, waits for an answer, clears the control and returns
the answer.

## What comes back

| Control | `run()` returns | If cancelled |
|---|---|---|
| `Input`, `TextArea` | `str` | `None` |
| `Confirm`, `Chooser`, `ShortcutChooser` | `(value, index)` | `(None, None)` |
| `MultiChooser` | `(values, indices)` | `(None, None)` |
| `FileChooser` | `Path` | `None` |
| `Dialog` | what the pressed button returns; by default a `dict` of every value | `None` |
| `Note` | `None` | |

A `MultiChooser` confirmed with nothing ticked returns `([], [])`. Use
`min_selected=1` to require at least one.

## Cancelling

Esc cancels the choosers. `Input`, `TextArea` and `Confirm` ignore it unless
you pass `cancellable=True`:

```python
from get_rich import Input

name = Input(prompt="Name", cancellable=True).run()
if name is None:
    raise SystemExit("Cancelled")
```

## Your console and output

Pass `console=` to draw on your own Rich `Console`:

```python
from rich.console import Console
from get_rich import Confirm

console = Console()
console.print("[bold]Deploying[/bold] web-1, web-2 and web-3")
answer, _ = Confirm(prompt="Continue?", choices=["Yes", "No"], console=console).run()
```

Answered controls clear themselves. Pass `transient=False` to leave the
answer on screen:

```python
from get_rich import Input

host = Input(prompt="Host", default_value="localhost", transient=False).run()
```

```
Host> db.example.com
```

## What's next

- [Controls](controls.md): every control, with examples.
- [Dialogs](dialogs.md): several questions in one form.
- [Validation and Hooks](validation.md): checking answers.
- [Styling](styling.md): themes and styles.
