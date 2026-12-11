# Styles

Pass styles as a dictionary with only the keys you want to change. Every value
not named keeps its default. Style values are
[Rich style strings](https://rich.readthedocs.io/en/stable/style.html) such as
`"bold white on dark_blue"`.

## Themes

Ready-made styles that work on every control and on a `Dialog`:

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

Every theme uses fixed (hex) colors, so it looks the same whatever color
scheme your terminal uses. All text has at least 4.5:1 contrast with its
background and every border at least 3:1 (WCAG AA), and a dialog's buttons
stand out from the dialog's background, both in truecolor and in
the 256-color fallback Rich uses on terminals without truecolor. Where a
theme's published palette fell short, the nearest color that passes is used
instead, so a few colors differ slightly from the originals.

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

Four presets for `Note`, each with its own glyph so it's recognizable without
color: `NOTE_DANGER` (×, white on red), `NOTE_WARNING` (!, black on yellow),
`NOTE_SUCCESS` (✓, white on green) and `NOTE_INFO` (i, in the surrounding
colors). The colored ones use fixed colors that pass WCAG AA, and keep them
inside any theme or dialog.

::: get_rich.NoteStyles
    options:
      inherited_members: true
