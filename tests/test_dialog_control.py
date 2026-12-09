from io import StringIO
import re

import pytest
from rich.console import Console
from rich.text import Text

from get_rich import Chooser, Dialog, DialogMessages, Input, TextArea


class FakeReader:
    def __init__(self, keys):
        self._keys = list(keys)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read_key(self):
        if not self._keys:
            raise AssertionError("Reader exhausted before dialog exited")
        return self._keys.pop(0)


def fake_console() -> Console:
    return Console(file=StringIO(), force_terminal=True, color_system=None, width=100)


def _strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", text)


def test_dialog_add_control_requires_unique_names():
    dialog = Dialog(console=fake_console())
    dialog.add_control("name", Input(prompt="Name", console=fake_console()))

    with pytest.raises(ValueError, match="already in use"):
        dialog.add_control("name", Input(prompt="Alias", console=fake_console()))


def test_dialog_save_returns_dict_of_control_values():
    dialog = Dialog(console=fake_console(), title_text="Profile")
    dialog.add_control("name", Input(prompt="Name", default_value="Ada", console=fake_console()))
    dialog.add_control("team", Input(prompt="Team", default_value="Compiler", console=fake_console()))

    # Focus starts on first field. TAB to second, TAB to actions, ENTER on Save.
    result = dialog.run(reader=FakeReader(["TAB", "TAB", "ENTER"]))

    assert result == {"name": "Ada", "team": "Compiler"}


def test_dialog_chooser_starts_on_first_choice():
    dialog = Dialog(console=fake_console())
    dialog.add_control("role", Chooser(choices=["Engineer", "Designer"], console=fake_console()))

    # TAB to actions, ENTER on Save, without touching the chooser.
    result = dialog.run(reader=FakeReader(["TAB", "ENTER"]))

    assert result == {"role": ("Engineer", 0)}


def test_dialog_cancel_returns_none():
    dialog = Dialog(console=fake_console())
    dialog.add_control("name", Input(prompt="Name", console=fake_console()))

    result = dialog.run(reader=FakeReader(["ESC"]))

    assert result is None


def test_dialog_first_error_overlay_is_dismissed_without_consuming_key():
    def required(value: str):
        return "Required" if not value.strip() else None

    dialog = Dialog(console=fake_console())
    dialog.add_control("first", Input(prompt="First", validators=[required], console=fake_console()))
    dialog.add_control("second", Input(prompt="Second", validators=[required], console=fake_console()))

    keys = [
        "TAB",  # to second
        "TAB",  # to actions
        "ENTER",  # Save -> first field validation error overlay
        "x",  # dismiss overlay; should NOT be consumed by first input
        "A",  # type first value
        "TAB",  # move to second
        "B",  # type second value
        "TAB",  # move to actions
        "ENTER",  # Save
    ]
    result = dialog.run(reader=FakeReader(keys))

    assert result == {"first": "A", "second": "B"}


def test_dialog_style_injection_uses_dialog_frame_styles_and_preserves_explicit_child_styles():
    dialog = Dialog(
        console=fake_console(),
        styles={
            "border_style": "blue",
            "header_style": "bold green",
            "footer_style": "cyan",
        },
    )

    default_child = Input(prompt="Default", console=fake_console())
    explicit_child = Input(
        prompt="Explicit",
        styles={
            "show_border": True,
            "border_style": "red",
        },
        console=fake_console(),
    )

    dialog.add_control("default", default_child)
    dialog.add_control("explicit", explicit_child)

    assert default_child.frame_styles.show_border is False
    assert default_child.frame_styles.border_style == "blue"
    assert default_child.frame_styles.header_style == "bold green"

    # Explicit child frame styles are preserved.
    assert explicit_child.frame_styles.show_border is True
    assert explicit_child.frame_styles.border_style == "red"


def test_dialog_syncs_is_active_for_focused_child_and_actions():
    dialog = Dialog(console=fake_console())
    first = Input(prompt="First", default_value="a", console=fake_console())
    second = Input(prompt="Second", default_value="b", console=fake_console())
    dialog.add_control("first", first)
    dialog.add_control("second", second)

    assert first.is_active is True
    assert second.is_active is False

    dialog._handle_key("TAB")
    assert first.is_active is False
    assert second.is_active is True

    dialog._handle_key("TAB")
    assert first.is_active is False
    assert second.is_active is False


def test_dialog_default_active_background_is_on_grey23():
    dialog = Dialog(console=fake_console())

    assert dialog.dialog_styles.active_control_background == "on grey23"


def test_dialog_separator_option_renders_between_controls():
    console = fake_console()
    dialog = Dialog(
        console=console,
        styles={
            "show_control_separator": True,
            "control_separator_char": "-",
            "control_separator_style": "grey35",
        },
    )
    dialog.add_control("first", Input(prompt="First", console=fake_console()))
    dialog.add_control("second", Input(prompt="Second", console=fake_console()))

    console.print(dialog._render())
    output = _strip_ansi(console.file.getvalue())

    assert "---" in output


def test_dialog_renders_default_footer_from_messages():
    console = fake_console()
    dialog = Dialog(console=console, title_text="Profile")
    dialog.add_control("name", Input(prompt="Name", console=fake_console()))

    console.print(dialog._render())
    output = _strip_ansi(console.file.getvalue())

    assert "Tab/Shift+Tab Navigate" in output
    assert "Enter Confirm" in output
    assert "Esc Cancel" in output


def test_dialog_messages_customize_footer_and_error_overlay():
    console = fake_console()
    messages: DialogMessages = {
        "nav_instructions": "TAB to switch fields",
        "cancel_instructions": "ESC quits",
        "footer_separator": " | ",
        "error_title": "Check Fields",
        "error_subtitle": "Press any key",
    }
    dialog = Dialog(console=console, messages=messages)
    dialog.add_control("name", Input(prompt="Name", console=fake_console()))

    console.print(dialog._render())
    output = _strip_ansi(console.file.getvalue())

    assert "TAB to switch fields | Enter Confirm | ESC quits" in output
    assert dialog.messages.error_title == "Check Fields"
    assert dialog.messages.error_subtitle == "Press any key"


def test_dialog_footer_text_overrides_messages_and_empty_hides_footer():
    console = fake_console()
    dialog = Dialog(
        console=console,
        footer_text="[green italic]Custom dialog footer[/]",
        messages={"nav_instructions": "Should not appear"},
    )
    dialog.add_control("name", Input(prompt="Name", console=fake_console()))

    console.print(dialog._render())
    output = _strip_ansi(console.file.getvalue())

    assert "Custom dialog footer" in output
    assert "Should not appear" not in output

    text_console = fake_console()
    text_dialog = Dialog(console=text_console, footer_text=Text("Rich Text footer", style="cyan"))
    text_dialog.add_control("name", Input(prompt="Name", console=fake_console()))
    text_console.print(text_dialog._render())
    assert "Rich Text footer" in _strip_ansi(text_console.file.getvalue())

    hidden_console = fake_console()
    hidden_dialog = Dialog(console=hidden_console, footer_text="")
    hidden_dialog.add_control("name", Input(prompt="Name", console=fake_console()))
    hidden_console.print(hidden_dialog._render())
    hidden_output = _strip_ansi(hidden_console.file.getvalue())

    assert "Tab/Shift+Tab" not in hidden_output
    assert "Esc Cancel" not in hidden_output


def test_dialog_with_multiline_text_area_enter_inserts_newline():
    dialog = Dialog(console=fake_console(), title_text="Notes")
    dialog.add_control(
        "notes",
        TextArea(
            keybindings={"newline": ["ENTER"], "confirm": ["CTRL_D"]},
            console=fake_console(),
        ),
    )

    result = dialog.run(
        reader=FakeReader(["H", "i", "ENTER", "B", "y", "e", "TAB", "ENTER"])
    )

    assert result == {"notes": "Hi\nBye"}
