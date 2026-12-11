# Dialogs

A `Dialog` puts several controls in one form and returns all their values.

![Filling in a form: a validation error, then a successful save](_images/walkthrough-dialog.gif)

## Building a form

```python
from get_rich import Chooser, Confirm, Dialog, Email, Input, Required, TextArea

dialog = Dialog(title_text="New user")
dialog.add_control("name", "Name", Input(validators=Required()))
dialog.add_control("email", "Email", Input(validators=[Required(), Email()]))
dialog.add_control("bio", "Bio", TextArea(height=3))
dialog.add_control("role", "Role", Chooser(choices=["Engineer", "Designer", "Product"]))
dialog.add_control("notify", "Email updates", Confirm(choices=["Yes", "No"]))

values = dialog.run()
# {"name": "Ada", "email": "ada@example.com", "bio": "...",
#  "role": ("Engineer", 0), "notify": ("Yes", 0)}, or None if cancelled
```

`add_control(name, label, control)` adds a control. `name` is its key in the
result, and its value is what the control's `run()` would return. The dialog
draws the label, so the control doesn't need a `prompt` or `title_text`.

Tab and Shift+Tab move between fields. Enter checks the field and moves to
the next. In a `TextArea`, Ctrl+J adds a line.

```
╭───────────────────────────── New user ─────────────────────────────╮
│[Name           Ada                                                ]│
│ Bio            Short bio...                                        │
│                                                                    │
│                                                                    │
│ Role             ● Engineer                                        │
│                  ○ Designer                                        │
│                  ○ Product                                         │
│ Email updates  ( Yes )  No                                         │
│                                                                    │
│                          Save      Cancel                          │
│                                                                    │
│ Tab/Shift+Tab Switch Field • Esc Cancel                            │
╰────────────────────────────────────────────────────────────────────╯
```

## Labels and layout

| Style key | Values | Default |
|---|---|---|
| `label_position` | `left`, or `above` for each label on its own line | `left` |
| `label_style` | any Rich style | none |
| `active_label_style` | added to the focused control's label | `bold` |
| `show_focus_brackets` | brackets in the margins around the focused control | `True` |
| `focus_bracket_style` | any Rich style | `bold` |
| `active_control_background` | a background for the focused control's row | none |
| `control_separator` | a string repeated as a line between controls, such as `"─"` | `""` |
| `control_max_height` | the most rows a control may take unless it sets its own `height` or `max_height` | `8` |

Labels on the left move above when they'd leave the controls less than 20
columns. A label of `""` keeps a control in the column with no label. A label
of `None` gives the control the full width and shows its own `prompt` or
`header_text`.

## Buttons

Each button is a `Button(label, on_press)`. `on_press` is called with the
dialog:

- **It returns `False`:** the dialog stays open.
- **It returns anything else:** the dialog closes and `run()` returns that
  value. `dialog.pressed` is the button's label.
- **No `on_press`:** the button cancels, and `run()` returns `None`. Esc
  presses it.

The defaults are `Button("Save", Dialog.save)` and `Button("Cancel")`.
`Dialog.save` validates every control and returns the dict of values. Write
your own to check fields against each other or return something else:

```python
from get_rich import Button, Dialog, Input, MinLength

def create(dialog: Dialog) -> dict | bool:
    if not dialog.validate():
        return False
    if dialog.value["password"] != dialog.value["again"]:
        dialog.add_error("Passwords don't match", field="again")
        return False
    return dialog.value

dialog = Dialog(title_text="Create account", buttons=[Button("Create", create), Button("Cancel")])
dialog.add_control("user", "User", Input())
dialog.add_control("password", "Password", Input(mask_text=True, validators=MinLength(8)))
dialog.add_control("again", "Again", Input(mask_text=True))
```

| Use | What it does |
|---|---|
| `dialog.value` | each control's value, by name |
| `dialog.control(name)` | the control itself |
| `dialog.validate()` | checks every control, shows the errors and focuses the first failure; `True` if all pass |
| `dialog.add_error(message, field=None)` | an error under that field, or above the buttons |

## Errors

`validate()` shows every field's error and focuses the first. After that,
fields are checked again as they're edited. The `error_mode` style sets where
errors go:

| `error_mode` | Field errors | `add_error` without a field |
|---|---|---|
| `inline` (default) | under each field | above the buttons |
| `summary` | listed above the buttons, as `Label: error` | above the buttons |

## Notes

A [`Note`](controls.md#note) in a dialog is skipped by Tab and left out of the
values. Set its `text` to update it, for example from `on_change`:

```python
from get_rich import NOTE_DANGER, NOTE_INFO, Dialog, Input, Note

strength = Note("Use at least 12 characters.", styles=NOTE_INFO)

def rate_password(dialog: Dialog) -> None:
    length = len(dialog.value["password"])
    strength.text = "Strong." if length >= 12 else f"{12 - length} more characters."

dialog = Dialog(title_text="Delete project", on_change=rate_password)
dialog.add_control("warning", None, Note("This can't be undone.", title_text="Danger", styles=NOTE_DANGER))
dialog.add_control("password", "Password", Input(mask_text=True))
dialog.add_control("strength", "", strength)
```

```
╭────────────────────────── Delete project ──────────────────────────╮
│                             × Danger ×                             │
│  This can't be undone.                                             │
│[Password  ••••                                                    ]│
│            i 8 more characters.                                    │
│                                                                    │
│                          Save      Cancel                          │
│                                                                    │
│ Tab/Shift+Tab Switch Field • Esc Cancel                            │
╰────────────────────────────────────────────────────────────────────╯
```

## Hooks

A dialog takes `before_run`, `after_run`, `on_change`, `on_key` and
`should_confirm`, called with the dialog. They run around the hooks of its
controls:

| When | Order |
|---|---|
| Start | the dialog's `before_run`, then each control's |
| Each key | the dialog's `on_key`, then the focused control's |
| A value changes | the control's `on_change`, then the dialog's |
| End | each control's `after_run`, then the dialog's |

The dialog's `should_confirm` presses the first button. A control's
`should_confirm` only checks that field.

## Colors

A theme styles the dialog and every control in it:

```python
from get_rich import OCEAN_BLUE, Dialog

dialog = Dialog(title_text="Ocean Blue", styles=OCEAN_BLUE)
```

Controls inherit the dialog's body, border, header, footer, error and
selection styles unless they set their own:

```python
dialog = Dialog(
    styles={
        "body_style": "bright_white on grey11",
        "border_style": "magenta",
        "label_style": "magenta",
        "active_label_style": "bold bright_magenta",
        "focus_bracket_style": "bold bright_magenta",
        "selection_style": "bold black on magenta",
        "button_style": "white on grey30",
    },
)
dialog.add_control("name", "Name", Input(styles={"input_style": "bold bright_yellow"}))
```
