# Styling

Everything you see can be changed: colors, symbols, the frame, the size, and
every word in the footers and error messages. Each is a plain dictionary in
which you name only what you want to change; everything else keeps its
default.

## Themes

![The same chooser in three themes: Ocean Blue, Cyberpunk and Catppuccin Latte](_images/themes.png)

A theme styles any control, or a whole dialog:

```python
from get_rich import CYBERPUNK, Chooser, Dialog

Chooser(choices=["Small", "Medium", "Large"], styles=CYBERPUNK).run()
Dialog(title_text="Settings", styles=CYBERPUNK)
```

There are 22, and `python -m get_rich` has a browser to try them all:

- **get-rich originals:** `OCEAN_BLUE`, `FOREST_GREEN`, `SUNSET_ORANGE`,
  `PURPLE_HAZE`, `CYBERPUNK`, `MATRIX`, `BUBBLEGUM`, `TERMINAL_CLASSIC`,
  `MIDNIGHT_BLUE`, `CREAMSICLE`, and `PAPER` (black on white).
- **Popular editor and terminal themes:** `DRACULA`, `NORD`, `GRUVBOX_DARK`,
  `GRUVBOX_LIGHT`, `SOLARIZED_DARK`, `SOLARIZED_LIGHT`, `CATPPUCCIN_MOCHA`,
  `CATPPUCCIN_LATTE`, `TOKYO_NIGHT`, `MONOKAI`, `ONE_DARK`.

`THEMES` maps each name to its theme, for letting users pick one. Themes use
fixed colors, so they look the same whatever your terminal's color scheme,
and every one is tested for readable contrast (WCAG AA) in truecolor and in
the 256 colors Rich falls back to.

A theme is a dictionary, so you can adjust one by copying it:

```python
styles = {**CYBERPUNK, "selection_caret": "→"}
```

## Your own styles

Style values are [Rich style strings](https://rich.readthedocs.io/en/stable/style.html)
such as `"bold white on dark_blue"` or `"#ff8800"`. Some keys are symbols or
layout settings instead:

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

Each control has its own set of keys; the [Styles reference](references/styles.md)
lists them all with their defaults. A few you're likely to want:

| Key | Controls | What it styles |
|---|---|---|
| `body_style` | all | the background and text inside the frame |
| `border_style`, `header_style`, `footer_style` | all | the frame |
| `selection_style` | choosers, `Confirm` | the highlighted item |
| `selection_caret` | choosers | the `▶` pointing at the highlighted item |
| `selected_marker`, `unselected_marker` | choosers | the `● ○` or `☒ ☐` markers |
| `input_style`, `caret_style`, `mask_char` | `Input`, `TextArea` | the typed text, the caret and the password mask |
| `prompt_style` | `Input`, `Confirm` | the prompt |
| `prompt_char` | `Input` | the `>` after the prompt |
| `error_style` | all | error messages |

### Active and inactive

A control is *active* while the user is answering it. It's *inactive* when
another control in a dialog has focus, and when it prints its answer after
closing (with `transient=False`). An inactive control shows an answer, not a
place to type, and each symbol means one thing:

- **The caret `▶` and the arrows `► ◄` mark the cursor**, so they appear only
  while a control is active.
- **Markers show the answer**: `● ○` on a `Chooser`, `☒ ☐` on a
  `MultiChooser`, and `( Yes )` on an inactive `Confirm`.

`inactive_selection_style` (choosers and `Confirm`, default `bold`) and
`inactive_input_style` (`Input` and `TextArea`) style the inactive state.
Every other style is the same in both.

## Frames

Every control has a frame with an optional title, header and footer:

```python
Chooser(
    choices=["Red", "Green", "Blue"],
    title_text="Colors",
    header_text="Pick [bold]one[/bold]",
    footer_text="Press ? for help",
).run()
```

Titles, headers and choices can contain Rich markup. These style keys change
the frame:

| Style key | Values | Default |
|---|---|---|
| `show_border` | `True`, `False` | `True` (`False` for `Input`, `Confirm` and `Note`) |
| `header_location` | `inside_top`, `outside_top`, `inside_left`, `outside_left`, `inside_right`, `outside_right` | `inside_top` |
| `error_mode` | `below` (under the control), `overlay` (a box over it) | `overlay` for choosers and `TextArea`, `below` otherwise |

## Sizes

Width and height work the same way:

| | `None` (default) | `0` | a number |
|---|---|---|---|
| `width` | as wide as the content | the full terminal width | that many columns |
| `height` | as tall as the content | the full terminal height | that many rows |

`min_width` and `max_width` keep a content-sized control within limits:
`min_width` stops it changing width as its content changes, and `max_width`
stops it growing across the screen. `max_height` caps a content-sized
height.

Nothing is ever taller than the terminal: long lists and long text scroll
instead. Heights count the whole control, frame included.

## Messages

Every word a control shows is in its `messages`, so you can reword or
translate them:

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

Set a footer message to `""` to leave it out. The
[Messages reference](references/messages.md) lists every key.

## Notes

Notes have their own presets, `NOTE_DANGER`, `NOTE_WARNING`, `NOTE_SUCCESS`
and `NOTE_INFO` (see [Controls](controls.md#note)). They're style
dictionaries too, so the same rules apply:

```python
from get_rich import NOTE_WARNING, Note

Note("Disk is 91% full.", title_text="Warning", styles={**NOTE_WARNING, "show_border": True}).run()
```

A note's own keys are `glyph`, `glyph_style`, `glyph_position` (`auto`,
`title` or `text`), `text_style` and `padding`.
