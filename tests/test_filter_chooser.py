from io import StringIO

from rich.console import Console

from get_rich import Chooser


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
            raise AssertionError("Reader exhausted before chooser exited")
        return self._keys.pop(0)


def fake_console() -> Console:
    return Console(file=StringIO(), force_terminal=True, color_system=None, width=80)


def test_filtering_limits_choices_before_select():
    reader = FakeReader(["b", "ENTER"])
    chooser = Chooser(
        choices=["apple", "banana", "cherry"],
        enable_filtering=True,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("banana", 1)


def test_filter_remove_all_choices_before_select():
    reader = FakeReader(["z", "ENTER"])
    chooser = Chooser(
        choices=["apple", "banana", "cherry"],
        enable_filtering=True,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == (None, None)


# ============================================================================
# Styles Tests for filtered Chooser
# ============================================================================
# Note: Basic navigation and hook tests are covered in test_chooser.py
# These tests focus on filtering-related functionality.


def test_filter_chooser_uses_default_styles():
    """Test filtered Chooser applies default styles including filter-specific ones."""
    from get_rich.chooser_styles import _merge_styles

    chooser = Chooser(
        choices=["apple", "banana", "cherry"],
        enable_filtering=True,
        console=fake_console(),
    )
    defaults = _merge_styles()

    # Verify all default style keys are present
    assert chooser.styles.filter_input.input_style == defaults.filter_input.input_style
    assert chooser.styles.filter_input.caret_style == defaults.filter_input.caret_style
    assert chooser.styles.filter_input.caret_mode == defaults.filter_input.caret_mode
    assert chooser.styles.selection_style == defaults.selection_style


def test_filter_chooser_applies_custom_styles():
    """Test that Chooser applies custom filter style overrides."""
    custom_styles = {
        "filter_input": {
            "input_style": "bold yellow",
            "caret_style": "bold bright_white",
            "caret_mode": "double_underline",
        },
        "selection_caret": "❯",
    }

    chooser = Chooser(
        choices=["apple", "banana"],
        enable_filtering=True,
        styles=custom_styles,
        console=fake_console(),
    )

    # Custom styles are applied
    assert chooser.styles.filter_input.input_style == "bold yellow"
    assert chooser.styles.filter_input.caret_style == "bold bright_white"
    assert chooser.styles.filter_input.caret_mode == "double_underline"
    assert chooser.styles.selection_caret == "❯"

    # Default styles still present for non-overridden keys
    from get_rich.chooser_styles import _merge_styles

    defaults = _merge_styles()
    assert chooser.styles.header_style == defaults.header_style


def test_filter_caret_settings_moved_to_styles():
    """Test that filter caret settings are stored in styles, not as init params."""
    from get_rich.chooser_styles import _merge_styles

    chooser = Chooser(choices=["a", "b"], enable_filtering=True, console=fake_console())

    # filter caret settings should be in styles
    assert "filter_input" in dir(chooser.styles)
    assert chooser.styles.filter_input.input_style == _merge_styles().filter_input.input_style
    assert chooser.styles.filter_input.caret_style == _merge_styles().filter_input.caret_style
    assert chooser.styles.filter_input.caret_mode == _merge_styles().filter_input.caret_mode

    # Should not be an instance attribute
    assert not hasattr(chooser, "filter_input")


def test_filter_buffer_supports_mid_string_editing():
    reader = FakeReader(["a", "b", "c", "LEFT_ARROW", "DELETE", "ENTER"])
    chooser = Chooser(
        choices=["ab", "ac", "abc"],
        enable_filtering=True,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert chooser.filter_text == "ab"
    assert result == ("abc", 2)


# ============================================================================
# Messages Tests for filtered Chooser
# ============================================================================


def test_filter_chooser_uses_default_messages():
    """Test that filtered Chooser applies default messages."""
    from get_rich.chooser_messages import _merge_messages

    chooser = Chooser(
        choices=["apple", "banana"], enable_filtering=True, console=fake_console()
    )
    defaults = _merge_messages()

    # Verify filter-specific messages are present
    assert chooser.messages.filter_label == defaults.filter_label
    assert chooser.messages.nav_instructions == defaults.nav_instructions
    assert chooser.messages.footer_separator == defaults.footer_separator


def test_filter_chooser_applies_custom_messages():
    """Test that filtered Chooser applies custom message overrides."""
    custom_messages = {
        "filter_label": "Search: ",
        "nav_instructions": "Navigate with arrow keys",
    }

    chooser = Chooser(
        choices=["apple", "banana"],
        enable_filtering=True,
        messages=custom_messages,
        console=fake_console(),
    )

    assert chooser.messages.filter_label == "Search: "
    assert chooser.messages.nav_instructions == "Navigate with arrow keys"


def test_filter_label_moved_to_messages():
    """Test that filter_label is stored in messages, not as an init parameter."""
    from get_rich.chooser_messages import _merge_messages

    chooser = Chooser(choices=["a", "b"], enable_filtering=True, console=fake_console())

    # filter_label should be in messages
    assert "filter_label" in dir(chooser.messages)
    assert chooser.messages.filter_label == _merge_messages().filter_label

    # Should not be an instance attribute (like self.filter_label)
    assert not hasattr(chooser, "filter_label")


def test_filter_label_customization():
    """Test that filter_label can be customized in messages."""
    custom_messages = {
        "filter_label": "Buscar: ",  # Spanish
    }

    chooser = Chooser(
        choices=["a", "b", "c"],
        enable_filtering=True,
        messages=custom_messages,
        console=fake_console(),
    )

    # Custom filter label is applied
    assert chooser.messages.filter_label == "Buscar: "


def test_filter_chooser_partial_message_override():
    """Test that partial message updates merge with defaults."""
    partial_messages = {
        "filter_label": "Search for: ",
    }

    chooser = Chooser(
        choices=["a"],
        enable_filtering=True,
        messages=partial_messages,
        console=fake_console(),
    )

    # Custom message applied
    assert chooser.messages.filter_label == "Search for: "

    # Other messages still have defaults
    from get_rich.chooser_messages import _merge_messages

    defaults = _merge_messages()
    assert chooser.messages.nav_instructions == defaults.nav_instructions



# ============================================================================
# Edge Case and Output Verification Tests for filtered Chooser
# ============================================================================


def test_filter_chooser_empty_choices_renders_gracefully():
    from rich.console import Console
    import re

    sio = StringIO()
    console = Console(file=sio, force_terminal=True, color_system=None, width=80)
    chooser = Chooser(choices=[], enable_filtering=True, console=console)
    reader = FakeReader(["ENTER"])
    result = chooser.run(reader=reader)
    output = sio.getvalue()
    assert result == (None, None)
    assert "Navigate" in output
    assert re.search(r"\bFilter\b|\bEnter\b", output)


def test_filter_chooser_single_choice_select():
    """Test that filtered Chooser with one choice can be selected and nav instructions are present in config."""
    console = Console(file=StringIO(), force_terminal=True, color_system=None, width=80)
    chooser = Chooser(choices=["one"], enable_filtering=True, console=console)
    reader = FakeReader(["ENTER"])
    result = chooser.run(reader=reader)
    assert result == ("one", 0)
    assert "Navigate" in chooser.messages.nav_instructions
