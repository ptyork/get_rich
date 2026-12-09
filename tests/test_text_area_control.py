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
