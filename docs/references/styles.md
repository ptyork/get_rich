# Styles

Pass styles as a dictionary with only the keys you want to change. Every value
not named keeps its default. Style values are
[Rich style strings](https://rich.readthedocs.io/en/stable/style.html) such as
`"bold white on dark_blue"`.

## Chooser themes

`OCEAN_BLUE`, `FOREST_GREEN`, `SUNSET_ORANGE`, `PURPLE_HAZE`, `CYBERPUNK`,
`MATRIX`, `BUBBLEGUM`, `TERMINAL_CLASSIC`, `MIDNIGHT_BLUE` and `CREAMSICLE` are
ready-made `ChooserStyles` for any chooser. To adjust one, copy it:
`styles={**OCEAN_BLUE, "selection_caret": "→"}`.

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
