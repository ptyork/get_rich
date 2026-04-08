from get_rich.text_buffer import TextBuffer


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
