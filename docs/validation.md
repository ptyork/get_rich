# Validation and Hooks

Validators check an answer before the control accepts it. Hooks are plain
callbacks that run at points in a control's life: before it starts, on each
key, when the value changes, when the user confirms, and after it closes.

## Validators

Pass one validator or a list to `Input` or `TextArea`. When the user presses
Enter, each runs in turn; the first to fail shows its message, and the
control stays open until the answer passes.

```python
from get_rich import Email, Input, MinLength, Number, Required

email = Input(prompt="Email", validators=[Required(), Email()]).run()
password = Input(prompt="Password", mask_text=True, validators=[Required(), MinLength(8)]).run()
age = Input(prompt="Age", validators=Number(minimum=13, maximum=120, integer=True)).run()
```

```
Age> 7
Enter a number from 13 to 120
```

The ready-made validators:

| Validator | Rejects |
|---|---|
| `Required()` | an empty value, or only spaces |
| `MinLength(length)` | fewer than `length` characters |
| `Regex(pattern)` | a value that doesn't match `pattern` in full |
| `Email()` | a value that doesn't look like an email address |
| `Number(minimum=None, maximum=None, integer=False)` | a value that isn't a number, or is out of range |

Each takes `message=` to say something else. All of them except `Required`
accept an empty value, so a field stays optional until you add `Required()`.

The error shows under the control, and the next key clears it. Choosers and
`TextArea` show it in a box over the control instead, which the next key
dismisses; the `error_mode` style switches between the two (`below` or
`overlay`).

### Your own validators

A validator is any function of the value. It returns `None` or `True` to
accept, a string to reject with that message, or `False` to reject with the
default message (the `validation_failed` message, "Invalid input"). Raising `ValueError` rejects with the
exception's message.

```python
def team_code(value: str) -> str | None:
    if not value.isupper():
        return "Use capital letters"
    return None

code = Input(prompt="Team code", validators=team_code).run()
```

A validator can also take the control as a second argument, to look at its
other settings.

`MultiChooser` checks `min_selected` and `max_selected` the same way. For any
control, `on_confirm` (below) can veto an answer.

## Hooks

Every control takes these, each called with the control so it can read the
control's state:

| Hook | When it runs | What its return value does |
|---|---|---|
| `before_run(control)` | once, before the first draw | nothing |
| `after_run(control)` | once, after the control closes | nothing |
| `on_change(control)` | after the text, cursor or highlighted item changes | nothing |
| `on_key(key, control)` | on every key, before the control sees it | `None` swallows the key; a key name is handled in its place |
| `on_confirm(answer..., control)` | when the user confirms, after validators pass | `False` keeps the control open; a string also shows it as the error |
| `should_confirm(control)` | after each key | `True` confirms at once, as if Enter were pressed |

`on_confirm` gets the answer in the shape `run()` returns it, then the
control:

| Control | `on_confirm` is called with |
|---|---|
| `Input`, `TextArea` | `(value, control)` |
| `Confirm`, `Chooser`, `ShortcutChooser` | `(value, index, control)` |
| `MultiChooser` | `(values, indices, control)` |
| `FileChooser` | `(path, control)` |

Hooks and validators may take fewer arguments than they're offered:
`on_confirm=lambda value, index: index != 0` works.

### Confirming automatically

`should_confirm` submits as soon as the answer is complete. Validators and
`on_confirm` still run, so a bad answer still shows its error:

```python
pin = Input(
    prompt="PIN",
    mask_text=True,
    max_length=4,
    should_confirm=lambda control: len(control.value) == 4,
).run()
```

### Vetoing an answer

```python
from get_rich import Chooser

def not_production(value: str, index: int) -> bool | str:
    return value != "production" or "Use the deploy pipeline for production"

target, _ = Chooser(choices=["dev", "staging", "production"], on_confirm=not_production).run()
```

### Reacting to keys

`on_key` sees every key first. Return the key to let the control handle it,
another key name to handle that instead, or `None` to ignore it:

```python
from get_rich import Chooser

# Vim-style j and k, without changing the key bindings
def vim_keys(key: str, chooser: Chooser) -> str | None:
    return {"j": "DOWN_ARROW", "k": "UP_ARROW"}.get(key, key)

Chooser(choices=["One", "Two", "Three"], on_key=vim_keys).run()
```

### Updating as the user types

`on_change` can change other parts of the control, such as its header:

```python
from get_rich import TextArea

def count(area: TextArea) -> None:
    area.header_text = f"{len(area.value)}/280"

TextArea(title_text="Post", header_text="0/280", max_length=280, on_change=count).run()
```

In a [dialog](dialogs.md#hooks), the dialog's own hooks wrap the hooks of its
controls.
