# Controls

Every control takes keyword arguments and is shown with `run()`. The options
they share (frame text, sizes, styles, messages, keys and hooks) are covered in
[Styling](styling.md), [Keys](keys.md) and
[Validation and Hooks](validation.md). The
[API reference](references/controls.md) lists every argument.

## Input

A line of text.

```python
from get_rich import Input

name = Input(prompt="Name", default_value="Ada").run()
password = Input(prompt="Password", mask_text=True).run()
code = Input(prompt="Code", max_length=6).run()
```

```
Name> Ada
```

With `multiline=True`, Ctrl+J adds a line and the input grows to fit. For more
than a few lines, use a `TextArea`.

## TextArea

Longer text in a box that wraps and scrolls.

![A TextArea holding a commit message, with a scroll bar](_images/text-area.png)

```python
from get_rich import TextArea

message = TextArea(title_text="Commit message", height=9, width=56).run()
```

Enter confirms and Ctrl+J adds a line; [key bindings](keys.md#changing-keys)
can swap them. Without a `height`, the box grows with its text up to
`max_height` or the terminal's height, then scrolls. `wrap=False` scrolls long
lines sideways instead. `max_lines` and `max_length` limit the text. Tabs are
expanded to `tab_size` spaces (default 4); `tab_size=None` keeps them as tabs.

## Confirm

One of a row of answers.

```python
from get_rich import Confirm

answer, index = Confirm(prompt="Delete 3 files?", choices=["Yes", "No"], default_index=1).run()
```

```
Delete 3 files?   Yes  ► No ◄
```

## Chooser

One item from a list. `enable_filtering=True` narrows the list as the user
types.

![A Chooser of countries, filtered to those containing "land"](_images/chooser.png)

```python
from get_rich import Chooser

country, index = Chooser(
    title_text="Country",
    choices=COUNTRIES,
    enable_filtering=True,
    max_height=12,
).run()
```

`selected_value` or `selected_index` sets the starting item. Choices can
contain Rich markup, such as `"[green]Running[/green]"`; the returned value is
the plain text.

## MultiChooser

Several items from a list. Space toggles an item.

```python
from get_rich import MultiChooser

extras, indices = MultiChooser(
    title_text="Include",
    choices=["Tests", "Docs", "CI", "Docker"],
    selected_values=["Tests"],
    min_selected=1,
    max_selected=3,
).run()
```

```
╭──────────────────────── Include ────────────────────────╮
│ ▶ ☒ Tests                                               │
│   ☐ Docs                                                │
│   ☐ CI                                                  │
│   ☐ Docker                                              │
│ ↑↓ Navigate • Space Toggle • Enter Confirm • Esc Cancel │
╰─────────────────────────────────────────────────────────╯
```

## ShortcutChooser

One item by pressing its key.

```python
from get_rich import ShortcutChooser

action, _ = ShortcutChooser(
    title_text="What next?",
    choices=["New file", "Open file", "Quit"],
    shortcut_keys=["n", "o", "q"],
    no_confirm=True,
).run()
```

```
╭─────── What next? ───────╮
│ ▶ n New file             │
│   o Open file            │
│   q Quit                 │
│ ↑↓ Navigate • Esc Cancel │
╰──────────────────────────╯
```

Without `shortcut_keys`, items are numbered 1 to 9, then 0. A shortcut
highlights its item, and Enter confirms it. With `no_confirm=True`, the
shortcut confirms it.

## FileChooser

A file, or a folder with `choose_dirs=True`.

![A FileChooser in a reports folder, showing PDFs and spreadsheets](_images/file-chooser.png)

```python
from get_rich import FileChooser

report = FileChooser(
    initial_path="reports",
    title_text="Open a report",
    glob=["*.pdf", "*.xlsx"],
    min_width=52,
).run()  # a pathlib.Path
```

`glob` filters the files. `exclude_hidden` hides hidden files and folders, and
`exclude_dunder` hides names like `__pycache__`. On Windows, the top of a drive
also lists the other drives.

## Note

Text the user doesn't answer: a warning, hint or status line. On its own,
`run()` prints it. In a [dialog](dialogs.md#notes), its text can be updated
as the user types.

![Four notes: danger, warning, success and info](_images/notes.png)

```python
from get_rich import NOTE_DANGER, NOTE_INFO, NOTE_SUCCESS, NOTE_WARNING, Note

Note("Deleting a project can't be undone.", styles=NOTE_DANGER).run()
Note("Backups use 2 GB of your 5 GB quota.", styles=NOTE_WARNING).run()
Note("The last backup finished an hour ago.", styles=NOTE_SUCCESS).run()
Note("Changes apply after a restart.", styles=NOTE_INFO).run()
```

With a `title_text`, the glyph goes in the title: `! Warning !`.

## Dialog

See [Dialogs](dialogs.md).
