from io import StringIO

from rich.console import Console
from rich.table import Table

from get_rich import Confirm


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
            raise AssertionError("Reader exhausted before confirm exited")
        return self._keys.pop(0)


def fake_console() -> Console:
    return Console(file=StringIO(), force_terminal=True, color_system=None, width=80)


def test_select_with_right_arrow():
    reader = FakeReader(["RIGHT_ARROW", "ENTER"])
    control = Confirm(prompt="Proceed?", choices=["Yes", "No"], console=fake_console())

    result = control.run(reader=reader)

    assert result == ("No", 1)


def test_left_keys_move_selection_and_wrap():
    reader = FakeReader(["UP_ARROW", "ENTER"])
    control = Confirm(
        prompt="Proceed?",
        choices=["Yes", "No", "Cancel"],
        wrap_navigation=True,
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == ("Cancel", 2)


def test_tab_and_shift_tab_navigation():
    reader = FakeReader(["TAB", "TAB", "SHIFT_TAB", "ENTER"])
    control = Confirm(
        prompt="Pick:",
        choices=["One", "Two", "Three"],
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == ("Two", 1)


def test_cancel_returns_none_tuple():
    reader = FakeReader(["ESC"])
    control = Confirm(prompt="Proceed?", choices=["Yes", "No"], cancellable=True, console=fake_console())

    result = control.run(reader=reader)

    assert result == (None, None)


def test_default_render_is_minimal_single_line():
    control = Confirm(prompt="Delete file?", choices=["Yes", "No"], console=fake_console())

    renderable = control._render()

    assert isinstance(renderable, Table)
    assert control.styles.show_border is False
    assert renderable.row_count == 1


def test_prompt_is_rendered_verbatim_without_added_marker():
    sio = StringIO()
    console = Console(file=sio, force_terminal=True, color_system=None, width=80)

    reader = FakeReader(["ENTER"])
    control = Confirm(
        prompt="Delete this file? >",
        choices=["Yes", "No"],
        transient=False,
        console=console,
    )

    result = control.run(reader=reader)
    output = sio.getvalue()

    assert result == ("Yes", 0)
    assert "Delete this file? >" in output
    assert "Delete this file? >>" not in output


def test_choice_padding_and_separator_defaults():
    control = Confirm(prompt="Continue?", choices=["Yes", "No"], console=fake_console())

    assert control.styles.choice_padding == 1
    assert control.styles.choice_separator == ""
    assert control.styles.selected_prefix == "►"
    assert control.styles.selected_suffix == "◄"


def test_markup_choices_are_supported_and_return_plain_value():
    reader = FakeReader(["RIGHT_ARROW", "ENTER"])
    control = Confirm(
        prompt="Status:",
        choices=["[green]OK[/green]", "[red]Cancel[/red]"],
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == ("Cancel", 1)


def test_on_confirm_can_reject_then_accept():
    attempts = {"count": 0}

    def on_confirm(value, index, control):
        attempts["count"] += 1
        return attempts["count"] > 1

    reader = FakeReader(["ENTER", "ENTER"])
    control = Confirm(
        prompt="Proceed?",
        choices=["Yes", "No"],
        on_confirm=on_confirm,
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == ("Yes", 0)
    assert attempts["count"] == 2


def test_on_change_called_when_selection_changes():
    calls = {"count": 0}

    def on_change(control):
        calls["count"] += 1

    reader = FakeReader(["DOWN_ARROW", "LEFT_ARROW", "ENTER"])
    control = Confirm(
        prompt="Pick:",
        choices=["A", "B", "C"],
        on_change=on_change,
        console=fake_console(),
    )

    _ = control.run(reader=reader)

    assert calls["count"] == 2
