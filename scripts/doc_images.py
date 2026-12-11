"""Render the screenshots and animated GIFs in docs/_images.

    uv run --with pillow --with fonttools python scripts/doc_images.py [name ...]

Each image runs real controls with scripted keys and draws every frame on a
character grid, the way a terminal would, so the images always match the
current code. Fonts: Fira Code if it's installed (set DOC_IMAGES_FONT to a
.ttf to use another), with DejaVu Sans Mono for any character it lacks.
"""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Callable, Iterable
from io import StringIO
from pathlib import Path
from typing import Any

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from rich.cells import cell_len
from rich.color import Color
from rich.console import Console, Group, RenderableType
from rich.pretty import Pretty
from rich.segment import Segment
from rich.style import Style
from rich.terminal_theme import TerminalTheme
from rich.text import Text

import get_rich.base_control
import get_rich.dialog.dialog_control
from get_rich import (
    CATPPUCCIN_LATTE,
    CYBERPUNK,
    NOTE_DANGER,
    NOTE_INFO,
    NOTE_SUCCESS,
    NOTE_WARNING,
    OCEAN_BLUE,
    Chooser,
    Confirm,
    Dialog,
    Email,
    FileChooser,
    Input,
    MultiChooser,
    Note,
    Required,
    TextArea,
)

OUT = Path(__file__).resolve().parent.parent / "docs" / "_images"

THEME = TerminalTheme(
    (24, 24, 30),
    (214, 216, 222),
    [
        (40, 42, 54),
        (231, 72, 86),
        (22, 198, 12),
        (249, 241, 165),
        (59, 120, 255),
        (180, 0, 158),
        (97, 214, 214),
        (204, 204, 204),
    ],
    [
        (118, 118, 118),
        (255, 110, 110),
        (110, 230, 110),
        (255, 240, 120),
        (120, 160, 255),
        (230, 110, 230),
        (120, 230, 230),
        (242, 242, 242),
    ],
)
FONT_SIZE = 17
PADDING = 18
TITLE_BAR = 34


# ── Fonts ────────────────────────────────────────────────────────────────────


def find_font(names: Iterable[str]) -> str | None:
    folders = [
        Path("/mnt/c/Windows/Fonts"),
        Path.home() / ".local/share/fonts",
        Path("/usr/share/fonts"),
        Path("/Library/Fonts"),
        Path.home() / "Library/Fonts",
        Path("C:/Windows/Fonts"),
    ]
    for name in names:
        for folder in folders:
            if folder.is_dir():
                match = next(folder.rglob(name), None)
                if match:
                    return str(match)
    return None


class Fonts:
    def __init__(self) -> None:
        main = os.environ.get("DOC_IMAGES_FONT") or find_font(["FiraCode-Regular.ttf"])
        bold = find_font(["FiraCode-Bold.ttf"]) if main and "FiraCode" in main else None
        fallback = find_font(["DejaVuSansMono.ttf"])
        fallback_bold = find_font(["DejaVuSansMono-Bold.ttf"]) or fallback
        if not (main or fallback):
            raise SystemExit("No monospace font found: set DOC_IMAGES_FONT")
        self.regular = ImageFont.truetype(main or fallback, FONT_SIZE)
        self.bold = ImageFont.truetype(
            bold or main or fallback_bold or fallback, FONT_SIZE
        )
        self.fallback = ImageFont.truetype(fallback or main, FONT_SIZE)
        self.fallback_bold = ImageFont.truetype(
            fallback_bold or fallback or main, FONT_SIZE
        )
        self._cmap = TTFont(main or fallback, fontNumber=0).getBestCmap()
        self.cell_width = round(self.regular.getlength("M"))
        ascent, descent = self.regular.getmetrics()
        self.line_height = ascent + descent

    def for_char(self, char: str, bold: bool) -> ImageFont.FreeTypeFont:
        if ord(char) in self._cmap:
            return self.bold if bold else self.regular
        return self.fallback_bold if bold else self.fallback


# ── A fake terminal ──────────────────────────────────────────────────────────


class Terminal:
    """Scrollback plus the control currently drawn live below it."""

    def __init__(self, columns: int = 80, rows: int = 24) -> None:
        self.columns = columns
        self.rows = rows
        terminal = self

        class RecordingConsole(Console):
            def print(self, *objects: Any, **_: Any) -> None:  # type: ignore[override]
                terminal.print(*objects)

        self.console = RecordingConsole(
            file=StringIO(),
            width=columns,
            height=rows,
            force_terminal=True,
            color_system="truecolor",
            legacy_windows=False,
        )
        self.history: list[list[Segment]] = []
        self.live: RenderableType | None = None
        self.frames: list[tuple[list[list[Segment]], int]] = []
        self.final: list[list[Segment]] | None = None

    def print(self, *objects: Any) -> None:
        renderables = [
            Text.from_markup(o) if isinstance(o, str) else o for o in objects
        ]
        self.history.extend(self.console.render_lines(Group(*renderables), pad=False))

    def screen(self, *, crop: bool = False) -> list[list[Segment]]:
        lines = list(self.history)
        if self.live is not None:
            lines.extend(self.console.render_lines(self.live, pad=False))
        if crop:
            return lines
        lines = lines[-self.rows :]
        return lines + [[] for _ in range(self.rows - len(lines))]

    def snap(self, milliseconds: int) -> None:
        self.frames.append((self.screen(), milliseconds))


class FakeLive:
    """Stands in for rich.live.Live: the terminal shows its renderable."""

    terminal: Terminal

    def __init__(
        self, renderable: RenderableType, *, transient: bool = True, **_: Any
    ) -> None:
        self.renderable = renderable
        self.transient = transient

    def __enter__(self) -> FakeLive:
        self.terminal.live = self.renderable
        return self

    def update(self, renderable: RenderableType) -> None:
        self.renderable = renderable
        self.terminal.live = renderable

    def refresh(self) -> None:
        pass

    def __exit__(self, *_: object) -> None:
        self.terminal.live = None
        if not self.transient:
            self.terminal.print(self.renderable)


get_rich.base_control.Live = FakeLive  # type: ignore[misc,assignment]
get_rich.dialog.dialog_control.Live = FakeLive  # type: ignore[misc,assignment]


class Keys:
    """Feeds keys to a control, recording a frame before each one."""

    def __init__(self, terminal: Terminal, keys: list[tuple[str, int]]) -> None:
        self.terminal = terminal
        self.keys = list(keys)

    def __enter__(self) -> Keys:
        return self

    def __exit__(self, *_: object) -> bool:
        return False

    def read_key(self) -> str:
        if not self.keys:
            # Stop here: snapshot() keeps the screen as it is now.
            self.terminal.final = self.terminal.screen(crop=True)
            raise RuntimeError("Script ran out of keys before the control closed")
        key, wait = self.keys.pop(0)
        self.terminal.snap(wait)
        return key


def typed(
    text: str, wait: int = 110, first: int | None = None
) -> list[tuple[str, int]]:
    keys = [("SPACE" if c == " " else c, wait) for c in text]
    if first is not None:
        keys[0] = (keys[0][0], first)
    return keys


def press(*keys: str, wait: int = 450) -> list[tuple[str, int]]:
    return [(key if key != " " else "SPACE", wait) for key in keys]


# ── Drawing ──────────────────────────────────────────────────────────────────


def rgb(color: Color | None, *, foreground: bool) -> tuple[int, int, int]:
    if color is None or color.is_default:
        triplet = THEME.foreground_color if foreground else THEME.background_color
        return (triplet.red, triplet.green, triplet.blue)
    triplet = color.get_truecolor(THEME, foreground=foreground)
    return (triplet.red, triplet.green, triplet.blue)


def draw(
    screen: list[list[Segment]],
    fonts: Fonts,
    columns: int,
    *,
    title: str = "",
    radius: int = 10,
) -> Image.Image:
    width = columns * fonts.cell_width + 2 * PADDING
    height = len(screen) * fonts.line_height + 2 * PADDING + TITLE_BAR
    background = rgb(None, foreground=False)
    image = Image.new("RGBA", (width + 2, height + 2), (0, 0, 0, 0))
    canvas = ImageDraw.Draw(image)
    canvas.rounded_rectangle(
        (1, 1, width, height), radius=radius, fill=background, outline=(60, 60, 70)
    )
    for index, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        x = 20 + index * 22
        canvas.ellipse((x, 12, x + 12, 24), fill=color)
    if title:
        canvas.text(
            (width / 2, 18), title, font=fonts.bold, fill=(150, 150, 160), anchor="mm"
        )

    for row, line in enumerate(screen):
        y = TITLE_BAR + PADDING + row * fonts.line_height
        column = 0
        for segment in line:
            if segment.control:
                continue
            style = segment.style or Style()
            foreground = rgb(style.color, foreground=True)
            back = rgb(style.bgcolor, foreground=False)
            if style.reverse:
                foreground, back = back, foreground
            if style.dim:
                foreground = tuple((f + b) // 2 for f, b in zip(foreground, back))  # type: ignore[assignment]
            for char in segment.text:
                cells = cell_len(char)
                x = PADDING + column * fonts.cell_width
                if back != background:
                    canvas.rectangle(
                        (
                            x,
                            y,
                            x + cells * fonts.cell_width - 1,
                            y + fonts.line_height - 1,
                        ),
                        fill=back,
                    )
                if char.strip():
                    canvas.text(
                        (x, y),
                        char,
                        font=fonts.for_char(char, bool(style.bold)),
                        fill=foreground,
                    )
                if style.underline:
                    canvas.line(
                        (
                            x,
                            y + fonts.line_height - 3,
                            x + cells * fonts.cell_width,
                            y + fonts.line_height - 3,
                        ),
                        fill=foreground,
                    )
                column += cells
    return image


def save_gif(terminal: Terminal, fonts: Fonts, name: str, title: str) -> None:
    merged: list[tuple[list[list[Segment]], int]] = []
    for screen, wait in terminal.frames:
        if merged and merged[-1][0] == screen:
            merged[-1] = (screen, merged[-1][1] + wait)
        else:
            merged.append((screen, wait))
    images = [
        draw(screen, fonts, terminal.columns, title=title, radius=0)
        for screen, _ in merged
    ]
    palette = [
        image.convert("RGB").convert("P", palette=Image.Palette.ADAPTIVE, colors=128)
        for image in images
    ]
    palette[0].save(
        OUT / name,
        save_all=True,
        append_images=palette[1:],
        duration=[wait for _, wait in merged],
        loop=0,
        optimize=True,
        disposal=1,
    )
    print(f"{name}: {len(merged)} frames, {(OUT / name).stat().st_size // 1024} KB")


def save_png(
    screen: list[list[Segment]], fonts: Fonts, columns: int, name: str, title: str = ""
) -> None:
    draw(screen, fonts, columns, title=title).save(OUT / name, optimize=True)
    print(f"{name}: {(OUT / name).stat().st_size // 1024} KB")


def start(columns: int = 80, rows: int = 24) -> Terminal:
    terminal = Terminal(columns, rows)
    FakeLive.terminal = terminal
    return terminal


def snapshot(
    columns: int, build: Callable[[Terminal], list[tuple[str, int]] | None]
) -> list[list[Segment]]:
    """Run build() and return the screen at the moment its keys run out."""
    terminal = start(columns, 200)
    try:
        build(terminal)
    except RuntimeError:
        pass  # the script stopped on purpose, mid-control
    lines = terminal.final if terminal.final is not None else terminal.screen(crop=True)
    while lines and not lines[-1]:
        lines.pop()
    while lines and not "".join(segment.text for segment in lines[0]).strip():
        lines.pop(0)
    return lines


# ── The images ───────────────────────────────────────────────────────────────


def new_project_gif(fonts: Fonts) -> None:
    """A script asking four questions, its answers left in the scrollback."""
    terminal = start(72, 15)
    console = terminal.console
    terminal.print("[bold]$[/bold] python new_project.py", "")
    terminal.snap(700)

    name = Input(prompt="Project name", console=console, transient=False).run(
        reader=Keys(terminal, [*typed("rocket"), ("ENTER", 500)])
    )
    license, _ = Chooser(
        title_text="License",
        choices=[
            "MIT",
            "Apache-2.0",
            "BSD-3-Clause",
            "GPL-3.0",
            "MPL-2.0",
            "Unlicense",
        ],
        enable_filtering=True,
        console=console,
    ).run(
        reader=Keys(
            terminal,
            [
                ("DOWN_ARROW", 700),
                ("DOWN_ARROW", 350),
                *typed("ap", 250),
                ("ENTER", 700),
            ],
        )
    )
    terminal.print(f"[green]✓[/] License: {license}")
    extras, _ = MultiChooser(
        title_text="Include",
        choices=["Tests", "Docs", "CI", "Docker"],
        selected_values=["Tests"],
        console=console,
    ).run(
        reader=Keys(
            terminal,
            [
                *press("DOWN_ARROW", " ", "DOWN_ARROW", "DOWN_ARROW", " "),
                ("ENTER", 700),
            ],
        )
    )
    terminal.print(f"[green]✓[/] Include: {', '.join(extras)}")
    answer, _ = Confirm(
        prompt=f"Create {name}?", choices=["Yes", "No"], console=console
    ).run(reader=Keys(terminal, [*press("RIGHT_ARROW", "LEFT_ARROW"), ("ENTER", 600)]))
    if answer == "Yes":
        terminal.print("", f"[bold green]Created {name}/[/]")
    terminal.snap(2500)
    save_gif(terminal, fonts, "walkthrough-prompts.gif", "new_project.py")


def dialog_gif(fonts: Fonts) -> None:
    """A form: fill it in, fail validation, fix it, save."""
    terminal = start(72, 21)
    console = terminal.console
    terminal.print("[bold]$[/bold] python add_user.py", "")

    dialog = Dialog(title_text="New user", console=console)
    dialog.add_control("name", "Name", Input(validators=Required()))
    dialog.add_control("email", "Email", Input(validators=[Required(), Email()]))
    dialog.add_control(
        "role", "Role", Chooser(choices=["Engineer", "Designer", "Product"])
    )
    dialog.add_control(
        "topics",
        "Newsletters",
        MultiChooser(choices=["Releases", "Security", "Events"]),
    )
    dialog.add_control(
        "admin", "Admin", Confirm(choices=["Yes", "No"], default_index=1)
    )
    dialog.add_control(
        "note", "", Note("Admins can delete projects.", styles=NOTE_INFO)
    )
    keys = [
        *typed("Ada Lovelace", first=1200),
        ("TAB", 400),
        *typed("ada@"),
        ("TAB", 500),
        ("DOWN_ARROW", 600),
        ("TAB", 500),
        *press("SPACE", "DOWN_ARROW", "SPACE", wait=450),
        ("TAB", 500),
        ("TAB", 600),  # past the note, which Tab skips, to Save
        ("ENTER", 900),  # Save checks every field: the email fails
        *typed("example.com", first=1800),  # the error clears once it's valid
        *press("TAB", "TAB", "TAB", "TAB", wait=350),
        ("ENTER", 900),
    ]
    values = dialog.run(reader=Keys(terminal, keys))
    terminal.print(Pretty(values))
    terminal.snap(3500)
    save_gif(terminal, fonts, "walkthrough-dialog.gif", "add_user.py")


def chooser_png(fonts: Fonts) -> None:
    def build(terminal: Terminal) -> None:
        Chooser(
            title_text="Country",
            choices=[
                "Argentina",
                "Australia",
                "Austria",
                "Belgium",
                "Brazil",
                "Canada",
                "Chile",
                "Denmark",
                "Finland",
                "France",
                "Germany",
                "Iceland",
                "Ireland",
                "Italy",
                "Japan",
                "Netherlands",
                "New Zealand",
                "Norway",
                "Portugal",
                "Spain",
                "Sweden",
                "Switzerland",
                "United Kingdom",
            ],
            enable_filtering=True,
            max_height=12,
            console=terminal.console,
        ).run(
            reader=Keys(
                terminal, [*typed("land"), ("DOWN_ARROW", 0), ("DOWN_ARROW", 0)]
            )
        )

    save_png(snapshot(46, build), fonts, 46, "chooser.png")


def text_area_png(fonts: Fonts) -> None:
    def build(terminal: Terminal) -> None:
        TextArea(
            title_text="Commit message",
            default_value=(
                "Add dialogs that check every field at once\n\n"
                "Save now shows each field's error under it and moves focus to the "
                "first one, so people fix everything in one pass instead of one "
                "error at a time.\n\nErrors update as you type and clear when the "
                "value is valid."
            ),
            width=56,
            height=9,
            console=terminal.console,
        ).run(reader=Keys(terminal, [("PAGE_UP", 0)]))

    save_png(snapshot(56, build), fonts, 56, "text-area.png")


def file_chooser_png(fonts: Fonts) -> None:
    # A short, neutral path, since the chooser shows it.
    folder = Path(tempfile.gettempdir()) / "projects" / "reports"
    (folder / "2026").mkdir(parents=True, exist_ok=True)
    (folder / "archive").mkdir(exist_ok=True)
    for name in [
        "budget.xlsx",
        "q1-summary.pdf",
        "q2-summary.pdf",
        "q3-summary.pdf",
        "notes.md",
    ]:
        (folder / name).write_text("")

    def build(terminal: Terminal) -> None:
        FileChooser(
            initial_path=folder,
            title_text="Open a report",
            glob=["*.pdf", "*.xlsx"],
            min_width=52,
            console=terminal.console,
        ).run(
            reader=Keys(
                terminal, [("DOWN_ARROW", 0), ("DOWN_ARROW", 0), ("DOWN_ARROW", 0)]
            )
        )

    save_png(snapshot(52, build), fonts, 52, "file-chooser.png")


def notes_png(fonts: Fonts) -> None:
    def build(terminal: Terminal) -> None:
        for preset, text in [
            (NOTE_DANGER, "Deleting a project can't be undone."),
            (NOTE_WARNING, "Backups use 2 GB of your 5 GB quota."),
            (NOTE_SUCCESS, "The last backup finished an hour ago."),
            (NOTE_INFO, "Changes apply after a restart."),
        ]:
            Note(text, styles=preset, width=46, console=terminal.console).run()

    save_png(snapshot(46, build), fonts, 46, "notes.png")


def themes_png(fonts: Fonts) -> None:
    columns = 42
    tiles = []
    for name, theme in [
        ("OCEAN_BLUE", OCEAN_BLUE),
        ("CYBERPUNK", CYBERPUNK),
        ("CATPPUCCIN_LATTE", CATPPUCCIN_LATTE),
    ]:

        def build(terminal: Terminal, theme: Any = theme, name: str = name) -> None:
            Chooser(
                title_text=name,
                choices=["Small", "Medium", "Large", "Extra large"],
                enable_filtering=True,
                width=columns,
                styles=theme,
                console=terminal.console,
            ).run(reader=Keys(terminal, [("DOWN_ARROW", 0)]))

        tiles.append(draw(snapshot(columns, build), fonts, columns))
    gap = 16
    sheet = Image.new(
        "RGBA",
        (sum(t.width for t in tiles) + gap * (len(tiles) - 1), tiles[0].height),
        (0, 0, 0, 0),
    )
    x = 0
    for tile in tiles:
        sheet.paste(tile, (x, 0))
        x += tile.width + gap
    sheet.save(OUT / "themes.png", optimize=True)
    print(f"themes.png: {(OUT / 'themes.png').stat().st_size // 1024} KB")


def main() -> None:
    fonts = Fonts()
    jobs = {
        "prompts": new_project_gif,
        "dialog": dialog_gif,
        "chooser": chooser_png,
        "text-area": text_area_png,
        "file-chooser": file_chooser_png,
        "notes": notes_png,
        "themes": themes_png,
    }
    for name in sys.argv[1:] or jobs:
        jobs[name](fonts)


if __name__ == "__main__":
    main()
