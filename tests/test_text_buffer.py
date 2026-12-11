from rich.text import Text

from get_rich.text_buffer import TextBuffer, TextBufferStyle


def test_single_line_value_setter_normalizes_newline_variants_to_spaces():
    buffer = TextBuffer(multiline=False)

    buffer.value = "alpha\nbeta\rgamma\r\ndelta"

    assert buffer.value == "alpha beta gamma delta"


def test_single_line_insert_text_normalizes_newline_variants_to_spaces():
    buffer = TextBuffer("start", multiline=False)

    buffer.insert_text("\nmid\r\nend\r")

    assert buffer.value == "start mid end "


def test_multiline_value_setter_preserves_newlines():
    buffer = TextBuffer(multiline=True)

    buffer.value = "line1\nline2"

    assert buffer.value == "line1\nline2"


def test_single_line_handle_key_accepts_text_chunk():
    buffer = TextBuffer("ab", multiline=False)

    consumed = buffer.handle_key("cd")

    assert consumed is True
    assert buffer.value == "abcd"


def test_single_line_handle_key_text_chunk_normalizes_newlines_to_spaces():
    buffer = TextBuffer("start", multiline=False)

    consumed = buffer.handle_key("\nmid\r\nend")

    assert consumed is True
    assert buffer.value == "start mid end"


def test_multiline_handle_key_accepts_text_chunk_with_newlines():
    buffer = TextBuffer("start", multiline=True)

    consumed = buffer.handle_key("\nnext")

    assert consumed is True
    assert buffer.value == "start\nnext"


def test_handle_key_does_not_consume_non_text_token_chunk():
    buffer = TextBuffer("x", multiline=False)

    consumed = buffer.handle_key("F1")

    assert consumed is False
    assert buffer.value == "x"


def test_handle_key_does_not_consume_modifier_combo_token_chunk():
    buffer = TextBuffer("x", multiline=False)

    consumed = buffer.handle_key("SHIFT_ENTER")

    assert consumed is False
    assert buffer.value == "x"


def test_handle_key_does_not_consume_modifier_letter_token_chunk():
    buffer = TextBuffer("x", multiline=False)

    consumed = buffer.handle_key("CTRL_A")

    assert consumed is False
    assert buffer.value == "x"


def test_single_line_max_length_blocks_extra_input():
    buffer = TextBuffer("abc", multiline=False, max_length=5)

    buffer.insert_text("def")

    assert buffer.value == "abcde"


def test_single_line_render_shows_right_indicator_when_text_offscreen():
    buffer = TextBuffer("abcdefghij", multiline=False)
    buffer.move_home()

    rendered = buffer.render(content_width=6)

    assert rendered.plain.endswith(">")


def test_single_line_right_move_scrolls_and_shows_left_and_right_indicators():
    buffer = TextBuffer("abcdefghij", multiline=False)
    buffer.move_home()
    for _ in range(7):
        buffer.move_right()

    rendered = buffer.render(content_width=6)

    assert "<" in rendered.plain
    assert ">" in rendered.plain


def test_single_line_home_key_scrolls_back_to_start():
    buffer = TextBuffer("abcdefghij", multiline=False)
    for _ in range(7):
        buffer.move_right()
    _ = buffer.render(content_width=6)

    buffer.move_home()
    rendered = buffer.render(content_width=6)

    assert "<" not in rendered.plain


def test_single_line_end_key_scrolls_to_end():
    buffer = TextBuffer("abcdefghij", multiline=False)

    buffer.move_end()
    rendered = buffer.render(content_width=6)

    assert "<" in rendered.plain


def test_multiline_cursor_position_round_trip_and_line_length():
    buffer = TextBuffer("abc\ndefg\nxyz", multiline=True)

    buffer.cursor_row = 1
    buffer.cursor_col = 2
    assert buffer.cursor_position == 6
    assert buffer.line_length(1) == 4

    buffer.cursor_position = 4
    assert (buffer.cursor_row, buffer.cursor_col) == (1, 0)


def test_cursor_position_clamps_to_end_when_past_multiline_length():
    buffer = TextBuffer("a\nb", multiline=True)

    buffer.cursor_position = 999

    assert (buffer.cursor_row, buffer.cursor_col) == (1, 1)


def test_insert_newline_respects_max_lines_limit():
    buffer = TextBuffer("a\nb", multiline=True, max_lines=2)
    buffer.cursor_row = 1
    buffer.cursor_col = 1

    buffer.insert_newline()

    assert buffer.value == "a\nb"


def test_multiline_backspace_merges_with_previous_line_at_column_zero():
    buffer = TextBuffer("abc\ndef", multiline=True)
    buffer.cursor_row = 1
    buffer.cursor_col = 0

    buffer.backspace()

    assert buffer.value == "abcdef"
    assert (buffer.cursor_row, buffer.cursor_col) == (0, 3)


def test_multiline_delete_merges_with_next_line_at_end_of_line():
    buffer = TextBuffer("abc\ndef", multiline=True)
    buffer.cursor_row = 0
    buffer.cursor_col = 3

    buffer.delete()

    assert buffer.value == "abcdef"


def test_multiline_left_and_right_cross_line_boundaries():
    buffer = TextBuffer("ab\ncd", multiline=True)

    buffer.cursor_row = 1
    buffer.cursor_col = 0
    buffer.move_left()
    assert (buffer.cursor_row, buffer.cursor_col) == (0, 2)

    buffer.move_right()
    assert (buffer.cursor_row, buffer.cursor_col) == (1, 0)


def test_multiline_up_down_and_handle_key_navigation_paths():
    buffer = TextBuffer("ab\ncd\nef", multiline=True)
    buffer.cursor_row = 1
    buffer.cursor_col = 2

    buffer.move_up()
    assert (buffer.cursor_row, buffer.cursor_col) == (0, 2)

    consumed_down = buffer.handle_key("DOWN_ARROW")
    assert consumed_down is True
    assert (buffer.cursor_row, buffer.cursor_col) == (1, 2)

    consumed_up = buffer.handle_key("UP_ARROW")
    assert consumed_up is True
    assert (buffer.cursor_row, buffer.cursor_col) == (0, 2)


def test_modifier_combo_second_pass_detects_arrow_base_key():
    buffer = TextBuffer(multiline=False)

    assert buffer._is_modifier_combo_key("CTRL_UP_ARROW") is True


def test_render_prefix_string_and_viewport_without_caret_truncates():
    buffer = TextBuffer("abcdefghij", multiline=False)

    rendered = buffer.render(prefix="[bold]P:[/bold]", show_caret=False, content_width=6)

    assert rendered.plain.startswith("P:")
    assert rendered.plain.endswith(">")


def test_viewport_render_with_invalid_caret_mode_and_underline_branches():
    buffer = TextBuffer("abcdefghij", multiline=False)
    buffer.cursor_col = 4

    rendered_invalid = buffer._render_line_with_viewport(
        "abcdefghij",
        cursor_col=4,
        show_caret=True,
        styles=TextBufferStyle(caret_mode="unknown"),
        width=6,
    )
    assert "reverse" in " ".join((span.style or "") for span in rendered_invalid.spans)

    rendered_underline = buffer._render_line_with_viewport(
        "abcdefghij",
        cursor_col=4,
        show_caret=True,
        styles=TextBufferStyle(caret_mode="underline", caret_style="yellow"),
        width=6,
    )
    assert "underline" in " ".join((span.style or "") for span in rendered_underline.spans)


def test_viewport_indicators_do_not_blink():
    buffer = TextBuffer("abcdefghij", multiline=False)
    buffer.cursor_col = 7

    rendered = buffer._render_line_with_viewport(
        "abcdefghij",
        cursor_col=7,
        show_caret=True,
        styles=TextBufferStyle(input_style="white blink", caret_style="yellow blink"),
        width=6,
    )

    indicator_styles = [
        span.style or ""
        for span in rendered.spans
        if rendered.plain[span.start:span.end] in {"<", ">"}
    ]
    assert indicator_styles
    assert all("blink" not in style for style in indicator_styles)


def test_private_helpers_cover_zero_width_and_cursor_outside_segment_paths():
    buffer = TextBuffer("abc", multiline=False)

    buffer._scroll_col = 3
    buffer._ensure_cursor_visible(0, visible_text_length=3)
    assert buffer._scroll_col == 0

    rendered = buffer._render_line_with_viewport(
        "abc",
        cursor_col=99,
        show_caret=True,
        styles=TextBufferStyle(),
        width=3,
        prefix=Text("X"),
    )
    assert rendered.plain.startswith("X")


def test_render_line_invalid_caret_mode_falls_back_to_block():
    buffer = TextBuffer("abc", multiline=False)

    rendered = buffer._render_line(
        "abc",
        cursor_col=1,
        show_caret=True,
        styles=TextBufferStyle(caret_mode="nonsense"),
    )

    assert "reverse" in " ".join((span.style or "") for span in rendered.spans)


def test_max_length_limits_the_whole_multiline_value():
    buffer = TextBuffer("", multiline=True, max_length=8)
    buffer.insert_text("abcd")
    buffer.insert_newline()
    buffer.insert_text("efghij")

    assert buffer.value == "abcd\nefg"  # 8 characters, the line break included
    buffer.insert_newline()
    assert buffer.value == "abcd\nefg"


def test_multiline_normalizes_crlf_and_cr():
    buffer = TextBuffer("first\r\nsecond\rthird", multiline=True)
    assert buffer.value == "first\nsecond\nthird"
    assert buffer.lines == ("first", "second", "third")

    buffer.insert_text("\r\nfourth")
    assert buffer.value == "first\nsecond\nthird\nfourth"


def test_paste_sanitizes_control_characters():
    buffer = TextBuffer(multiline=True)
    assert buffer.handle_key("hi\x1b[31m\x07\nworld") is True
    assert buffer.value == "hi[31m\nworld"


def test_multiline_max_length_with_crlf_paste():
    buffer = TextBuffer(multiline=True, max_length=7)
    buffer.insert_text("abc\r\ndefgh")
    assert buffer.value == "abc\ndef"
