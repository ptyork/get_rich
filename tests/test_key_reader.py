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


def test_windows_key_reader_read_key_handles_extended_fkeys_accent_and_surrogates(monkeypatch):
    import get_rich.key_reader as kr

    class FakeMsvcrt:
        def __init__(self, chars: list[str]) -> None:
            self._chars = list(chars)

        def kbhit(self) -> bool:
            return bool(self._chars)

        def getwch(self) -> str:
            return self._chars.pop(0)

    def read_sequence(chars: list[str]) -> list[str]:
        fake = FakeMsvcrt(chars)
        monkeypatch.setattr(kr, "msvcrt", fake, raising=False)
        reader = _WindowsKeyReader()
        out = []
        while fake._chars:
            out.append(reader.read_key())
        return out

    assert read_sequence(["\r", "\n", "\x1b", "\x08", "\x7f", "\t", " ", "\x03"]) == [
        "ENTER",
        "CTRL_J",
        "ESC",
        "BACKSPACE",
        "BACKSPACE",
        "TAB",
        "SPACE",
        "CTRL_C",
    ]
    assert read_sequence(["\xe0", "H", "\xe0", "P", "\x00", "\x0f"]) == [
        "UP_ARROW",
        "DOWN_ARROW",
        "SHIFT_TAB",
    ]
    # F1..F12
    assert read_sequence(["\x00", ";", "\x00", "D", "\xe0", "\x85", "\xe0", "\x86"]) == [
        "F1",
        "F10",
        "F11",
        "F12",
    ]
    # Literal 'à' (\xe0) with no queued scan code does NOT hang or swallow next key
    assert read_sequence(["\xe0"]) == ["à"]
    # Standalone NUL without scan code returns ""
    assert read_sequence(["\x00"]) == [""]
    # UTF-16 surrogate pair for 😀 (U+1F600)
    assert read_sequence(["\ud83d", "\ude00"]) == ["😀"]
    # Lone surrogate does not leak invalid surrogates
    assert read_sequence(["\ud83d"]) == [""]
    assert read_sequence(["\ude00"]) == [""]


def test_posix_key_reader_utf8_escape_burst_paste_and_eof():
    import os
    import sys
    import pytest

    if sys.platform == "win32":
        pytest.skip("POSIX pipe select test only runs on POSIX")

    r_fd, w_fd = os.pipe()
    try:
        reader = _PosixKeyReader.__new__(_PosixKeyReader)
        reader.fd = r_fd
        reader.esc_timeout = 0.02

        # Multi-byte UTF-8: 2-byte, 3-byte, 4-byte
        os.write(w_fd, "é€😀".encode("utf-8"))
        assert reader.read_key() == "é"
        assert reader.read_key() == "€"
        assert reader.read_key() == "😀"

        # Rapid sequential escape sequences + Enter in a single write
        os.write(w_fd, b"\x1b[B\x1b[B\r")
        assert reader.read_key() == "DOWN_ARROW"
        assert reader.read_key() == "DOWN_ARROW"
        assert reader.read_key() == "ENTER"

        # SS3 + CSI + Shift-Tab back-to-back
        os.write(w_fd, b"\x1bOP\x1b[1;5A\x1b[Z")
        assert reader.read_key() == "F1"
        assert reader.read_key() == "CTRL_UP_ARROW"
        assert reader.read_key() == "SHIFT_TAB"

        # Bracketed paste preserves trailing keystrokes and normalizes CRLF
        os.write(w_fd, b"\x1b[200~hello\r\nworld\x1b[201~\r")
        assert reader.read_key() == "hello\nworld"
        assert reader.read_key() == "ENTER"

        # Standalone ESC
        os.write(w_fd, b"\x1b")
        assert reader.read_key() == "ESC"

        # Closing write end produces EOFError (no infinite busy loop)
        os.close(w_fd)
        w_fd = -1
        with pytest.raises(EOFError):
            reader.read_key()
    finally:
        os.close(r_fd)
        if w_fd != -1:
            os.close(w_fd)
