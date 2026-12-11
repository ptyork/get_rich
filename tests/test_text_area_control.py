from io import StringIO
import re

from rich.console import Console

from get_rich import TextArea


class FakeReader:
    """Deterministic key reader for tests."""

    def __init__(self, keys):
        self._keys = list(keys)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read_key(self):
        if not self._keys:
            raise AssertionError("Reader exhausted before text area exited")
        return self._keys.pop(0)


def fake_console(width=80, height=24) -> Console:
    return Console(
        file=StringIO(),
        force_terminal=True,
        color_system=None,
        width=width,
        height=height,
    )


def strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", text)


def test_default_enter_confirms():
    reader = FakeReader(["h", "i", "ENTER"])
    control = TextArea(console=fake_console())

    result = control.run(reader=reader)

    assert result == "hi"


def test_custom_free_form_enter_newline_and_ctrl_d_confirm():
    reader = FakeReader(["h", "i", "ENTER", "t", "h", "e", "r", "e", "CTRL_D"])
    control = TextArea(
        keybindings={
            "newline": ["ENTER"],
            "confirm": ["CTRL_D"],
        },
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == "hi\nthere"


def test_wrap_omits_leading_spaces_on_continuation_rows():
    control = TextArea(console=fake_console())

    visual_lines, _, _ = control._build_visual_rows(("word    next",), 6)

    assert visual_lines == ["word", "next"]


def test_wrap_cursor_at_line_end_stays_on_current_visual_row():
    control = TextArea(console=fake_console())
    control.buffer.cursor_row = 0
    control.buffer.cursor_col = 6

    _, cursor_visual_row, cursor_visual_col = control._build_visual_rows(("abcdef",), 3)

    assert cursor_visual_row == 1
    assert cursor_visual_col == 3


def test_wrap_home_end_target_current_visual_row():
    control = TextArea(default_value="alpha beta gamma", wrap=True, console=fake_console())
    control.buffer.cursor_row = 0
    control.buffer.cursor_col = 8

    class _BodySpace:
        width = 8
        height = 4

    control._current_body_space = lambda: _BodySpace()  # type: ignore[method-assign]

    control._handle_key("HOME")
    assert control.buffer.cursor_col == 6

    control._handle_key("END")
    assert control.buffer.cursor_col == 10


def test_wrap_up_down_moves_by_visual_rows_not_logical_rows():
    control = TextArea(default_value="abcdefghij", wrap=True, width=12, height=6, console=fake_console())
    control.buffer.cursor_row = 0
    control.buffer.cursor_col = 8

    control._handle_key("UP_ARROW")
    assert control.buffer.cursor_row == 0
    assert control.buffer.cursor_col == 1

    control._handle_key("DOWN_ARROW")
    assert control.buffer.cursor_row == 0
    assert control.buffer.cursor_col == 8


def test_wrap_home_end_do_not_throw_during_run():
    reader = FakeReader(["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "HOME", "END", "ENTER"])
    control = TextArea(wrap=True, width=8, console=fake_console())

    result = control.run(reader=reader)

    assert result == "abcdefghij"


def test_renders_only_fixed_number_of_rows_when_space_is_unbounded():
    console = fake_console(width=40, height=24)
    control = TextArea(
        height=5,
        default_value="line1\nline2\nline3\nline4",
        console=console,
    )

    control.buffer.cursor_row = 0
    control.buffer.cursor_col = 0
    console.print(control._render())
    output = strip_ansi(console.file.getvalue())

    assert control.value == "line1\nline2\nline3\nline4"
    assert "line1" in output
    assert "line2" in output
    assert "line3" in output
    assert "line4" not in output


def test_scrollbar_track_appears_when_content_exceeds_rows():
    console = fake_console(width=40, height=24)
    reader = FakeReader(["ENTER"])
    control = TextArea(
        height=5,
        default_value="\n".join(f"row{i}" for i in range(1, 9)),
        transient=False,
        console=console,
    )

    _ = control.run(reader=reader)
    output = strip_ansi(console.file.getvalue())

    assert "░" in output or "█" in output


def test_wrap_auto_height_grows_for_wrapped_single_line():
    console = fake_console(width=20, height=20)
    control = TextArea(
        default_value="one two three four five six seven eight",
        wrap=True,
        width=16,
        console=console,
    )
    console.print(control._render())
    lines = strip_ansi(console.file.getvalue()).splitlines()
    # Body should grow beyond 1 row to display the wrapped words (+ 2 border rows)
    assert len(lines) > 4
    output = "\n".join(lines)
    assert "one" in output and "eight" in output


def test_page_up_down_only_notifies_when_cursor_moves_and_uses_visual_rows():
    changes = []
    control = TextArea(
        default_value="abcdefghij",
        wrap=True,
        width=8,
        height=4,
        on_change=lambda c: changes.append((c.buffer.cursor_row, c.buffer.cursor_col)),
        console=fake_console(),
    )
    control._render()  # prime wrap cache and _last_body_height
    control.buffer.cursor_row = 0
    control.buffer.cursor_col = 0

    # Already at top: PAGE_UP should not fire on_change
    control._handle_key("PAGE_UP")
    assert changes == []

    # PAGE_DOWN moves visually inside the single wrapped logical line
    control._handle_key("PAGE_DOWN")
    assert len(changes) == 1
    assert control.buffer.cursor_col > 0


def test_text_area_accepts_max_height():
    console = fake_console(width=40, height=24)
    control = TextArea(
        default_value="\n".join(f"line {i}" for i in range(20)),
        max_height=7,
        console=console,
    )
    console.print(control._render())
    lines = strip_ansi(console.file.getvalue()).splitlines()
    assert len(lines) == 7


def test_tab_expands_to_spaces_by_default_and_for_pasted_tabs():
    control = TextArea(console=fake_console())
    result = control.run(reader=FakeReader(["a", "TAB", "b\tc", "ENTER"]))
    assert result == "a    b    c"

    two_spaces = TextArea(tab_size=2, default_value="x\ty", console=fake_console())
    assert two_spaces.value == "x  y"


def test_tab_size_none_preserves_literal_tabs():
    control = TextArea(tab_size=None, console=fake_console())
    result = control.run(reader=FakeReader(["a", "TAB", "b\tc", "ENTER"]))
    assert result == "a\tb\tc"


def test_custom_tab_keybinding_works_inside_dialog():
    from get_rich import Dialog

    console = fake_console()
    dialog = Dialog(console=console)
    dialog.add_control(
        "code",
        "Code",
        TextArea(tab_size=2, keybindings={"tab": ["TAB", "CTRL_T"]}, console=console),
    )
    # CTRL_T indents inside the dialog while TAB still moves focus to Save
    result = dialog.run(reader=FakeReader(["CTRL_T", "x", "TAB", "ENTER"]))
    assert result == {"code": "  x"}
