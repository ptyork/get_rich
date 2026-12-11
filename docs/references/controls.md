# Controls

Every control takes the shared arguments documented under
[BaseControl](#get_rich.BaseControl) (frame text, size, styles, messages, key
bindings and hooks) as well as its own arguments listed here.

Hook arguments are typed to the control they belong to. Where a signature says
`Self`, it means the control's own class: a `before_run` passed to a `Chooser`
receives that `Chooser`, and one passed to a `MultiChooser` receives the
`MultiChooser`.

::: get_rich.Input

::: get_rich.TextArea

::: get_rich.Confirm

::: get_rich.Chooser

::: get_rich.MultiChooser

::: get_rich.ShortcutChooser

::: get_rich.FileChooser

::: get_rich.Note

::: get_rich.BaseControl
