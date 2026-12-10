<div style="text-align: center; margin-bottom: 2em;">
  <img src="_images/get-rich-logo-horizontal.png" alt="get-rich" style="max-width: 500px; width: 100%;">
</div>

# Interactive terminal prompts for Python, built on Rich

--8<-- "README.md:overview"

## Return values and hooks

Each hook receives the control, so it can read any of the control's state.
`on_confirm` receives the answer first, in the same shape `run()` returns it,
then the control:

| Control | `run()` returns | `on_confirm` is called with |
|---|---|---|
| `Input`, `TextArea` | `str`, or `None` on cancel | `(value, control)` |
| `Confirm` | `(value, index)`, or `(None, None)` | `(value, index, control)` |
| `Chooser`, `ShortcutChooser` | `(value, index)`, or `(None, None)` | `(value, index, control)` |
| `MultiChooser` | `(values, indices)`, or `(None, None)` | `(values, indices, control)` |
| `FileChooser` | `Path`, or `None` | `(path, control)` |

Validators and `on_confirm` may take fewer arguments than they are offered:
`on_confirm=lambda value, index: index != 0` and `def check(value): ...` both
work.

| Hook | When it runs | What its return value does |
|---|---|---|
| `before_run(control)` | once, before the first draw | ignored |
| `after_run(control)` | once, after the control closes | ignored |
| `on_change(control)` | after the text, cursor or highlighted item changes | ignored |
| `on_key(key, control)` | for every key, before the control handles it | `None` swallows the key; a key name is handled instead |
| `on_confirm(...)` | when the user confirms, after validation passes | `False` keeps the control open |
| `should_confirm(control)` | after the control handles each key | `True` confirms without waiting for the confirm key; validators and `on_confirm` still run |

### Hooks in a dialog

A `Dialog` takes the same six hooks, called with the dialog instead of a
control. They wrap the hooks of the controls inside it:

| When | Order |
|---|---|
| Start | dialog `before_run`, then each control's `before_run` in the order added |
| Each key | dialog `on_key`, then the focused control's `on_key` |
| Save | each control's validators and `on_confirm`, then the dialog's `on_confirm(values, dialog)` |
| End | each control's `after_run`, then the dialog's `after_run` |

The dialog's `on_change` runs after a key changes any control's value. Before
a control's `after_run`, its `result` is set to its value after Save, or to its
cancel value (`None` or `(None, None)`) after Cancel, as if it had run on its
own.

Inside a dialog, a control's `should_confirm` (like its confirm key) checks
only that field and shows its error; it never saves or closes the dialog. The
dialog's own `should_confirm` saves the whole dialog.

## Default keys

Pass `keybindings={"action": ["KEY", ...]}` to change any of these. Actions you
leave out keep their defaults.

| Action | `Input` / `TextArea` | Choosers | `Confirm` |
|---|---|---|---|
| confirm | `ENTER` | `ENTER` | `ENTER` |
| cancel | `ESC`, `CTRL_C` | `ESC`, `CTRL_C` | `ESC`, `CTRL_C` |
| newline | `CTRL_J` (`TextArea`) | | |
| left / right | `LEFT_ARROW` / `RIGHT_ARROW` | | `LEFT_ARROW`, `UP_ARROW`, `SHIFT_TAB` / `RIGHT_ARROW`, `DOWN_ARROW`, `TAB` |
| up / down | `UP_ARROW` / `DOWN_ARROW` (`TextArea`) | `UP_ARROW` / `DOWN_ARROW` | |
| home / end | `HOME` / `END` | `HOME` / `END` | `HOME` / `END` |
| page_up / page_down | `PAGE_UP` / `PAGE_DOWN` (`TextArea`) | `PAGE_UP` / `PAGE_DOWN` | |
| backspace / delete | `BACKSPACE` / `DELETE` | `BACKSPACE` (filter) | |
| select | | `SPACE` (`MultiChooser`) | |

`Dialog` adds `next` (`TAB`) and `previous` (`SHIFT_TAB`).

Key names are the printable character itself (`"q"`, `"Q"`, `"?"`) or one of:
`ENTER`, `TAB`, `SHIFT_TAB`, `ESC`, `BACKSPACE`, `SPACE`, `UP_ARROW`,
`DOWN_ARROW`, `LEFT_ARROW`, `RIGHT_ARROW`, `HOME`, `END`, `PAGE_UP`,
`PAGE_DOWN`, `INSERT`, `DELETE`, `F1` to `F12`, `CTRL_A` to `CTRL_Z`, and
`CTRL_` with an arrow, `HOME`, `END`, `PAGE_UP`, `PAGE_DOWN` or `DELETE`.
Terminals don't all send every combination; Ctrl+Enter usually arrives as
`CTRL_J`.

## Frames and layout

| Style key | Values | Default |
|---|---|---|
| `show_border` | `True`, `False` | `True` (`False` for `Input` and `Confirm`) |
| `header_location` | `inside_top`, `outside_top`, `inside_left`, `outside_left`, `inside_right`, `outside_right` | `inside_top` |
| `error_mode` | `below` (under the control), `overlay` (a panel the next key dismisses) | `below` (`overlay` for choosers and `TextArea`) |

`width=None` fits the content, `width=0` fills the terminal, and a positive
number fixes the width in columns. Choosers take a fixed `height` (including
the frame) or a `max_height`, and long lists scroll; `TextArea` takes `height`.
With `transient=False`, a confirmed control stays on screen after it closes.

## Messages

The footer instructions, error texts and labels are all in `messages`, so you
can reword or translate them:

```python
from get_rich import MultiChooser

MultiChooser(
    choices=["Tests", "Docs", "CI"],
    min_selected=1,
    messages={
        "nav_instructions": "↑↓ Mover",
        "confirm_instructions": "Enter Aceptar",
        "min_selected_error": "Elija al menos {min}",
    },
).run()
```

See [Messages](references/messages.md) for every key.
