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


def test_select_third_option_with_down_arrows():
    reader = FakeReader(["DOWN_ARROW", "DOWN_ARROW", "ENTER"])
    chooser = Chooser(choices=["a", "b", "c"], console=fake_console())

    result = chooser.run(reader=reader)

    assert result == ("c", 2)


def test_wrap_navigation_from_top_to_bottom():
    reader = FakeReader(["UP_ARROW", "ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"], wrap_navigation=True, console=fake_console()
    )

    result = chooser.run(reader=reader)

    assert result == ("c", 2)


def test_cancel_returns_none():
    reader = FakeReader(["ESC"])
    chooser = Chooser(choices=["a", "b"], console=fake_console())

    result = chooser.run(reader=reader)

    assert result == (None, None)


def test_on_change_hook_called_on_selection_change():
    change_count = [0]

    def on_change(control):
        change_count[0] += 1

    reader = FakeReader(["DOWN_ARROW", "DOWN_ARROW", "ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"],
        on_change=on_change,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    # on_change is called during init, adjust_to_filter, and for each navigation change
    # We just verify it was called at least once and result is correct
    assert change_count[0] > 0
    assert result == ("c", 2)


def test_before_and_after_run_hooks():
    events = []

    def before(control):
        events.append("before")

    def after(control):
        events.append(("after", control.result))

    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["a", "b"],
        before_run=before,
        after_run=after,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert events == ["before", ("after", ("a", 0))]
    assert result == ("a", 0)


def test_on_key_hook_intercepts_and_skips():
    intercepted_keys = []

    def on_key(key, control):
        intercepted_keys.append(key)
        # Return None to skip default processing
        if key == "x":
            return None
        return key

    reader = FakeReader(["x", "DOWN_ARROW", "ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"],
        on_key=on_key,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    # "x" was intercepted and skipped (didn't trigger any action)
    assert "x" in intercepted_keys
    assert intercepted_keys.count("DOWN_ARROW") == 1
    # Should stay on first item since DOWN_ARROW was only called once
    assert result == ("b", 1)


def test_should_confirm_hook_confirms_after_key():
    def on_c(control):
        return control.value[0] == "c"

    reader = FakeReader(["DOWN_ARROW", "DOWN_ARROW"])  # no ENTER needed
    chooser = Chooser(choices=["a", "b", "c"], should_confirm=on_c, console=fake_console())

    assert chooser.run(reader=reader) == ("c", 2)


def test_on_key_can_cancel_early_by_returning_cancel_key():
    reader = FakeReader(["q"])
    chooser = Chooser(
        choices=["a", "b"],
        on_key=lambda key, control: "ESC" if key == "q" else key,
        console=fake_console(),
    )

    assert chooser.run(reader=reader) == (None, None)


# ============================================================================
# Styles Tests
# ============================================================================


def test_chooser_uses_default_styles():
    """Test that Chooser applies default styles."""
    from get_rich.chooser.chooser_styles import _merge_styles

    chooser = Chooser(choices=["a", "b", "c"], console=fake_console())
    defaults = _merge_styles()

    # Verify all default style keys are present
    assert chooser.styles.selection_style == defaults.selection_style
    assert chooser.styles.selection_caret == defaults.selection_caret
    assert chooser.styles.header_style == defaults.header_style
    assert chooser.styles.footer_style == defaults.footer_style
    assert chooser.styles.border_style == defaults.border_style
    assert chooser.styles.body_style == defaults.body_style
    assert chooser.styles.show_border == defaults.show_border
    assert chooser.styles.error_mode == defaults.error_mode




def test_chooser_applies_custom_styles():
    """Test that Chooser applies custom style overrides."""
    custom_styles = {
        "selection_style": "bold red on white",
        "selection_caret": "→",
        "body_style": "blue",
    }

    chooser = Chooser(choices=["a", "b"], styles=custom_styles, console=fake_console())

    # Custom styles are applied
    assert chooser.styles.selection_style == "bold red on white"
    assert chooser.styles.selection_caret == "→"
    assert chooser.styles.body_style == "blue"

    # Default styles are still present for non-overridden keys
    from get_rich.chooser.chooser_styles import _merge_styles

    defaults = _merge_styles()
    assert chooser.styles.header_style == defaults.header_style


def test_chooser_partial_style_override():
    """Test that partial style updates merge with defaults."""
    partial_styles = {"selection_caret": "★"}

    chooser = Chooser(choices=["x"], styles=partial_styles, console=fake_console())

    # Custom style applied
    assert chooser.styles.selection_caret == "★"

    # All other styles still have defaults
    from get_rich.chooser.chooser_styles import _merge_styles

    defaults = _merge_styles()
    assert chooser.styles.selection_style == defaults.selection_style
    assert chooser.styles.header_style == defaults.header_style
    assert chooser.styles.footer_style == defaults.footer_style


# ============================================================================
# Messages Tests
# ============================================================================


def test_chooser_uses_default_messages():
    """Test that Chooser applies default messages."""
    from get_rich.chooser.chooser_messages import _merge_messages

    chooser = Chooser(choices=["a", "b", "c"], console=fake_console())
    defaults = _merge_messages()

    # Verify nav and confirm instructions are present
    assert chooser.messages.nav_instructions == defaults.nav_instructions
    assert chooser.messages.confirm_instructions == defaults.confirm_instructions


def test_chooser_applies_custom_messages():
    """Test that Chooser applies custom message overrides."""
    custom_messages = {
        "nav_instructions": "Use arrow keys to navigate",
    }

    chooser = Chooser(
        choices=["a", "b"], messages=custom_messages, console=fake_console()
    )

    assert chooser.messages.nav_instructions == "Use arrow keys to navigate"


# ============================================================================
# Edge Case and Output Verification Tests
# ============================================================================


def test_chooser_empty_choices_renders_gracefully():
    """Test that Chooser with no choices does not crash and renders output."""
    from rich.console import Console
    import re

    sio = StringIO()
    console = Console(file=sio, force_terminal=True, color_system=None, width=80)
    chooser = Chooser(choices=[], console=console)
    reader = FakeReader(["ENTER"])
    result = chooser.run(reader=reader)
    output = sio.getvalue()
    assert result == (None, None)
    assert "Navigate" in output  # Footer instructions still present
    assert re.search(r"\bNo choices\b|\bSelect\b|\bEnter\b", output)


def test_chooser_invalid_styles_and_messages():
    """Test that invalid style/message keys are used as-is (no type enforcement)."""
    bad_styles = {"not_a_style": 123, "selection_style": 42}
    bad_messages = {"not_a_message": 123, "nav_instructions": 42}
    chooser = Chooser(
        choices=["a"], styles=bad_styles, messages=bad_messages, console=fake_console()
    )
    # Should use the value as-is
    assert chooser.styles.selection_style == 42
    assert chooser.messages.nav_instructions == 42


def test_chooser_unicode_choices_and_messages():
    """Test that unicode/emoji in choices and messages are accepted and present in config."""
    custom_messages = {"nav_instructions": "Sélectionnez 🚀"}
    chooser = Chooser(
        choices=["😀", "🍕", "你好"], messages=custom_messages, console=fake_console()
    )
    reader = FakeReader(["DOWN_ARROW", "ENTER"])
    _ = chooser.run(reader=reader)
    # Check that the unicode is present in the config
    assert "🚀" in chooser.messages.nav_instructions
    assert "🍕" in [str(c.value) for c in chooser.all_choices]


def test_selected_value_parameter():
    """Test pre-selecting by value instead of index."""
    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["apple", "banana", "cherry"],
        selected_value="banana",
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("banana", 1)


def test_selected_value_case_insensitive():
    """Test that selected_value matching is case-insensitive."""
    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["Apple", "Banana", "Cherry"],
        selected_value="BANANA",
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("Banana", 1)


def test_page_down_navigation():
    """Test PAGE_DOWN key for fast navigation."""
    reader = FakeReader(["PAGE_DOWN", "ENTER"])
    choices = [f"Item {i}" for i in range(20)]
    chooser = Chooser(
        choices=choices,
        height=10,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    # Should jump down by visible count - 1
    assert result[0] is not None
    assert result[1] > 0  # Moved down from position 0


def test_page_up_navigation():
    """Test PAGE_UP key for fast navigation."""
    reader = FakeReader(["END", "PAGE_UP", "ENTER"])
    choices = [f"Item {i}" for i in range(20)]
    chooser = Chooser(
        choices=choices,
        height=10,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    # Should jump up by visible count - 1 from end
    assert result[0] is not None
    assert result[1] < len(choices) - 1  # Moved up from end


def test_filtering_with_text_input():
    """Test text filtering by typing characters."""
    reader = FakeReader(["b", "a", "ENTER"])
    chooser = Chooser(
        choices=["apple", "banana", "cherry", "blueberry"],
        enable_filtering=True,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    # Should filter to items containing "ba" and select first match
    assert result[0] in ["banana"]


def test_filtering_with_space():
    """Test that space key works in filtering."""
    reader = FakeReader(["f", "i", "l", "e", " ", "o", "ENTER"])
    chooser = Chooser(
        choices=["file one", "file two", "document"],
        enable_filtering=True,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    # Should filter to "file o" and match "file one"
    assert result[0] == "file one"


def test_filtering_backspace():
    """Test backspace in filtering."""
    reader = FakeReader(["x", "BACKSPACE", "a", "ENTER"])
    chooser = Chooser(
        choices=["apple", "banana", "cherry"],
        enable_filtering=True,
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    # Should type "x", delete it, then type "a" - matches apple
    assert result[0] == "apple"


def test_choice_equality_with_string():
    """Test Choice.__eq__ with string comparison."""
    choice = Chooser.Choice(0, "test")
    assert choice == "test"
    assert not (choice == "other")


def test_choice_equality_with_choice():
    """Test Choice.__eq__ with another Choice object."""
    from rich.text import Text

    choice1 = Chooser.Choice(0, Text("test"))
    choice2 = Chooser.Choice(1, Text("test"))
    choice3 = Chooser.Choice(0, Text("other"))

    assert choice1 == choice2  # Same value
    assert not (choice1 == choice3)  # Different value


def test_choice_equality_with_other_types():
    """Test Choice.__eq__ returns False for non-string/non-Choice types."""
    from rich.text import Text

    choice = Chooser.Choice(0, Text("test"))

    assert choice != 123
    assert choice is not None
    assert choice != ["test"]


def test_borderless_with_title():
    """Test borderless chooser with title."""
    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"],
        title_text="My Title",
        styles={"show_border": False},
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("a", 0)


def test_outside_top_header():
    """Test outside top header placement."""
    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"],
        header_text="Header Text",
        styles={"header_location": "outside_top"},
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("a", 0)


def test_outside_left_header():
    """Test outside left header placement."""
    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"],
        header_text="Left",
        styles={"header_location": "outside_left"},
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("a", 0)


def test_outside_right_header():
    """Test outside right header placement."""
    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"],
        header_text="Right",
        styles={"header_location": "outside_right"},
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("a", 0)


def test_inside_left_header():
    """Test inside left header placement."""
    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"],
        header_text="Inside Left",
        styles={"header_location": "inside_left"},
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("a", 0)


def test_inside_right_header():
    """Test inside right header placement."""
    reader = FakeReader(["ENTER"])
    chooser = Chooser(
        choices=["a", "b", "c"],
        header_text="Inside Right",
        styles={"header_location": "inside_right"},
        console=fake_console(),
    )

    result = chooser.run(reader=reader)

    assert result == ("a", 0)


def test_chooser_on_confirm_receives_value_index_and_control():
    calls = []

    def on_confirm(value, index, control):
        calls.append((value, index, control))
        return index == 1

    chooser = Chooser(choices=["a", "b"], on_confirm=on_confirm, console=fake_console())

    assert chooser.run(reader=FakeReader(["ENTER", "DOWN_ARROW", "ENTER"])) == ("b", 1)
    assert [c[:2] for c in calls] == [("a", 0), ("b", 1)]
    assert calls[0][2] is chooser


def test_chooser_on_confirm_message_shows_overlay_that_the_next_key_only_dismisses():
    def make():
        return Chooser(
            choices=["a", "b", "c"],
            on_confirm=lambda value: "Not a" if value == "a" else True,
            console=fake_console(),
        )

    chooser = make()
    chooser._prepare()
    assert chooser._confirm() is False
    assert chooser._error_message == "Not a"

    # The first DOWN_ARROW only dismisses the error; the second moves to "b".
    keys = ["ENTER", "DOWN_ARROW", "DOWN_ARROW", "ENTER"]
    assert make().run(reader=FakeReader(keys)) == ("b", 1)


def test_chooser_on_confirm_may_take_only_the_value():
    seen = []
    chooser = Chooser(
        choices=["a", "b"],
        on_confirm=lambda value: seen.append(value) or True,
        console=fake_console(),
    )

    chooser.run(reader=FakeReader(["ENTER"]))

    assert seen == ["a"]


def test_chooser_with_duplicate_labels_can_select_second_duplicate():
    chooser = Chooser(choices=["Apple", "Banana", "Apple"], console=fake_console())
    # Navigate down twice to reach the second "Apple" (index 2)
    result = chooser.run(reader=FakeReader(["DOWN_ARROW", "DOWN_ARROW", "ENTER"]))
    assert result == ("Apple", 2)


def test_chooser_and_multi_chooser_markers_fall_back_to_ascii_on_legacy_windows(monkeypatch):
    from get_rich import MultiChooser

    console = fake_console()
    monkeypatch.setattr(console, "legacy_windows", True)

    radio = Chooser(
        choices=["Red", "Green"], styles={"show_selection_markers": True}, console=console
    )
    radio._prepare()
    radio_out = "".join(
        seg.text for line in console.render_lines(radio._render()) for seg in line
    )
    assert "(*) Red" in radio_out
    assert "( ) Green" in radio_out

    multi = MultiChooser(choices=["Red", "Green"], selected_indices=[0], console=console)
    multi._prepare()
    multi_out = "".join(
        seg.text for line in console.render_lines(multi._render()) for seg in line
    )
    assert "[x] Red" in multi_out
    assert "[ ] Green" in multi_out
