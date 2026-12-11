from io import StringIO

from rich.console import Console
from rich.table import Table

from get_rich import Input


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
            raise AssertionError("Reader exhausted before input exited")
        return self._keys.pop(0)


def fake_console() -> Console:
    return Console(file=StringIO(), force_terminal=True, color_system=None, width=80)


def test_accepts_basic_text_input():
    reader = FakeReader(["h", "i", "ENTER"])
    control = Input(prompt="Name", console=fake_console())

    result = control.run(reader=reader)

    assert result == "hi"


def test_default_value_is_prefilled_and_editable():
    reader = FakeReader(["LEFT_ARROW", "BACKSPACE", "ENTER"])
    control = Input(prompt="Value", default_value="abc", console=fake_console())

    result = control.run(reader=reader)

    assert result == "ac"


def test_left_right_and_delete_work():
    reader = FakeReader(["LEFT_ARROW", "LEFT_ARROW", "DELETE", "ENTER"])
    control = Input(prompt="Value", default_value="abc", console=fake_console())

    result = control.run(reader=reader)

    assert result == "ac"


def test_space_token_is_inserted():
    reader = FakeReader(["a", "SPACE", "b", "ENTER"])
    control = Input(prompt="Phrase", console=fake_console())

    result = control.run(reader=reader)

    assert result == "a b"


def test_multiline_ctrl_j_inserts_newline_by_default():
    reader = FakeReader(["h", "i", "CTRL_J", "t", "h", "e", "r", "e", "ENTER"])
    control = Input(prompt="Message", multiline=True, console=fake_console())

    result = control.run(reader=reader)

    assert result == "hi\nthere"


def test_multiline_shift_enter_inserts_newline_when_explicitly_bound():
    reader = FakeReader(["h", "i", "SHIFT_ENTER", "t", "h", "e", "r", "e", "ENTER"])
    control = Input(
        prompt="Message",
        multiline=True,
        keybindings={"newline": ["SHIFT_ENTER"]},
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == "hi\nthere"


def test_multiline_can_remap_enter_to_newline_and_ctrl_enter_to_confirm():
    reader = FakeReader(["h", "i", "ENTER", "t", "h", "e", "r", "e", "CTRL_ENTER"])
    control = Input(
        prompt="Message",
        multiline=True,
        keybindings={
            "newline": ["ENTER"],
            "confirm": ["CTRL_ENTER"],
        },
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == "hi\nthere"


def test_cancel_returns_none_when_cancellable():
    reader = FakeReader(["ESC"])
    control = Input(prompt="Cancel me", cancellable=True, console=fake_console())

    result = control.run(reader=reader)

    assert result is None


def test_default_render_is_minimal_prompt_line_only():
    control = Input(prompt="Name", console=fake_console())

    renderable = control._render()

    assert isinstance(renderable, Table)
    assert control.styles.show_border is False
    assert control.footer_parts == []
    assert renderable.row_count == 1
    assert control.styles.error_mode == "below"




def test_single_validator_rejects_then_accepts():
    reader = FakeReader(["ENTER", "o", "k", "ENTER"])
    control = Input(
        prompt="Required",
        validators=(lambda value: "Required" if not value else None),
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == "ok"


def test_validator_collection_supports_value_and_control_callbacks():
    calls = []

    def not_empty(value):
        return bool(value)

    def min_len_three(value, control):
        calls.append((value, control.current_value))
        return "Too short" if len(value) < 3 else None

    reader = FakeReader(["a", "b", "ENTER", "c", "ENTER"])
    control = Input(
        prompt="Code",
        validators=[not_empty, min_len_three],
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == "abc"
    assert calls


def test_on_confirm_message_becomes_the_error_and_next_key_is_typed():
    def make():
        return Input(
            prompt="User",
            on_confirm=lambda value: "Taken" if value == "bob" else True,
            console=fake_console(),
        )

    control = make()
    for key in "bob":
        control._handle_key(key)
    assert control._confirm() is False
    assert control._error_message == "Taken"

    # Shown under the control, so the key that clears it is also typed.
    keys = ["b", "o", "b", "ENTER", "BACKSPACE", "x", "ENTER"]
    assert make().run(reader=FakeReader(keys)) == "box"


def test_on_confirm_can_reject_once_then_accept():
    attempts = {"count": 0}

    def on_confirm(value, control):
        attempts["count"] += 1
        return attempts["count"] > 1

    reader = FakeReader(["ENTER", "ENTER"])
    control = Input(
        prompt="Confirm",
        default_value="yes",
        on_confirm=on_confirm,
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == "yes"
    assert attempts["count"] == 2


def test_on_change_called_for_cursor_and_text_changes():
    change_count = {"count": 0}

    def on_change(control):
        change_count["count"] += 1

    reader = FakeReader(["a", "LEFT_ARROW", "RIGHT_ARROW", "ENTER"])
    control = Input(prompt="Track", on_change=on_change, console=fake_console())

    _ = control.run(reader=reader)

    assert change_count["count"] >= 3


def test_transient_is_passed_to_live(monkeypatch):
    from get_rich import base_control as base_control_module

    seen = {"transient": None}

    class DummyLive:
        def __init__(self, renderable, **kwargs):
            seen["transient"] = kwargs.get("transient")

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def update(self, renderable):
            return None

        def refresh(self):
            return None

    monkeypatch.setattr(base_control_module, "Live", DummyLive)

    reader = FakeReader(["ENTER"])
    control = Input(prompt="Transient", transient=False, console=fake_console())

    result = control.run(reader=reader)

    assert result == ""
    assert seen["transient"] is True


def test_non_transient_keeps_only_final_accepted_render():
    sio = StringIO()
    console = Console(file=sio, force_terminal=True, color_system=None, width=80)

    control = Input(
        prompt="Host",
        default_value="localhost",
        validators=[lambda value: "Value must contain a dot (.)" if "." not in value else None],
        transient=False,
        console=console,
    )
    reader = FakeReader(["ENTER", ".", "ENTER"])

    result = control.run(reader=reader)
    output = sio.getvalue()

    assert result == "localhost."
    assert "Host> localhost." in output
    assert "|" not in output


def test_esc_is_ignored_by_default_so_input_always_returns_an_answer():
    reader = FakeReader(["ESC", "h", "i", "ENTER"])
    control = Input(prompt="Test", console=fake_console())

    result = control.run(reader=reader)

    assert result == "hi"


def test_base_overlay_messages_are_merged_from_input_messages():
    control = Input(
        prompt="Host",
        messages={
            "error_title": "Validation Error",
            "error_subtitle": "Fix value and retry",
        },
        console=fake_console(),
    )

    assert control.base_messages.error_title == "Validation Error"
    assert control.base_messages.error_subtitle == "Fix value and retry"


def test_accepted_render_has_no_caret():
    control = Input(prompt="Name", default_value="hello", console=fake_console())
    control.is_active = False  # as after the answer is accepted

    line = control._render_input_line()

    assert "|" not in line.plain
    assert line.plain == "Name> hello"


def test_mask_text_hides_value_in_rendered_line():
    control = Input(
        prompt="Password",
        default_value="secret",
        mask_text=True,
        console=fake_console(),
    )
    control.cursor_position = len(control.value)

    line = control._render_input_line()

    assert "secret" not in line.plain
    assert line.plain.startswith("Password> ••••••")


def test_mask_text_still_returns_real_value():
    reader = FakeReader(["s", "e", "c", "r", "e", "t", "ENTER"])
    control = Input(
        prompt="Password",
        mask_text=True,
        console=fake_console(),
    )

    result = control.run(reader=reader)

    assert result == "secret"


def test_input_control_width_shows_horizontal_overflow_indicators():
    control = Input(
        prompt="Name",
        default_value="abcdefghijklmnopqrstuvwxyz",
        width=14,
        console=fake_console(),
    )

    line = control._render_input_line()

    assert "<" in line.plain


def test_block_caret_inverts_character_when_covering_text():
    control = Input(
        prompt="Name",
        default_value="abc",
        styles={"caret_mode": "block", "caret_style": "yellow"},
        console=fake_console(),
    )
    control.cursor_position = 1

    line = control._render_input_line()

    assert line.plain == "Name> abc"
    styles = [line.style]
    styles.extend(span.style for span in line.spans)
    assert any("reverse" in (style or "") for style in styles)


def test_block_caret_uses_reversed_space_at_end_of_line():
    control = Input(
        prompt="Name",
        default_value="abc",
        styles={"caret_mode": "block"},
        console=fake_console(),
    )
    control.cursor_position = len(control.value)

    line = control._render_input_line()

    assert line.plain.endswith(" ")
    styles = [line.style]
    styles.extend(span.style for span in line.spans)
    assert any("reverse" in (style or "") for style in styles)


def test_underline_caret_underlines_character_when_covering_text():
    control = Input(
        prompt="Name",
        default_value="abc",
        styles={"caret_mode": "underline", "caret_style": "yellow"},
        console=fake_console(),
    )
    control.cursor_position = 1

    line = control._render_input_line()

    assert line.plain == "Name> abc"
    styles = [line.style]
    styles.extend(span.style for span in line.spans)
    assert any("underline" in (style or "") for style in styles)
    assert not any("underline2" in (style or "") for style in styles)


def test_underline_caret_uses_underlined_space_at_end_of_line():
    control = Input(
        prompt="Name",
        default_value="abc",
        styles={"caret_mode": "double_underline"},
        console=fake_console(),
    )
    control.cursor_position = len(control.value)

    line = control._render_input_line()

    assert line.plain.endswith(" ")
    styles = [line.style]
    styles.extend(span.style for span in line.spans)
    assert any("underline2" in (style or "") for style in styles)


def test_double_underline_mode_underlines_character_when_covering_text():
    control = Input(
        prompt="Name",
        default_value="abc",
        styles={"caret_mode": "double_underline"},
        console=fake_console(),
    )
    control.cursor_position = 1

    line = control._render_input_line()

    styles = [line.style]
    styles.extend(span.style for span in line.spans)
    assert any("underline2" in (style or "") for style in styles)


def test_should_confirm_submits_pin_on_fourth_digit():
    control = Input(
        prompt="PIN",
        mask_text=True,
        max_length=4,
        should_confirm=lambda c: len(c.value) == 4,
        console=fake_console(),
    )

    assert control.run(reader=FakeReader(["1", "2", "3", "4"])) == "1234"


def test_should_confirm_still_runs_validators_and_on_confirm():
    seen = []
    control = Input(
        prompt="PIN",
        max_length=4,
        validators=lambda v: None if v.isdigit() else "Digits only",
        on_confirm=lambda v: seen.append(v) or v != "0000",
        should_confirm=lambda c: len(c.value) == 4,
        console=fake_console(),
    )

    # "12a4" fails validation; "0000" is refused by on_confirm; "1234" passes.
    keys = ["1", "2", "a", "4"] + ["BACKSPACE"] * 4 + ["0"] * 4 + ["BACKSPACE"] * 4 + ["1", "2", "3", "4"]
    assert control.run(reader=FakeReader(keys)) == "1234"
    assert seen == ["0000", "1234"]


def test_custom_mask_char_is_applied():
    control = Input(
        prompt="PIN",
        default_value="1234",
        mask_text=True,
        styles={"mask_char": "*"},
        console=fake_console(),
    )
    rendered = control._render_input_line()
    assert "****" in rendered.plain
    assert "••••" not in rendered.plain


def test_prompt_preserves_rich_markup():
    console = Console(file=StringIO(), force_terminal=True, color_system="standard", width=80)
    control = Input(prompt="[red]Danger[/red]", console=console)
    line = control._render_input_line()
    assert any("red" in str(span.style) for span in line.spans)


def test_invalid_markup_in_error_message_does_not_crash():
    control = Input(
        prompt="Pattern",
        validators=lambda v: "Unclosed [/] bracket" if not v else None,
        console=fake_console(),
    )
    assert control._confirm() is False
    # Rendering must succeed without raising MarkupError
    control.console.print(control._render())
    assert "Unclosed [/] bracket" in control.console.file.getvalue()
