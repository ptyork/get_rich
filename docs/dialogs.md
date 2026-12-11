# Dialogs

A `Dialog` asks several questions at once. It lines the controls up under
labels, moves between them with Tab, checks every answer when the user saves,
and returns all the values together.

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

`add_control(name, label, control)` adds a control: `name` is its key in the
result, and each value is what that control's `run()` would have returned.
Any control works, configured as usual, except that the dialog draws the
label, so the control needs no `prompt` or `title_text`.

The user moves with Tab and Shift+Tab. Enter checks the field and moves to the
next one, and from the last field to the buttons, so a form can be filled in
with Enter alone. In a `TextArea`, Ctrl+J adds a line (and you can bind another
key to `"tab"` if you want indentation inside a dialog). In a `FileChooser`,
Enter opens folders while staying in the field, and in any filtering chooser
the first Esc clears the filter before cancelling the dialog. The footer shows
the focused control's own keys, such as `↑↓ Navigate` and `Space Toggle`.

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

The brackets in the margin mark the focused control, and its label turns
bold. A control without focus shows its answer with a marker: `●` for a
chooser's pick, `☒` for each ticked box, and `( Yes )` for a `Confirm`.

## Labels and layout

Labels sit in a column on the left, as wide as the longest label, so every
control starts at the same place. Dialog styles change the layout:

| Style key | Values | Default |
|---|---|---|
| `label_position` | `left`, or `above` for each label on its own line | `left` |
| `label_style` | any Rich style | none |
| `active_label_style` | added to the focused control's label | `bold` |
| `show_focus_brackets` | brackets in the margins around the focused control | `True` |
| `focus_bracket_style` | any Rich style | `bold` |
| `active_control_background` | a background for the focused control's row | none |
| `control_separator` | a string repeated to draw a line between controls, such as `"─"` | `""` (no lines) |
| `control_max_height` | the most rows a control may take, unless it sets its own `height` or `max_height`; longer lists scroll | `8` |

If labels on the left would leave the controls less than 20 columns, they move
above automatically. A label of `""` keeps a control in the column with an
empty label. A label of `None` lets the control use the full width and show
its own `prompt` or `header_text`, which suits a notes `TextArea` or a
[note](#notes).

## Buttons

The buttons decide what `run()` returns. Each is a `Button(label, on_press)`,
and `on_press` is called with the dialog when the button is pressed:

- **It returns `False`:** the dialog stays open, showing any errors.
- **It returns anything else:** the dialog closes and `run()` returns that
  value. `dialog.pressed` is the button's label.
- **A button without `on_press`** cancels: `run()` returns `None`, and Esc
  presses it.

The defaults are `Button("Save", Dialog.save)` and `Button("Cancel")`.
`Dialog.save` checks every control and returns the dict of values. Write your
own to check fields against each other, or to return something else:

```python
from get_rich import Button, Dialog, Input, MinLength

def create(dialog: Dialog) -> dict | bool:
    if not dialog.validate():  # every control's validators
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

A button's `on_press` can use these:

| Use | What it does |
|---|---|
| `dialog.value` | each control's value, by name |
| `dialog.control(name)` | the control itself, to read or change it |
| `dialog.validate()` | checks every control, shows the errors and focuses the first failure; `True` if all pass |
| `dialog.add_error(message, field=None)` | an error under that field (moving focus to it), or above the buttons |

Tabbing to the buttons always lands on the first one, and the arrow keys move
between them. A dialog without a cancel button can't be cancelled: Esc does
nothing, and the footer doesn't offer it.

## Errors

`dialog.validate()` (which `Dialog.save` calls) shows every field's error at
once, not one at a time, and moves focus to the first. After that, each edit
checks the field again, so an error disappears as soon as the value is
valid. The `error_mode` style decides where errors go:

| `error_mode` | Field errors | `add_error` without a field |
|---|---|---|
| `inline` (default) | under each field | above the buttons |
| `summary` | listed above the buttons, each as `Label: error` | above the buttons |

## Notes

A [`Note`](controls.md#note) adds text the user doesn't answer: a warning at
the top, a hint under a field. Tab skips it and it isn't in the values. Set
its `text` to change what it says, for example from the dialog's `on_change`:

```python
from get_rich import NOTE_DANGER, NOTE_INFO, Dialog, Input, Note

strength = Note("Use at least 12 characters.", styles=NOTE_INFO)

def rate_password(dialog: Dialog) -> None:
    length = len(dialog.value["password"])
    strength.text = "Strong." if length >= 12 else f"{12 - length} more characters."

dialog = Dialog(title_text="Delete project", on_change=rate_password)
dialog.add_control("warning", None, Note("This can't be undone.", title_text="Danger", styles=NOTE_DANGER))
dialog.add_control("password", "Password", Input(mask_text=True))
dialog.add_control("strength", "", strength)  # "" lines it up with the fields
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

A note wraps to the dialog's width rather than making the dialog wider.

## Hooks

A dialog takes `before_run`, `after_run`, `on_change`, `on_key` and
`should_confirm`, called with the dialog. They wrap the hooks of the controls
inside it:

| When | Order |
|---|---|
| Start | the dialog's `before_run`, then each control's, in the order added |
| Each key | the dialog's `on_key`, then the focused control's |
| A value changes | the control's `on_change`, then the dialog's |
| End | each control's `after_run`, then the dialog's |

The dialog's `should_confirm` presses the first button when it returns
`True`. A control's own `should_confirm` only checks that field; nothing a
control does closes the dialog. Before each control's `after_run`, its
`result` is set as if it had run on its own: its value if a button with
`on_press` closed the dialog, otherwise its cancel value.

## Colors

A theme colors the whole dialog, including every control inside that hasn't
set its own colors:

```python
from get_rich import OCEAN_BLUE, Dialog

dialog = Dialog(title_text="Ocean Blue", styles=OCEAN_BLUE)
```

The dialog's `body_style` is the background and text color, inherited by the
controls along with its header, footer, border and error styles. Its
`selection_style` colors the focused button and the highlight in every
chooser and `Confirm`, and `inactive_selection_style` colors their answers
when they don't have focus. `button_style` colors the buttons; give it a
background so they read as buttons. A control keeps any style it set itself:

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

See [Styling](styling.md) for themes and the rest of the style keys.
