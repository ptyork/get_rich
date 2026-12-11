# Controls

A tour of every control. Each is created with keyword arguments and shown
with `run()`. They all share a frame (`title_text`, `header_text`,
`footer_text`), sizing, styles, messages, key bindings and hooks, covered in
[Styling](styling.md), [Keys](keys.md) and [Validation and Hooks](validation.md).
The [API reference](references/controls.md) lists every argument.

## Input

A line of text after a prompt.

```python
from get_rich import Input

name = Input(prompt="Name", default_value="Ada").run()
password = Input(prompt="Password", mask_text=True).run()
code = Input(prompt="Code", max_length=6).run()
```

```
Name> Ada
```

The usual editing keys work: arrows, Home, End, Backspace and Delete.
`prompt` supports Rich markup. `mask_text=True` shows `•` for each character.
`max_length` stops typing at that many characters.

With `multiline=True`, Ctrl+J starts a new line and the input grows a line at
a time, like a chat box. It suits a few lines; for anything longer, use a
`TextArea`.

## TextArea

Longer text in a box that wraps and scrolls.

![A TextArea holding a commit message, with a scroll bar](_images/text-area.png)

```python
from get_rich import TextArea

message = TextArea(title_text="Commit message", height=9, width=56).run()
```

Enter confirms and Ctrl+J adds a line (swap them with
[key bindings](keys.md#changing-keys) if you prefer). Without a `height`, the
box grows with its text (wrapped lines included) up to `max_height` or the
terminal height, then scrolls. `wrap=False` scrolls long lines sideways instead
of wrapping them, `max_lines` and `max_length` limit how much can be typed, and
`tab_size` sets how many spaces Tab and pasted `\t` expand to (default `4`; set
`None` to keep literal `\t`).

## Confirm

One of a row of answers.

```python
from get_rich import Confirm

answer, index = Confirm(prompt="Delete 3 files?", choices=["Yes", "No"], default_index=1).run()
```

```
Delete 3 files?   Yes  ► No ◄
```

Left and Right (or Tab) move between the answers. Any number of choices
works: `["Yes", "No", "Always", "Never"]`. Starting on the safe answer with
`default_index` is good manners for anything destructive.

## Chooser

One item from a list. Long lists scroll, and `enable_filtering=True` narrows
the list as the user types.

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

`selected_value` (or `selected_index`) starts the highlight on an item.
Choices can contain Rich markup, such as `"[green]Running[/green]"`; the
returned value is the plain text. Up at the top of the list wraps to the
bottom, unless `wrap_navigation=False`.

## MultiChooser

Several items from a list, with checkboxes. Space ticks the highlighted item.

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

`min_selected` and `max_selected` are checked when the user presses Enter,
with a message saying what's wrong.

## ShortcutChooser

One item by pressing its key: a menu you can drive without the arrow keys.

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

Without `shortcut_keys` the items are numbered 1 to 9, then 0. A shortcut
moves the highlight, and Enter confirms it; with `no_confirm=True` the
shortcut picks the item at once.

## FileChooser

A file, or with `choose_dirs=True` a folder. Enter opens a folder; `../`
goes up.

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

`glob` limits the files shown (folders always show). `exclude_hidden` hides
dotfiles, Windows hidden files and macOS `UF_HIDDEN` items (such as
`~/Library`), and `exclude_dunder` hides `__pycache__`-style names. When a
folder has more entries than fit, typing filters them. On Windows, the top of a
drive also lists the other drives, so the user can switch between them.
`min_width` stops the box changing width from one folder to the next.

## Note

Not a question: a warning, a hint or a status line. On its own,
`Note(...).run()` prints it. In a [dialog](dialogs.md#notes), the user tabs
past it, and its text can change as they type.

![Four notes: danger, warning, success and info](_images/notes.png)

```python
from get_rich import NOTE_DANGER, NOTE_INFO, NOTE_SUCCESS, NOTE_WARNING, Note

Note("Deleting a project can't be undone.", styles=NOTE_DANGER).run()
Note("Backups use 2 GB of your 5 GB quota.", styles=NOTE_WARNING).run()
Note("The last backup finished an hour ago.", styles=NOTE_SUCCESS).run()
Note("Changes apply after a restart.", styles=NOTE_INFO).run()
```

Each preset has its own glyph (`×` `!` `✓` `i`), so the kind of note is clear
even without color. With a `title_text`, the glyph goes on both sides of the
title instead: `! Warning !`. Long text wraps, with the lines indented past
the glyph.

## Dialog

Several controls in one form. It has a page of its own:
[Dialogs](dialogs.md).
