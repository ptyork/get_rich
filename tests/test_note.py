"""Note: plain text that a Dialog skips, with presets for danger, warning, success and info."""

from io import StringIO

import pytest
from rich.color import ColorSystem
from rich.console import Console
from rich.style import Style

from get_rich import (
    NOTE_DANGER,
    NOTE_INFO,
    NOTE_SUCCESS,
    NOTE_WARNING,
    OCEAN_BLUE,
    Dialog,
    Input,
    Note,
)
from test_themes import BORDER_MINIMUM, TEXT_MINIMUM, contrast


class FakeReader:
    def __init__(self, keys: list[str]) -> None:
        self._keys = list(keys)

    def __enter__(self) -> "FakeReader":
        return self

    def __exit__(self, *_: object) -> bool:
        return False

    def read_key(self) -> str:
        if not self._keys:
            raise AssertionError("Reader exhausted before the dialog closed")
        return self._keys.pop(0)


def console(width: int = 60, color: bool = False) -> Console:
    return Console(
        file=StringIO(),
        width=width,
        height=40,
        force_terminal=color,
        color_system="truecolor" if color else None,
    )


def lines(renderable_owner) -> list[str]:
    out = renderable_owner.console
    out.print(renderable_owner._render())
    return out.file.getvalue().splitlines()


def test_run_prints_the_note_and_returns_none():
    out = console()
    assert Note("Hello", console=out).run() is None
    assert out.file.getvalue() == "Hello\n"


def test_text_wraps_with_the_glyph_hanging_beside_it():
    note = Note(
        "one two three four five six",
        styles={"glyph": "!"},
        width=14,
        console=console(),
    )
    assert [line.rstrip() for line in lines(note)] == [
        "! one two",
        "  three four",
        "  five six",
    ]


def test_glyph_goes_around_the_title_when_there_is_one():
    note = Note("Text", title_text="Warning", styles=NOTE_WARNING, console=console())
    rendered = lines(note)
    assert "! Warning !" in rendered[0]
    assert "!" not in rendered[1]


def test_glyph_position_can_be_forced():
    in_text = Note(
        "Text",
        title_text="Warning",
        styles={**NOTE_WARNING, "glyph_position": "text"},
        console=console(),
    )
    assert "!" not in lines(in_text)[0]
    assert "! Text" in lines(in_text)[1]


def test_text_can_change_after_creation():
    note = Note("Before", console=console())
    note.text = "[bold]After[/bold]"
    assert note.text.plain == "After"
    assert "After" in lines(note)[0]


def test_each_preset_has_its_own_glyph():
    glyphs = [
        preset["glyph"]
        for preset in (NOTE_DANGER, NOTE_WARNING, NOTE_SUCCESS, NOTE_INFO)
    ]
    assert len(set(glyphs)) == 4
    assert "body_style" not in NOTE_INFO  # info takes the surrounding colors


@pytest.mark.parametrize("color_system", [ColorSystem.TRUECOLOR, ColorSystem.EIGHT_BIT])
@pytest.mark.parametrize("name", ["NOTE_DANGER", "NOTE_WARNING", "NOTE_SUCCESS"])
def test_colored_presets_are_readable(name: str, color_system: ColorSystem):
    preset = {
        "NOTE_DANGER": NOTE_DANGER,
        "NOTE_WARNING": NOTE_WARNING,
        "NOTE_SUCCESS": NOTE_SUCCESS,
    }[name]
    body = Style.parse(preset["body_style"])
    assert body.color is not None and body.bgcolor is not None
    assert contrast(body.color, body.bgcolor, color_system) >= TEXT_MINIMUM
    header = Style.parse(preset["header_style"])
    assert header.color is not None
    assert contrast(header.color, body.bgcolor, color_system) >= TEXT_MINIMUM
    # The border and title sit on the note's own background when it has one.
    border = Style.parse(preset["border_style"]).color
    assert border is not None
    assert contrast(border, body.bgcolor, color_system) >= BORDER_MINIMUM


@pytest.mark.parametrize("name", ["NOTE_DANGER", "NOTE_WARNING", "NOTE_SUCCESS"])
def test_colored_presets_look_the_same_in_256_colors(name: str):
    preset = {
        "NOTE_DANGER": NOTE_DANGER,
        "NOTE_WARNING": NOTE_WARNING,
        "NOTE_SUCCESS": NOTE_SUCCESS,
    }[name]
    for key in ("body_style", "border_style", "header_style"):
        style = Style.parse(preset[key])
        for color in (style.color, style.bgcolor):
            if color is not None:
                downgraded = color.downgrade(ColorSystem.EIGHT_BIT).get_truecolor()
                assert downgraded == color.get_truecolor(), (key, color.name)


def test_preset_glyphs_are_plain_text_not_emoji():
    # Emoji-capable symbols (✖ ⚠ ✔ ℹ) get drawn as color pictures by some
    # terminals. These are all outside Unicode's emoji set.
    for preset in (NOTE_DANGER, NOTE_WARNING, NOTE_SUCCESS, NOTE_INFO):
        assert preset["glyph"] in "×!✓i"


def test_dialog_skips_notes_for_focus_and_values():
    out = console()
    dialog = Dialog(console=out)
    dialog.add_control("intro", None, Note("Read this first.", console=out))
    dialog.add_control("name", "Name", Input(console=out))
    dialog.add_control("hint", "", Note("Shown on your profile.", console=out))
    dialog.add_control("city", "City", Input(console=out))

    assert dialog._focused_index == 1  # starts on Name, not the note
    dialog._move_focus(1)
    assert dialog._focused_index == 3  # skips the hint
    dialog._move_focus(-1)
    assert dialog._focused_index == 1
    assert dialog.value == {"name": "", "city": ""}

    result = dialog.run(
        reader=FakeReader(["A", "d", "a", "TAB", "R", "o", "m", "e", "TAB", "ENTER"])
    )
    assert result == {"name": "Ada", "city": "Rome"}


def test_dialog_of_only_notes_focuses_the_buttons():
    out = console()
    dialog = Dialog(console=out)
    dialog.add_control("a", None, Note("One", console=out))
    dialog.add_control("b", None, Note("Two", console=out))
    assert dialog._is_action_focus()
    assert dialog.run(reader=FakeReader(["ENTER"])) == {}


def test_a_colored_note_keeps_its_colors_in_a_themed_dialog():
    out = console(color=True)
    dialog = Dialog(console=out, styles=OCEAN_BLUE)
    note = Note("Careful", styles=NOTE_DANGER, console=out)
    dialog.add_control("warning", None, note)
    dialog.add_control("name", "Name", Input(console=out))
    assert note.frame_styles.body_style == NOTE_DANGER["body_style"]

    rendered = out.render_lines(dialog._render())
    row = next(line for line in rendered if any("Careful" in seg.text for seg in line))
    danger = Style.parse(NOTE_DANGER["body_style"]).bgcolor
    assert any(
        seg.style is not None and seg.style.bgcolor == danger
        for seg in row
        if "Careful" in seg.text
    )


def test_a_note_wraps_to_the_dialog_instead_of_widening_it():
    out = console(width=80)
    dialog = Dialog(console=out)
    dialog.add_control("name", "Name", Input(console=out, max_width=20))
    without = len(lines(dialog)[0])

    out = console(width=80)
    dialog = Dialog(console=out)
    dialog.add_control("name", "Name", Input(console=out, max_width=20))
    dialog.add_control(
        "note",
        None,
        Note("A fairly long note that would otherwise widen the dialog.", console=out),
    )
    assert len(lines(dialog)[0]) == without


def test_a_bordered_title_takes_the_header_style_not_the_border_color():
    out = console(color=True)
    note = Note(
        "Text",
        title_text="Danger",
        styles={**NOTE_DANGER, "show_border": True},
        console=out,
    )
    first = out.render_lines(note._render())[0]
    title = [seg for seg in first if "Danger" in seg.text]
    assert title and all(seg.style.bold for seg in title)
    assert all(seg.style.color == Style.parse("#ffffff").color for seg in title)
