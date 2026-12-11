# Validation and Hooks

## Validators

Pass one validator or a list to `Input` or `TextArea`. They run when the user
presses Enter, and the first failure is shown:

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

| Validator | Rejects |
|---|---|
| `Required()` | an empty value, or only spaces |
| `MinLength(length)` | fewer than `length` characters |
| `Regex(pattern)` | a value that doesn't match `pattern` in full |
| `Email()` | a value that doesn't look like an email address |
| `Number(minimum=None, maximum=None, integer=False)` | a value that isn't a number, or is out of range |

Each takes `message=`. All except `Required` accept an empty value.

Errors show below the control, or for choosers and `TextArea` in a box over
it. The `error_mode` style (`below` or `overlay`) changes this.

### Your own validators

Any function of the value works. Return `None` or `True` to accept, a string
to reject with that message, or `False` to reject with the default message.
Raising `ValueError` also rejects.

```python
def team_code(value: str) -> str | None:
    if not value.isupper():
        return "Use capital letters"
    return None

code = Input(prompt="Team code", validators=team_code).run()
```

A validator can also take the control as a second argument.

## Hooks

Every control takes these, each called with the control:

| Hook | When it runs | What its return value does |
|---|---|---|
| `before_run(control)` | once, before the first draw | nothing |
| `after_run(control)` | once, after the control closes | nothing |
| `on_change(control)` | after the text, cursor or highlighted item changes | nothing |
| `on_key(key, control)` | on every key, before the control handles it | `None` drops the key; a key name is handled in its place |
| `on_confirm(answer..., control)` | when the user confirms, after validators pass | `False` keeps the control open; a string is shown as the error |
| `should_confirm(control)` | after each key | `True` confirms, as if Enter were pressed |

`on_confirm` gets the answer in the shape `run()` returns it:

| Control | `on_confirm` is called with |
|---|---|
| `Input`, `TextArea` | `(value, control)` |
| `Confirm`, `Chooser`, `ShortcutChooser` | `(value, index, control)` |
| `MultiChooser` | `(values, indices, control)` |
| `FileChooser` | `(path, control)` |

Hooks and validators can take fewer arguments:
`on_confirm=lambda value, index: index != 0` works.

### Confirming automatically

```python
pin = Input(
    prompt="PIN",
    mask_text=True,
    max_length=4,
    should_confirm=lambda control: len(control.value) == 4,
).run()
```

Validators and `on_confirm` still run.

### Rejecting an answer

```python
from get_rich import Chooser

def not_production(value: str, index: int) -> bool | str:
    return value != "production" or "Use the deploy pipeline for production"

target, _ = Chooser(choices=["dev", "staging", "production"], on_confirm=not_production).run()
```

### Reacting to keys

Return the key, a different key name, or `None` to drop it:

```python
from get_rich import Chooser

def vim_keys(key: str, chooser: Chooser) -> str | None:
    return {"j": "DOWN_ARROW", "k": "UP_ARROW"}.get(key, key)

Chooser(choices=["One", "Two", "Three"], on_key=vim_keys).run()
```

### Updating as the user types

```python
from get_rich import TextArea

def count(area: TextArea) -> None:
    area.header_text = f"{len(area.value)}/280"

TextArea(title_text="Post", header_text="0/280", max_length=280, on_change=count).run()
```

For hooks on a dialog, see [Dialogs](dialogs.md#hooks).
