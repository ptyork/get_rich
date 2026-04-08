from get_rich.key_reader import _PosixKeyReader, _WindowsKeyReader
from get_rich.text_buffer import NON_TEXT_KEYS


def test_decode_control_char_newline_maps_to_ctrl_j():
    reader = _PosixKeyReader.__new__(_PosixKeyReader)

    key = reader._decode_control_char_key("\n")

    assert key == "CTRL_J"


def test_decode_control_char_ctrl_a_maps_to_ctrl_a_token():
    reader = _PosixKeyReader.__new__(_PosixKeyReader)

    key = reader._decode_control_char_key("\x01")

    assert key == "CTRL_A"


def test_decode_control_char_tab():
    reader = _PosixKeyReader.__new__(_PosixKeyReader)

    key = reader._decode_control_char_key("\t")

    assert key == "TAB"


def test_tab_and_shift_tab_are_non_text_keys():
    assert "TAB" in NON_TEXT_KEYS
    assert "SHIFT_TAB" in NON_TEXT_KEYS


def test_decode_control_char_backspace_del():
    reader = _PosixKeyReader.__new__(_PosixKeyReader)

    assert reader._decode_control_char_key("\x7f") == "BACKSPACE"
    assert reader._decode_control_char_key("\x08") == "BACKSPACE"


# _parse_ctrl_escape_sequence tests
def test_parse_ctrl_arrow_sequence():
    reader = _PosixKeyReader.__new__(_PosixKeyReader)

    assert reader._parse_ctrl_escape_sequence(b"[1;5A") == "CTRL_UP_ARROW"
    assert reader._parse_ctrl_escape_sequence(b"[1;5B") == "CTRL_DOWN_ARROW"
    assert reader._parse_ctrl_escape_sequence(b"[1;5C") == "CTRL_RIGHT_ARROW"
    assert reader._parse_ctrl_escape_sequence(b"[1;5D") == "CTRL_LEFT_ARROW"


def test_parse_ctrl_home_end_sequence():
    reader = _PosixKeyReader.__new__(_PosixKeyReader)

    assert reader._parse_ctrl_escape_sequence(b"[1;5H") == "CTRL_HOME"
    assert reader._parse_ctrl_escape_sequence(b"[1;5F") == "CTRL_END"


def test_parse_ctrl_tilde_nav_sequence():
    reader = _PosixKeyReader.__new__(_PosixKeyReader)

    assert reader._parse_ctrl_escape_sequence(b"[5;5~") == "CTRL_PAGE_UP"
    assert reader._parse_ctrl_escape_sequence(b"[6;5~") == "CTRL_PAGE_DOWN"
    assert reader._parse_ctrl_escape_sequence(b"[3;5~") == "CTRL_DELETE"
    assert reader._parse_ctrl_escape_sequence(b"[1;5~") == "CTRL_HOME"
    assert reader._parse_ctrl_escape_sequence(b"[4;5~") == "CTRL_END"


def test_parse_non_ctrl_modifier_ignored():
    reader = _PosixKeyReader.__new__(_PosixKeyReader)

    # Shift modifier (;2) should return empty string
    assert reader._parse_ctrl_escape_sequence(b"[1;2A") == ""
    # Alt modifier (;3)
    assert reader._parse_ctrl_escape_sequence(b"[1;3A") == ""
    # Shift+tilde
    assert reader._parse_ctrl_escape_sequence(b"[5;2~") == ""


def test_windows_key_map_includes_shift_tab():
    assert _WindowsKeyReader.KEY_MAP["\x0f"] == "SHIFT_TAB"
