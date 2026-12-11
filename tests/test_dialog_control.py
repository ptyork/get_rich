from io import StringIO
import re

import pytest
from rich.console import Console
from rich.style import Style
from rich.text import Text

from get_rich import (
    OCEAN_BLUE,
    Button,
    Chooser,
    Confirm,
    Dialog,
    DialogMessages,
    Input,
    MultiChooser,
    TextArea,
)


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
    dialog.add_control("name", None, Input(prompt="Name", console=fake_console()))

    with pytest.raises(ValueError, match="already in use"):
        dialog.add_control("name", None, Input(prompt="Alias", console=fake_console()))


def test_dialog_save_returns_dict_of_control_values():
    dialog = Dialog(console=fake_console(), title_text="Profile")
    dialog.add_control("name", None, Input(prompt="Name", default_value="Ada", console=fake_console()))
    dialog.add_control("team", None, Input(prompt="Team", default_value="Compiler", console=fake_console()))

    # Focus starts on first field. TAB to second, TAB to actions, ENTER on Save.
    result = dialog.run(reader=FakeReader(["TAB", "TAB", "ENTER"]))

    assert result == {"name": "Ada", "team": "Compiler"}


def test_dialog_chooser_starts_on_first_choice():
    dialog = Dialog(console=fake_console())
    dialog.add_control("role", None, Chooser(choices=["Engineer", "Designer"], console=fake_console()))

    # TAB to actions, ENTER on Save, without touching the chooser.
    result = dialog.run(reader=FakeReader(["TAB", "ENTER"]))

    assert result == {"role": ("Engineer", 0)}


def test_dialog_cancel_returns_none():
    dialog = Dialog(console=fake_console())
    dialog.add_control("name", None, Input(prompt="Name", console=fake_console()))

    result = dialog.run(reader=FakeReader(["ESC"]))

    assert result is None


def required(value: str):
    return "Required" if not value.strip() else None


def render_text(dialog: Dialog) -> str:
    console = fake_console()
    console.print(dialog._render())
    return console.file.getvalue()


def test_dialog_save_reports_every_failing_field_and_focuses_the_first():
    dialog = Dialog(console=fake_console())
    dialog.add_control("first", None, Input(prompt="First", validators=[required], console=fake_console()))
    dialog.add_control("second", None, Input(prompt="Second", validators=[required], console=fake_console()))
    dialog._focused_index = 2  # Save button

    assert dialog.validate() is False
    assert dialog._focused_index == 0
    lines = render_text(dialog).splitlines()
    # Each error sits under its own field, inside the border.
    assert [i for i, line in enumerate(lines) if "Required" in line] == [2, 4]
    assert all(line.startswith("│") for line in lines[1:-1])


def test_dialog_fixing_fields_after_failed_save_saves():
    dialog = Dialog(console=fake_console())
    dialog.add_control("first", None, Input(prompt="First", validators=[required], console=fake_console()))
    dialog.add_control("second", None, Input(prompt="Second", validators=[required], console=fake_console()))

    # Save fails and focuses the first field; no key is spent dismissing anything.
    keys = ["TAB", "TAB", "ENTER", "A", "TAB", "B", "TAB", "ENTER"]
    assert dialog.run(reader=FakeReader(keys)) == {"first": "A", "second": "B"}


def test_dialog_summary_mode_lists_errors_above_the_buttons():
    dialog = Dialog(
        console=fake_console(),
        styles={"error_mode": "summary"},
        messages={"field_error": "{name} - {error}"},
    )
    dialog.add_control("first", None, Input(prompt="First", validators=[required], console=fake_console()))
    dialog.add_control("second", None, Input(prompt="Second", validators=[required], console=fake_console()))
    dialog.validate()

    lines = render_text(dialog).splitlines()
    error_rows = [i for i, line in enumerate(lines) if "Required" in line]
    save_row = next(i for i, line in enumerate(lines) if "Save" in line)
    assert len(error_rows) == 2
    assert "first - Required" in lines[error_rows[0]]
    assert "second - Required" in lines[error_rows[1]]
    assert error_rows[-1] < save_row


def test_dialog_fields_never_show_an_overlay():
    field = Input(
        prompt="Name", validators=[required], styles={"error_mode": "overlay"}, console=fake_console()
    )
    dialog = Dialog(console=fake_console())
    dialog.add_control("name", None, field)
    dialog.validate()

    text = render_text(dialog)
    assert "Required" in text
    assert "Press Any Key" not in text


def test_dialog_rechecks_a_field_on_each_edit_after_a_failed_save():
    field = Input(prompt="Code", validators=lambda v: None if len(v) >= 2 else "Too short", console=fake_console())
    dialog = Dialog(console=fake_console())
    dialog.add_control("code", None, field)
    dialog.validate()
    assert field._error_message == "Too short"

    dialog._handle_key("a")
    assert field._error_message == "Too short"
    dialog._handle_key("b")
    assert field._error_message is None
    dialog._handle_key("BACKSPACE")
    assert field._error_message == "Too short"
    dialog._handle_key("LEFT_ARROW")  # no value change: error stays
    assert field._error_message == "Too short"


def test_dialog_add_error_without_a_field_shows_above_buttons_and_clears_on_edit():
    dialog = Dialog(console=fake_console())
    dialog.add_control("a", None, Input(prompt="A", console=fake_console()))
    dialog.add_control("b", None, Input(prompt="B", console=fake_console()))
    dialog._handle_key("x")

    dialog.add_error("Must match")
    lines = render_text(dialog).splitlines()
    error_row = next(i for i, line in enumerate(lines) if "Must match" in line)
    assert error_row < next(i for i, line in enumerate(lines) if "Save" in line)

    dialog._handle_key("TAB")  # moving focus keeps the error
    assert "Must match" in render_text(dialog)
    dialog._handle_key("x")
    assert "Must match" not in render_text(dialog)


def test_dialog_control_on_confirm_message_shows_under_the_field():
    field = Input(prompt="User", on_confirm=lambda v: "Taken" if v == "bob" else True, console=fake_console())
    dialog = Dialog(console=fake_console())
    dialog.add_control("user", None, field)
    for key in "bob":
        dialog._handle_key(key)

    assert dialog.validate() is False
    assert "Taken" in render_text(dialog)
    dialog._handle_key("BACKSPACE")  # an edit re-checks validators; none fail
    assert field._error_message is None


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

    dialog.add_control("default", None, default_child)
    dialog.add_control("explicit", None, explicit_child)

    assert default_child.frame_styles.show_border is False
    assert default_child.frame_styles.border_style == "blue"
    assert default_child.frame_styles.header_style == "bold green"

    # Explicit child frame styles are preserved.
    assert explicit_child.frame_styles.show_border is True
    assert explicit_child.frame_styles.border_style == "red"


def test_dialog_style_preset_colors_frame_controls_and_buttons():
    console = Console(file=StringIO(), force_terminal=True, color_system="truecolor", width=80)
    dialog = Dialog(console=console, styles=OCEAN_BLUE)
    name = Input(default_value="Ada", console=console)
    role = Chooser(choices=["A", "B"], console=console)
    own = Chooser(choices=["C"], styles={"selection_style": "bold red"}, console=console)
    dialog.add_control("name", "Name", name)
    dialog.add_control("role", "Role", role)
    dialog.add_control("own", "Own", own)

    assert role.styles.selection_style == OCEAN_BLUE["selection_style"]
    assert own.styles.selection_style == "bold red"  # set on the control: kept
    assert name.frame_styles.body_style == ""  # inherits the dialog's

    segments = [seg for line in console.render_lines(dialog._render()) for seg in line]
    ada = next(seg for seg in segments if "Ada" in seg.text)
    save = next(seg for seg in segments if "Save" in seg.text)
    assert ada.style is not None and ada.style.bgcolor is not None
    assert ada.style.bgcolor == Style.parse(OCEAN_BLUE["body_style"]).bgcolor
    # Unfocused buttons are plain buttons, with no arrows, in the theme's colors.
    assert save.text == "  Save  "
    assert save.style is not None
    assert save.style.bgcolor == Style.parse(OCEAN_BLUE["button_style"]).bgcolor
    assert role.styles.inactive_selection_style == OCEAN_BLUE["inactive_selection_style"]

    dialog._focused_index = 3  # the buttons
    segments = [seg for line in console.render_lines(dialog._render()) for seg in line]
    save = next(seg for seg in segments if "Save" in seg.text)
    assert save.text == "► Save ◄"
    assert save.style is not None and save.style.bgcolor is not None
    assert save.style.bgcolor == Style.parse(OCEAN_BLUE["selection_style"]).bgcolor


def test_dialog_focus_background_shows_through_the_control():
    console = Console(file=StringIO(), force_terminal=True, color_system="truecolor", width=80)
    dialog = Dialog(
        console=console,
        styles={"body_style": "on grey11", "active_control_background": "on grey19"},
    )
    dialog.add_control("name", "Name", Input(default_value="Ada", console=console))

    segments = [seg for line in console.render_lines(dialog._render()) for seg in line]
    ada = next(seg for seg in segments if "Ada" in seg.text)
    assert ada.style is not None and ada.style.bgcolor is not None
    assert ada.style.bgcolor.name == "grey19"


def test_dialog_syncs_is_active_for_focused_child_and_actions():
    dialog = Dialog(console=fake_console())
    first = Input(prompt="First", default_value="a", console=fake_console())
    second = Input(prompt="Second", default_value="b", console=fake_console())
    dialog.add_control("first", None, first)
    dialog.add_control("second", None, second)

    assert first.is_active is True
    assert second.is_active is False

    dialog._handle_key("TAB")
    assert first.is_active is False
    assert second.is_active is True

    dialog._handle_key("TAB")
    assert first.is_active is False
    assert second.is_active is False


def test_dialog_has_no_focus_background_by_default():
    dialog = Dialog(console=fake_console())

    assert dialog.dialog_styles.active_control_background == ""


def labelled_dialog(console: Console, **kwargs) -> Dialog:
    dialog = Dialog(console=console, **kwargs)
    dialog.add_control("name", "Name", Input(prompt="Hidden", default_value="Ada", console=console))
    dialog.add_control("role", "Role", Chooser(choices=["Engineer", "Designer"], console=console))
    dialog.add_control("notify", "Email updates", Confirm(choices=["Yes", "No"], console=console))
    for nc in dialog._controls:
        nc.control._prepare()
    return dialog


def plain_lines(dialog: Dialog) -> list[str]:
    dialog.console.file = StringIO()
    dialog.console.print(dialog._render())
    return _strip_ansi(dialog.console.file.getvalue()).splitlines()


def test_dialog_labels_on_the_left_line_up_the_controls():
    lines = plain_lines(labelled_dialog(fake_console()))

    starts = {
        "Ada": next(line.index("Ada") for line in lines if "Ada" in line),
        # Caret column, then the radio marker the dialog turns on.
        "Engineer": next(line.index("Engineer") for line in lines if "Engineer" in line) - 4,
        "Yes": next(line.index("Yes") for line in lines if "Yes" in line) - 2,
    }
    assert len(set(starts.values())) == 1  # one column, after the longest label
    assert starts["Ada"] == len("│ Email updates  ")
    assert any(line[2:].startswith("Name ") for line in lines)
    assert not any("Hidden" in line for line in lines)  # the control's own prompt


def test_dialog_labels_above_sit_on_their_own_line():
    lines = plain_lines(labelled_dialog(fake_console(), styles={"label_position": "above"}))

    name_row = next(i for i, line in enumerate(lines) if "Name" in line)
    assert lines[name_row + 1][2:].startswith("Ada")
    assert any(line.startswith("│ Email updates ") for line in lines)


def test_dialog_labels_move_above_when_the_dialog_is_too_narrow():
    console = Console(file=StringIO(), force_terminal=True, color_system=None, width=40)
    dialog = Dialog(console=console)
    # 26 + 2 label columns leave less than 20 of the 36 inside the frame.
    dialog.add_control("x", "Twenty-six characters long", Input(default_value="Ada", console=console))

    lines = plain_lines(dialog)
    label_row = next(i for i, line in enumerate(lines) if "Twenty-six characters long" in line)
    assert lines[label_row + 1][2:].startswith("Ada")


def test_dialog_none_label_keeps_the_controls_own_header_at_full_width():
    dialog = labelled_dialog(fake_console())
    dialog.add_control("notes", None, TextArea(header_text="Notes", height=2, console=dialog.console))

    lines = plain_lines(dialog)
    assert any(line[2:].startswith("Notes") for line in lines)


def test_dialog_empty_label_still_gets_the_label_column():
    console = fake_console()
    dialog = Dialog(console=console)
    dialog.add_control("a", "Name", Input(default_value="Ada", console=console))
    dialog.add_control("b", "", Input(prompt="Hidden", default_value="Bob", console=console))

    lines = plain_lines(dialog)
    ada = next(line.index("Ada") for line in lines if "Ada" in line)
    assert next(line.index("Bob") for line in lines if "Bob" in line) == ada
    assert not any("Hidden" in line for line in lines)


def test_dialog_focused_row_has_background_and_bold_label():
    console = Console(file=StringIO(), force_terminal=True, color_system="standard", width=100)
    dialog = labelled_dialog(console, styles={"active_control_background": "on dark_blue"})
    dialog._focused_index = 1  # Role

    segments = [seg for line in console.render_lines(dialog._render()) for seg in line]
    role = next(seg for seg in segments if seg.text.startswith("Role"))
    name = next(seg for seg in segments if seg.text.startswith("Name"))
    assert role.style is not None and role.style.bold
    assert role.style.bgcolor is not None and role.style.bgcolor.name == "dark_blue"
    assert not (name.style and name.style.bold)


def test_dialog_enter_checks_a_field_and_moves_to_the_next():
    console = fake_console()
    dialog = Dialog(console=console)
    name = Input(validators=lambda v: None if v else "Required", console=console)
    dialog.add_control("name", "Name", name)
    dialog.add_control("team", "Team", Input(console=console))

    dialog._handle_key("ENTER")  # empty: stays, shows the error
    assert dialog._focused_index == 0
    assert name._error_message == "Required"
    dialog._handle_key("A")
    dialog._handle_key("ENTER")
    assert dialog._focused_index == 1


def test_dialog_enter_keeps_the_caret_when_focus_returns():
    console = Console(file=StringIO(), force_terminal=True, color_system="standard", width=100)
    dialog = Dialog(console=console)
    name = Input(default_value="Ada", console=console)
    dialog.add_control("name", "Name", name)
    dialog.add_control("team", "Team", Input(console=console))

    def render_name() -> str:
        console.file = StringIO()
        console.print(name._render_input_line())
        return console.file.getvalue()

    with_caret = render_name()
    name.is_active = False
    assert render_name() != with_caret  # the caret shows only while focused

    dialog._handle_key("ENTER")
    dialog._handle_key("SHIFT_TAB")
    assert render_name() == with_caret


def test_dialog_focused_background_reaches_the_border():
    console = Console(file=StringIO(), force_terminal=True, color_system="standard", width=100)
    dialog = labelled_dialog(console, styles={"active_control_background": "on dark_blue"})

    first_line = console.render_lines(dialog._render())[1]  # under the top border
    margin = first_line[1]  # right after "│"
    assert margin.style is not None and margin.style.bgcolor is not None


def test_dialog_brackets_the_focused_control():
    dialog = labelled_dialog(fake_console())

    lines = plain_lines(dialog)  # Name, one line
    name = next(line for line in lines if "Ada" in line)
    assert name.startswith("│[Name") and name.endswith("]│")
    assert sum("[" in line for line in lines) == 1

    dialog._focused_index = 1  # Role, two lines
    lines = plain_lines(dialog)
    top = next(i for i, line in enumerate(lines) if "Engineer" in line)
    assert lines[top].startswith("│⎡Role") and lines[top].endswith("⎤│")
    assert lines[top + 1].startswith("│⎣") and lines[top + 1].endswith("⎦│")

    dialog.add_control("bio", "Bio", TextArea(height=4, console=dialog.console))
    dialog._focused_index = 3  # four lines
    lines = plain_lines(dialog)
    top = next(i for i, line in enumerate(lines) if "Bio" in line)
    assert [line[1] for line in lines[top : top + 4]] == ["⎡", "⎢", "⎢", "⎣"]
    assert [line[-2] for line in lines[top : top + 4]] == ["⎤", "⎥", "⎥", "⎦"]


def test_dialog_focus_brackets_can_be_turned_off():
    dialog = labelled_dialog(fake_console(), styles={"show_focus_brackets": False})

    assert not any("[" in line for line in plain_lines(dialog))


def test_dialog_stays_within_a_narrow_terminal():
    console = Console(file=StringIO(), force_terminal=True, color_system=None, width=60)
    dialog = labelled_dialog(console)

    lines = plain_lines(dialog)
    assert max(len(line) for line in lines) <= 60
    assert any(line[2:].startswith("Name           Ada") for line in lines)


def test_dialog_footer_shows_the_focused_controls_keys_after_tab():
    console = fake_console()
    dialog = Dialog(console=console)
    dialog.add_control("name", "Name", Input(console=console))
    dialog.add_control("bio", "Bio", TextArea(height=2, console=console))
    dialog.add_control("role", "Role", Chooser(choices=["A", "B"], console=console))
    dialog.add_control("tags", "Tags", MultiChooser(choices=["x", "y"], console=console))
    dialog.add_control("notify", "Email", Confirm(choices=["Yes", "No"], console=console))

    footers = []
    for focus in range(6):
        dialog._focused_index = focus
        footers.append(plain_lines(dialog)[-2].strip("│ "))
    tab, esc = "Tab/Shift+Tab Switch Field", "Esc Cancel"
    assert footers == [
        f"{tab} • {esc}",
        f"{tab} • Ctrl+J New Line • {esc}",
        f"{tab} • ↑↓ Navigate • {esc}",
        f"{tab} • ↑↓ Navigate • Space Toggle • {esc}",
        f"{tab} • ←→ Choose • {esc}",
        f"{tab} • ←→ Choose • Enter Select • {esc}",
    ]
    # Inside a dialog, a control's own footer is hidden.
    assert sum("↑↓ Navigate" in line for line in plain_lines(dialog)) == 0


def test_dialog_brackets_the_focused_buttons():
    dialog = labelled_dialog(fake_console())
    dialog._focused_index = 3  # the buttons

    row = next(line for line in plain_lines(dialog) if "Save" in line)
    assert row.startswith("│[") and row.endswith("]│")


def test_dialog_buttons_are_centered():
    lines = plain_lines(labelled_dialog(fake_console()))

    row = next(line for line in lines if "Save" in line).strip("│")
    left = len(row) - len(row.lstrip())
    right = len(row) - len(row.rstrip())
    # The unselected Cancel keeps blank marker space on its right.
    assert abs(left - right) <= 3


def test_dialog_summary_errors_use_the_label():
    console = fake_console()
    dialog = Dialog(console=console, styles={"error_mode": "summary"})
    dialog.add_control("pw", "Password", Input(validators=lambda v: None if v else "Required", console=console))
    dialog.validate()

    assert any("Password: Required" in line for line in plain_lines(dialog))


def test_dialog_separator_draws_a_line_between_controls():
    console = fake_console()
    dialog = Dialog(console=console, styles={"control_separator": "=-"})
    dialog.add_control("first", "First", Input(console=console))
    dialog.add_control("second", "Second", Input(console=console))
    dialog.add_control("third", "Third", Input(console=console))

    lines = plain_lines(dialog)
    separators = [line for line in lines if "=-" in line]
    assert len(separators) == 2  # between controls only
    line = separators[0]
    assert line.startswith("│ =-") and line.endswith(" │")  # margins stay blank
    inner = line[2:-2]
    assert inner == ("=-" * len(inner))[: len(inner)]


def test_dialog_has_no_separators_by_default():
    dialog = labelled_dialog(fake_console())

    assert not any("---" in line or "───" in line for line in plain_lines(dialog)[1:-1])


def test_dialog_renders_default_footer_from_messages():
    console = fake_console()
    dialog = Dialog(console=console, title_text="Profile")
    dialog.add_control("name", None, Input(prompt="Name", console=fake_console()))

    console.print(dialog._render())
    output = _strip_ansi(console.file.getvalue())

    assert "Tab/Shift+Tab Switch Field • Esc Cancel" in output

    dialog._move_focus(1)  # the buttons
    assert "Tab/Shift+Tab Switch Field • ←→ Choose • Enter Select • Esc Cancel" in plain_lines(dialog)[-2]


def test_dialog_footer_names_the_cancel_button_esc_presses():
    discard = Dialog(console=fake_console(), buttons=[Button("Publish", Dialog.save), Button("Discard")])
    discard.add_control("name", None, Input(prompt="Name", console=fake_console()))
    assert plain_lines(discard)[-2].rstrip(" │").endswith("Esc Discard")

    # No cancel button: Esc does nothing, so the footer doesn't mention it.
    no_cancel = Dialog(console=fake_console(), buttons=[Button("OK", Dialog.save)])
    no_cancel.add_control("name", None, Input(prompt="Name", console=fake_console()))
    assert "Esc" not in plain_lines(no_cancel)[-2]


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
    dialog.add_control("name", None, Input(prompt="Name", console=fake_console()))

    console.print(dialog._render())
    output = _strip_ansi(console.file.getvalue())

    assert "TAB to switch fields | ESC quits" in output
    assert dialog.messages.error_title == "Check Fields"
    assert dialog.messages.error_subtitle == "Press any key"


def test_dialog_footer_text_overrides_messages_and_empty_hides_footer():
    console = fake_console()
    dialog = Dialog(
        console=console,
        footer_text="[green italic]Custom dialog footer[/]",
        messages={"nav_instructions": "Should not appear"},
    )
    dialog.add_control("name", None, Input(prompt="Name", console=fake_console()))

    console.print(dialog._render())
    output = _strip_ansi(console.file.getvalue())

    assert "Custom dialog footer" in output
    assert "Should not appear" not in output

    text_console = fake_console()
    text_dialog = Dialog(console=text_console, footer_text=Text("Rich Text footer", style="cyan"))
    text_dialog.add_control("name", None, Input(prompt="Name", console=fake_console()))
    text_console.print(text_dialog._render())
    assert "Rich Text footer" in _strip_ansi(text_console.file.getvalue())

    hidden_console = fake_console()
    hidden_dialog = Dialog(console=hidden_console, footer_text="")
    hidden_dialog.add_control("name", None, Input(prompt="Name", console=fake_console()))
    hidden_console.print(hidden_dialog._render())
    hidden_output = _strip_ansi(hidden_console.file.getvalue())

    assert "Tab/Shift+Tab" not in hidden_output
    assert "Esc Cancel" not in hidden_output


def test_dialog_with_multiline_text_area_enter_inserts_newline():
    dialog = Dialog(console=fake_console(), title_text="Notes")
    dialog.add_control(
        "notes", None,
        TextArea(
            keybindings={"newline": ["ENTER"], "confirm": ["CTRL_D"]},
            console=fake_console(),
        ),
    )

    result = dialog.run(
        reader=FakeReader(["H", "i", "ENTER", "B", "y", "e", "TAB", "ENTER"])
    )

    assert result == {"notes": "Hi\nBye"}


def test_dialog_should_confirm_validates_field_without_closing_dialog():
    def required_digits(value: str):
        return None if value.isdigit() else "Digits only"

    pin = Input(
        prompt="PIN",
        max_length=2,
        validators=required_digits,
        should_confirm=lambda c: len(c.value) == 2,
        console=fake_console(),
    )
    dialog = Dialog(console=fake_console())
    dialog.add_control("pin", None, pin)

    # "1x" fails field validation but the dialog stays open; fix it and Save.
    keys = ["1", "x", "BACKSPACE", "2", "TAB", "ENTER"]
    assert dialog.run(reader=FakeReader(keys)) == {"pin": "12"}


def _hooked_input(name, calls, **kwargs):
    return Input(
        prompt=name,
        before_run=lambda c: calls.append(f"{name}.before_run"),
        after_run=lambda c: calls.append(f"{name}.after_run:{c.result!r}"),
        console=fake_console(),
        **kwargs,
    )


@pytest.mark.parametrize(
    ("keys", "result"),
    [(["TAB", "TAB", "ENTER"], "'A'"), (["ESC"], "None")],
)
def test_dialog_hooks_wrap_control_hooks_in_order(keys, result):
    calls = []
    dialog = Dialog(
        console=fake_console(),
        before_run=lambda d: calls.append("dialog.before_run"),
        after_run=lambda d: calls.append("dialog.after_run"),
    )
    dialog.add_control("a", None, _hooked_input("a", calls, default_value="A"))
    dialog.add_control("b", None, _hooked_input("b", calls, default_value="B"))

    dialog.run(reader=FakeReader(keys))

    assert calls == [
        "dialog.before_run",
        "a.before_run",
        "b.before_run",
        f"a.after_run:{result}",
        f"b.after_run:{result.replace('A', 'B')}",
        "dialog.after_run",
    ]


def test_dialog_save_button_checks_across_fields():
    seen = []

    def save(dialog):
        seen.append(dict(dialog.value))
        if not dialog.validate():
            return False
        if dialog.value["password"] != dialog.value["again"]:
            dialog.add_error("Passwords don't match", field="again")
            return False
        return dialog.value

    dialog = Dialog(console=fake_console(), buttons=[Button("Save", save), Button("Cancel")])
    dialog.add_control("password", None, Input(prompt="Password", console=fake_console()))
    dialog.add_control("again", None, Input(prompt="Again", console=fake_console()))

    keys = ["a", "b", "TAB", "a", "c", "TAB", "ENTER"]  # mismatch: focus moves to "again"
    keys += ["BACKSPACE", "b", "TAB", "ENTER"]  # fixed: saves
    assert dialog.run(reader=FakeReader(keys)) == {"password": "ab", "again": "ab"}
    assert seen == [{"password": "ab", "again": "ac"}, {"password": "ab", "again": "ab"}]
    assert dialog.pressed == "Save"


def test_dialog_save_checks_controls_before_returning_values():
    dialog = Dialog(console=fake_console())
    dialog.add_control(
        "name", None,
        Input(prompt="Name", validators=lambda v: None if v else "Required", console=fake_console()),
    )

    keys = ["TAB", "ENTER", "N", "TAB", "ENTER"]  # first Save fails and focuses the field
    assert dialog.run(reader=FakeReader(keys)) == {"name": "N"}


def test_dialog_button_result_is_what_on_press_returns():
    dialog = Dialog(
        console=fake_console(),
        buttons=[
            Button("Save", Dialog.save),
            Button("Draft", lambda d: {"draft": d.value["name"]}),
            Button("Cancel"),
        ],
    )
    dialog.add_control("name", "Name", Input(default_value="Ada", console=fake_console()))

    assert dialog.run(reader=FakeReader(["TAB", "RIGHT_ARROW", "ENTER"])) == {"draft": "Ada"}
    assert dialog.pressed == "Draft"
    assert dialog.control("name").result == "Ada"  # a button with on_press accepts


def test_dialog_cancel_and_esc_return_none_and_cancel_the_controls():
    for keys, pressed in ((["TAB", "RIGHT_ARROW", "ENTER"], "Cancel"), (["ESC"], "Cancel")):
        dialog = Dialog(console=fake_console())
        dialog.add_control("name", "Name", Input(default_value="Ada", console=fake_console()))
        assert dialog.run(reader=FakeReader(keys)) is None
        assert dialog.pressed == pressed
        assert dialog.control("name").result is None


def test_dialog_esc_without_a_cancel_button_does_nothing():
    dialog = Dialog(console=fake_console(), buttons=[Button("Close", lambda d: "closed")])
    dialog.add_control("name", "Name", Input(console=fake_console()))

    assert dialog.run(reader=FakeReader(["ESC", "TAB", "ENTER"])) == "closed"
    assert dialog.pressed == "Close"


def test_dialog_button_can_keep_it_open_and_return_a_falsy_result():
    presses = []

    def first_time_no(dialog):
        presses.append(1)
        return False if len(presses) == 1 else {}

    dialog = Dialog(console=fake_console(), buttons=[Button("OK", first_time_no)])
    dialog.add_control("name", "Name", Input(console=fake_console()))

    assert dialog.run(reader=FakeReader(["TAB", "ENTER", "ENTER"])) == {}  # {} still closes
    assert len(presses) == 2


def test_dialog_should_confirm_presses_the_first_button():
    dialog = Dialog(
        console=fake_console(),
        should_confirm=lambda d: len(d.value["pin"]) == 2,
        buttons=[Button("Go", lambda d: d.value["pin"]), Button("Cancel")],
    )
    dialog.add_control("pin", "PIN", Input(console=fake_console()))

    assert dialog.run(reader=FakeReader(["1", "2"])) == "12"


def test_dialog_add_error_on_a_field_focuses_it():
    dialog = Dialog(console=fake_console())
    dialog.add_control("a", "A", Input(console=fake_console()))
    dialog.add_control("b", "B", Input(console=fake_console()))

    dialog.add_error("Taken", field="b")
    assert dialog._focused_index == 1
    assert "Taken" in render_text(dialog)
    with pytest.raises(KeyError):
        dialog.add_error("x", field="missing")
    with pytest.raises(KeyError):
        dialog.control("missing")


def test_dialog_needs_a_button():
    with pytest.raises(ValueError):
        Dialog(console=fake_console(), buttons=[])


def test_dialog_on_key_runs_before_dialog_and_control():
    control_keys = []

    def dialog_key(key, dialog):
        if key == "q":
            return None  # swallowed: the field never sees it
        if key == "CTRL_S":
            return "ESC"  # remapped to the dialog's cancel key
        return key

    dialog = Dialog(console=fake_console(), on_key=dialog_key)
    dialog.add_control(
        "name", None,
        Input(prompt="Name", on_key=lambda k, c: control_keys.append(k) or k, console=fake_console()),
    )

    assert dialog.run(reader=FakeReader(["q", "a", "CTRL_S"])) is None
    assert control_keys == ["a"]


def test_dialog_on_change_fires_when_a_value_changes():
    changes = []
    dialog = Dialog(console=fake_console(), on_change=lambda d: changes.append(d.value["name"]))
    dialog.add_control("name", None, Input(prompt="Name", console=fake_console()))

    # LEFT_ARROW and TAB change no value, so they don't fire on_change.
    dialog.run(reader=FakeReader(["a", "b", "LEFT_ARROW", "TAB", "ENTER"]))
    assert changes == ["a", "ab"]


def test_dialog_should_confirm_saves_when_complete():
    dialog = Dialog(console=fake_console(), should_confirm=lambda d: len(d.value["pin"]) == 2)
    dialog.add_control("pin", None, Input(prompt="PIN", console=fake_console()))

    assert dialog.run(reader=FakeReader(["1", "2"])) == {"pin": "12"}


def test_dialog_clears_field_error_on_next_key():
    pin = Input(
        prompt="PIN",
        max_length=2,
        validators=lambda v: None if v.isdigit() else "Digits only",
        should_confirm=lambda c: len(c.value) == 2,
        console=fake_console(),
    )
    dialog = Dialog(console=fake_console())
    dialog.add_control("pin", None, pin)

    dialog._handle_key("1")
    dialog._handle_key("x")
    assert pin._error_message == "Digits only"
    dialog._handle_key("BACKSPACE")
    assert pin._error_message is None


def button_segments(dialog) -> dict[str, str]:
    lines = dialog.console.render_lines(dialog._render())
    return {
        seg.text: str(seg.style)
        for line in lines
        for seg in line
        if "Save" in seg.text or "Cancel" in seg.text and "Esc" not in seg.text
    }


def test_dialog_buttons_look_like_buttons_until_focused():
    console = Console(file=StringIO(), force_terminal=True, color_system="truecolor", width=80)
    dialog = Dialog(console=console)
    dialog.add_control("name", "Name", Input(console=console))

    unfocused = button_segments(dialog)
    assert unfocused == {"  Save  ": "white on grey30", "  Cancel  ": "white on grey30"}

    dialog._move_focus(1)
    focused = button_segments(dialog)
    assert "► Save ◄" in focused and "  Cancel  " in focused


def test_dialog_buttons_always_start_on_save():
    dialog = Dialog(console=fake_console())
    dialog.add_control("name", "Name", Input(console=fake_console()))

    dialog._move_focus(1)
    dialog._handle_key("RIGHT_ARROW")
    assert dialog._button_index == 1
    dialog._move_focus(1)  # back to Name
    dialog._move_focus(1)  # and to the buttons again
    assert dialog._button_index == 0


def test_dialog_cancel_button_cancels():
    dialog = Dialog(console=fake_console())
    dialog.add_control("name", "Name", Input(console=fake_console()))
    dialog._move_focus(1)

    dialog._handle_key("RIGHT_ARROW")
    assert dialog._handle_key("ENTER") == "press"
    assert dialog._buttons[dialog._button_index].label == "Cancel"
    dialog._handle_key("LEFT_ARROW")
    assert dialog._buttons[dialog._button_index].label == "Save"


def test_dialog_transient_false_prints_once_without_focus_chrome():
    console = Console(file=StringIO(), force_terminal=True, color_system=None, width=80)
    dialog = Dialog(title_text="Profile", transient=False, console=console)
    dialog.add_control("name", "Name", Input(default_value="Ada", console=console))

    result = dialog.run(reader=FakeReader(["TAB", "ENTER"]))
    assert result == {"name": "Ada"}

    # Live runs transient=True and clears its frames, then Dialog prints once inactive
    raw = console.file.getvalue()
    after_clear = _strip_ansi(raw.split("\x1b[2K")[-1])
    assert after_clear.count("Profile") == 1
    assert "► Save ◄" not in after_clear
    assert "│[Name" not in after_clear
    assert "Ada" in after_clear


def test_dialog_esc_clears_child_chooser_filter_before_cancelling():
    console = fake_console()
    dialog = Dialog(console=console)
    chooser = Chooser(choices=["Apple", "Banana", "Cherry"], enable_filtering=True, console=console)
    dialog.add_control("fruit", "Fruit", chooser)

    # Type filter "b", first ESC clears filter (dialog stays open), second ESC cancels dialog
    result = dialog.run(reader=FakeReader(["b", "ESC", "ESC"]))
    assert result is None
    assert chooser.filter_text == ""


def test_dialog_with_file_chooser_navigates_and_returns_path(tmp_path):
    from get_rich import FileChooser

    sub = tmp_path / "docs"
    sub.mkdir()
    target = sub / "readme.md"
    target.write_text("hi")

    console = fake_console()
    dialog = Dialog(console=console)
    dialog.add_control("file", "File", FileChooser(initial_path=tmp_path, console=console))

    # Enter navigates into docs/ (focus stays on FileChooser), Enter picks readme.md and moves to Save, Enter saves
    result = dialog.run(reader=FakeReader(["ENTER", "ENTER", "ENTER"]))
    assert result == {"file": target.resolve()}


def test_dialog_validate_rejects_file_chooser_on_directory_without_navigating(tmp_path):
    from get_rich import FileChooser

    sub = tmp_path / "subdir"
    sub.mkdir()

    console = fake_console()
    dialog = Dialog(console=console)
    fc = FileChooser(initial_path=tmp_path, console=console)
    dialog.add_control("file", "File", fc)
    fc._prepare()

    # Highlighted on subdir/; validate() rejects without navigating into subdir/
    assert dialog.validate() is False
    assert fc.current_path == tmp_path.resolve()
    assert fc._error_message == "Please select a file"


def test_dialog_respects_explicit_child_width():
    console = Console(file=StringIO(), force_terminal=True, color_system=None, width=100)
    dialog = Dialog(console=console)
    dialog.add_control("wide", "Label", Input(width=45, console=console))

    lines = plain_lines(dialog)
    # 45 (input) + 7 ("Label  ") + 4 (dialog border & margins) = 56
    assert max(len(line) for line in lines) >= 56


def test_dialog_error_with_invalid_markup_does_not_crash():
    console = fake_console()
    dialog = Dialog(console=console)
    dialog.add_control("name", "Name", Input(console=console))
    dialog.add_error("Invalid [/] markup")

    lines = plain_lines(dialog)
    assert any("Invalid [/] markup" in line for line in lines)


def test_dialog_focus_brackets_fall_back_to_pipes_on_legacy_windows(monkeypatch):
    console = fake_console()
    monkeypatch.setattr(console, "legacy_windows", True)
    dialog = labelled_dialog(console)
    dialog._focused_index = 1  # Role (2 lines)

    lines = plain_lines(dialog)
    top = next(i for i, line in enumerate(lines) if "Engineer" in line)
    assert lines[top].startswith("│|Role") and lines[top].endswith("|│")
    assert lines[top + 1].startswith("│|") and lines[top + 1].endswith("|│")
