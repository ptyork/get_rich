# Styles

Pass a dict with only the keys you want to change. Style values are
[Rich style strings](https://rich.readthedocs.io/en/stable/style.html) such as
`"bold white on dark_blue"`.

## Themes

Themes work on every control and on a `Dialog`.

- **Originals:** `OCEAN_BLUE`, `FOREST_GREEN`, `SUNSET_ORANGE`, `PURPLE_HAZE`,
  `CYBERPUNK`, `MATRIX`, `BUBBLEGUM`, `TERMINAL_CLASSIC`, `MIDNIGHT_BLUE`,
  `CREAMSICLE`.
- **Black on white:** `PAPER`.
- **Popular editor and terminal themes:** `DRACULA`, `NORD`, `GRUVBOX_DARK`,
  `GRUVBOX_LIGHT`, `SOLARIZED_DARK`, `SOLARIZED_LIGHT`, `CATPPUCCIN_MOCHA`,
  `CATPPUCCIN_LATTE`, `TOKYO_NIGHT`, `MONOKAI`, `ONE_DARK`.

Each theme is a `ThemeStyles`: chooser styles plus `button_style` and
`focus_bracket_style` for a dialog. Every control uses the keys that apply to it. `THEMES` maps
each name to its theme. To adjust one, copy it:
`styles={**OCEAN_BLUE, "selection_caret": "→"}`.

Themes use fixed hex colors. Text has at least 4.5:1 contrast and borders 3:1
(WCAG AA), in truecolor and in 256 colors. Where a published palette fell
short, the nearest passing color is used.

::: get_rich.ThemeStyles

::: get_rich.ChooserStyles
    options:
      inherited_members: true

::: get_rich.InputStyles
    options:
      inherited_members: true

::: get_rich.TextAreaStyles
    options:
      inherited_members: true

::: get_rich.ConfirmStyles
    options:
      inherited_members: true

::: get_rich.DialogStyles
    options:
      inherited_members: true

## Notes

Presets for `Note`: `NOTE_DANGER` (×, white on red), `NOTE_WARNING` (!, black
on yellow), `NOTE_SUCCESS` (✓, white on green) and `NOTE_INFO` (i, no colors).

::: get_rich.NoteStyles
    options:
      inherited_members: true
