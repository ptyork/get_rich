from io import StringIO

import pytest
from rich.console import Console

from get_rich import ShortcutChooser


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


def test_shortcut_chooser_auto_mode_select_by_number():
    """Test auto mode selection using 1-9, 0 shortcuts."""
    reader = FakeReader(["2", "ENTER"])
    chooser = ShortcutChooser(choices=["a", "b", "c"], console=fake_console())

    result = chooser.run(reader=reader)

    assert result == ("b", 1)


def test_shortcut_chooser_auto_mode_select_tenth_with_zero():
    """Test auto mode selection of 10th item with 0."""
    reader = FakeReader(["0", "ENTER"])
    choices = [str(i) for i in range(10)]
    chooser = ShortcutChooser(choices=choices, console=fake_console())

    result = chooser.run(reader=reader)

    assert result == ("9", 9)


def test_shortcut_chooser_custom_keys():
    """Test with custom shortcut keys."""
    reader = FakeReader(["x", "ENTER"])
    chooser = ShortcutChooser(
        choices=["apple", "banana", "cherry"],
        shortcut_keys=["a", "b", "c"],
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    # 'x' doesn't match any key, so it stays on first choice
    assert result == ("apple", 0)


def test_shortcut_chooser_custom_keys_match():
    """Test with custom shortcut keys that match."""
    reader = FakeReader(["b", "ENTER"])
    chooser = ShortcutChooser(
        choices=["apple", "banana", "cherry"],
        shortcut_keys=["a", "b", "c"],
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("banana", 1)


def test_shortcut_chooser_with_arrow_navigation():
    """Test that arrow keys still work alongside shortcuts."""
    reader = FakeReader(["DOWN_ARROW", "2", "ENTER"])
    chooser = ShortcutChooser(choices=["a", "b", "c"], console=fake_console())

    result = chooser.run(reader=reader)

    # DOWN_ARROW moves to b, then 2 selects b
    assert result == ("b", 1)


def test_shortcut_chooser_too_few_keys_non_strict():
    """Test that too few keys don't raise in non-strict mode."""
    # With 3 choices but only 2 shortcut keys, should use available keys
    chooser = ShortcutChooser(
        choices=["a", "b", "c"],
        shortcut_keys=["x", "y"],
        strict_mode=False,
        console=fake_console(),
    )

    # Should not raise
    assert len(chooser.shortcut_keys) == 2
    assert chooser.shortcut_key_to_index == {"x": 0, "y": 1}


def test_shortcut_chooser_too_many_keys_non_strict():
    """Test that too many keys are ignored in non-strict mode."""
    # With 2 choices but 4 shortcut keys, should use only 2
    chooser = ShortcutChooser(
        choices=["a", "b"],
        shortcut_keys=["a", "b", "c", "d"],
        strict_mode=False,
        console=fake_console(),
    )

    # Should not raise
    assert len(chooser.shortcut_keys) == 2
    assert chooser.shortcut_key_to_index == {"a": 0, "b": 1}


def test_shortcut_chooser_duplicate_keys_non_strict():
    """Test that duplicate keys are tolerated in non-strict mode."""
    # Non-strict: later duplicates overwrite earlier ones
    chooser = ShortcutChooser(
        choices=["a", "b", "c"],
        shortcut_keys=["x", "x", "y"],
        strict_mode=False,
        console=fake_console(),
    )

    # Should not raise
    assert chooser.shortcut_key_to_index["x"] == 1  # Overwritten by second "x"
    assert chooser.shortcut_key_to_index["y"] == 2


def test_shortcut_chooser_too_few_keys_strict():
    """Test that too few keys raise in strict mode."""
    with pytest.raises(ValueError, match="Must have exactly .* unique shortcut keys"):
        ShortcutChooser(
            choices=["a", "b", "c"],
            shortcut_keys=["x", "y"],
            strict_mode=True,
            console=fake_console(),
        )


def test_shortcut_chooser_too_many_keys_strict():
    """Test that too many keys raise in strict mode."""
    with pytest.raises(ValueError, match="Must have exactly .* unique shortcut keys"):
        ShortcutChooser(
            choices=["a", "b"],
            shortcut_keys=["a", "b", "c", "d"],
            strict_mode=True,
            console=fake_console(),
        )


def test_shortcut_chooser_duplicate_keys_strict():
    """Test that duplicate keys raise in strict mode."""
    with pytest.raises(ValueError, match="Must have exactly .* unique shortcut keys"):
        ShortcutChooser(
            choices=["a", "b", "c"],
            shortcut_keys=["x", "x", "y"],
            strict_mode=True,
            console=fake_console(),
        )


# ============================================================================
# Styles Tests for ShortcutChooser
# ============================================================================


def test_shortcut_chooser_uses_default_styles():
    """Test that ShortcutChooser applies default styles including shortcut-specific ones."""
    from get_rich.chooser.chooser_styles import _merge_styles

    chooser = ShortcutChooser(choices=["a", "b", "c"], console=fake_console())
    defaults = _merge_styles()

    # Verify shortcut-specific style is present
    assert chooser.styles.shortcut_prefix_style == defaults.shortcut_prefix_style
    assert chooser.styles.selection_style == defaults.selection_style


def test_shortcut_chooser_applies_custom_styles():
    """Test that ShortcutChooser applies custom style overrides."""
    custom_styles = {
        "shortcut_prefix_style": "bold magenta",
        "selection_style": "bold cyan on black",
    }

    chooser = ShortcutChooser(
        choices=["a", "b"], styles=custom_styles, console=fake_console()
    )

    # Custom styles are applied
    assert chooser.styles.shortcut_prefix_style == "bold magenta"
    assert chooser.styles.selection_style == "bold cyan on black"

    # Default styles still present for non-overridden keys
    from get_rich.chooser.chooser_styles import _merge_styles

    defaults = _merge_styles()
    assert chooser.styles.header_style == defaults.header_style


# ============================================================================
# Messages Tests for ShortcutChooser
# ============================================================================


def test_shortcut_chooser_style_and_message_together():
    """Test that custom styles and messages work together."""
    custom_styles = {
        "shortcut_prefix_style": "bold yellow",
    }
    custom_messages = {
        "nav_instructions": "Use keyboard to select",
    }

    chooser = ShortcutChooser(
        choices=["a", "b", "c"],
        styles=custom_styles,
        messages=custom_messages,
        console=fake_console(),
    )

    # Both custom styles and messages are applied
    assert chooser.styles.shortcut_prefix_style == "bold yellow"
    assert chooser.messages.nav_instructions == "Use keyboard to select"


# ============================================================================
# Edge Case and Output Verification Tests for ShortcutChooser
# ============================================================================


def test_shortcut_chooser_empty_choices_renders_gracefully():
    from rich.console import Console

    sio = StringIO()
    console = Console(file=sio, force_terminal=True, color_system=None, width=80)
    chooser = ShortcutChooser(choices=[], console=console)
    reader = FakeReader(["ENTER"])
    result = chooser.run(reader=reader)
    output = sio.getvalue()
    assert result == (None, None)
    assert "Navigate" in chooser.messages.nav_instructions
    # Footer now uses nav_instructions which includes "Navigate"
    assert "Navigate" in output


# Trivial tests (validation of invalid config) and redundant hook tests are skipped
# in favor of focusing on ShortcutChooser-specific behavior and shortcut functionality


def test_shortcut_chooser_on_confirm_with_no_confirm():
    calls = []

    def on_confirm(value, index):
        calls.append((value, index))
        return value == "c"

    chooser = ShortcutChooser(
        choices=["a", "b", "c"],
        no_confirm=True,
        on_confirm=on_confirm,
        console=fake_console(),
    )

    assert chooser.run(reader=FakeReader(["2", "3"])) == ("c", 2)
    assert calls == [("b", 1), ("c", 2)]


def test_shortcut_chooser_auto_mode_caps_shortcuts_at_ten_choices():
    choices = [f"Item {i}" for i in range(12)]
    chooser = ShortcutChooser(choices=choices, no_confirm=True, console=fake_console())

    # Pressing "1" must select Item 0, not Item 10
    assert chooser.shortcut_key_to_index["1"] == 0
    assert chooser.shortcut_key_to_index["0"] == 9
    assert chooser.all_choices[10].shortcut_key is None
    assert chooser.all_choices[11].shortcut_key is None
    assert chooser.run(reader=FakeReader(["1"])) == ("Item 0", 0)
