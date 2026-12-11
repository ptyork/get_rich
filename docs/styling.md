# Styling

Styles and messages are dicts. Name only what you want to change.

## Themes

![The same chooser in three themes: Ocean Blue, Cyberpunk and Catppuccin Latte](_images/themes.png)

A theme styles a control or a whole dialog:

```python
from get_rich import CYBERPUNK, Chooser, Dialog

Chooser(choices=["Small", "Medium", "Large"], styles=CYBERPUNK).run()
Dialog(title_text="Settings", styles=CYBERPUNK)
```

There are 22, and `python -m get_rich` has a theme browser:

- `OCEAN_BLUE`, `FOREST_GREEN`, `SUNSET_ORANGE`, `PURPLE_HAZE`, `CYBERPUNK`,
  `MATRIX`, `BUBBLEGUM`, `TERMINAL_CLASSIC`, `MIDNIGHT_BLUE`, `CREAMSICLE`,
  `PAPER`
- Based on editor themes: `DRACULA`, `NORD`, `GRUVBOX_DARK`,
  `GRUVBOX_LIGHT`, `SOLARIZED_DARK`, `SOLARIZED_LIGHT`, `CATPPUCCIN_MOCHA`,
  `CATPPUCCIN_LATTE`, `TOKYO_NIGHT`, `MONOKAI`, `ONE_DARK`

`THEMES` maps each name to its theme. Themes use fixed colors, and each meets
WCAG AA contrast in both truecolor and 256 colors.

To adjust a theme, copy it:

```python
styles = {**CYBERPUNK, "selection_caret": "→"}
```

## Your own styles

Values are [Rich style strings](https://rich.readthedocs.io/en/stable/style.html)
such as `"bold white on dark_blue"`, or symbols and settings:

```python
from get_rich import Chooser

Chooser(
    choices=["Red", "Green", "Blue"],
    styles={
        "selection_style": "bold black on gold1",
        "selection_caret": "→",
        "border_style": "gold1",
        "header_style": "italic",
    },
    header_text="Pick a color",
).run()
```

The [Styles reference](references/styles.md) lists every key. Common ones:

| Key | Controls | What it styles |
|---|---|---|
| `body_style` | all | the background and text inside the frame |
| `border_style`, `header_style`, `footer_style` | all | the frame |
| `selection_style` | choosers, `Confirm` | the highlighted item |
| `selection_caret` | choosers | the `▶` beside the highlighted item |
| `selected_marker`, `unselected_marker` | choosers | the `● ○` or `☒ ☐` markers |
| `input_style`, `caret_style`, `mask_char` | `Input`, `TextArea` | the text, the caret and the password mask |
| `prompt_style` | `Input`, `Confirm` | the prompt |
| `prompt_char` | `Input` | the `>` after the prompt |
| `error_style` | all | error messages |

### Inactive controls

A control is inactive when another control in a dialog has focus, or after it
closes with `transient=False`. It then hides the caret and arrows and shows
its answer with markers (`●`, `☒`, `( Yes )`). `inactive_selection_style` and
`inactive_input_style` style it.

## Frames

Every control has a frame with an optional title, header and footer, all of
which take Rich markup:

```python
Chooser(
    choices=["Red", "Green", "Blue"],
    title_text="Colors",
    header_text="Pick [bold]one[/bold]",
    footer_text="Press ? for help",
).run()
```

| Style key | Values | Default |
|---|---|---|
| `show_border` | `True`, `False` | `True` (`False` for `Input`, `Confirm` and `Note`) |
| `header_location` | `inside_top`, `outside_top`, `inside_left`, `outside_left`, `inside_right`, `outside_right` | `inside_top` |
| `error_mode` | `below`, `overlay` | `overlay` for choosers and `TextArea`, `below` otherwise |

## Sizes

| | `None` (default) | `0` | a number |
|---|---|---|---|
| `width` | fits the content | the full terminal width | that many columns |
| `height` | fits the content | the full terminal height | that many rows, frame included |

`min_width`, `max_width` and `max_height` limit a control that fits its
content. Controls are never taller than the terminal; their content scrolls.

## Messages

Footer hints and error messages are `messages`, which you can reword or
translate:

```python
from get_rich import MultiChooser

MultiChooser(
    choices=["Tests", "Docs", "CI"],
    min_selected=1,
    messages={
        "nav_instructions": "↑↓ Mover",
        "toggle_instructions": "Espacio Marcar",
        "confirm_instructions": "Enter Aceptar",
        "cancel_instructions": "Esc Cancelar",
        "min_selected_error": "Elija al menos {min}",
    },
).run()
```

Set a footer message to `""` to hide it. The
[Messages reference](references/messages.md) lists every key.

## Notes

The note presets (`NOTE_DANGER`, `NOTE_WARNING`, `NOTE_SUCCESS` and
`NOTE_INFO`) are style dicts too:

```python
from get_rich import NOTE_WARNING, Note

Note("Disk is 91% full.", title_text="Warning", styles={**NOTE_WARNING, "show_border": True}).run()
```

A note's own keys are `glyph`, `glyph_style`, `glyph_position` (`auto`,
`title` or `text`), `text_style` and `padding`.
