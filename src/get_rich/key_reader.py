from __future__ import annotations

from types import TracebackType
from typing import Any, Protocol, runtime_checkable
import os
import re
import sys

IS_WINDOWS = sys.platform == "win32"

if IS_WINDOWS:
    import msvcrt
else:  # POSIX
    import select
    import termios
    import tty


@runtime_checkable
class KeyReader(Protocol):
    """Protocol for objects that yield individual key events."""

    def __enter__(self) -> "KeyReader": ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> bool | None: ...

    def read_key(self) -> str:
        """Return the next key event as a normalized token or printable text.

        In addition to returning a case-sensitive stream of printable keyboard
        characters, implementations normalize the following non-printable keys
        and key combinations to canonical string tokens:

        - ENTER
        - TAB
        - SHIFT_TAB
        - ESC
        - BACKSPACE
        - SPACE
        - UP_ARROW
        - DOWN_ARROW
        - LEFT_ARROW
        - RIGHT_ARROW
        - HOME
        - END
        - PAGE_UP
        - PAGE_DOWN
        - INSERT
        - DELETE
        - F1 to F12
        - CTRL_A to CTRL_Z
        - CTRL_UP_ARROW
        - CTRL_DOWN_ARROW
        - CTRL_LEFT_ARROW
        - CTRL_RIGHT_ARROW
        - CTRL_HOME
        - CTRL_END
        - CTRL_PAGE_UP
        - CTRL_PAGE_DOWN
        - CTRL_DELETE

        Unsupported or unknown escape sequences are returned as an empty string.
        """
        ...


class _WindowsKeyReader:
    """Windows console keyboard reader using msvcrt."""

    # Extended scan code table — second byte after \x00 or \xe0 prefix.
    KEY_MAP = {
        "\x0f": "SHIFT_TAB",
        # Arrows
        "H": "UP_ARROW",
        "P": "DOWN_ARROW",
        "M": "RIGHT_ARROW",
        "K": "LEFT_ARROW",
        # Navigation
        "G": "HOME",
        "O": "END",
        "I": "PAGE_UP",
        "Q": "PAGE_DOWN",
        "R": "INSERT",
        "S": "DELETE",
        # Ctrl+navigation (best-effort — distinct scan codes on Windows)
        "\x8d": "CTRL_UP_ARROW",
        "\x91": "CTRL_DOWN_ARROW",
        "\x74": "CTRL_RIGHT_ARROW",
        "\x73": "CTRL_LEFT_ARROW",
        "\x77": "CTRL_HOME",
        "\x75": "CTRL_END",
        "\x84": "CTRL_PAGE_UP",
        "\x76": "CTRL_PAGE_DOWN",
        "\x93": "CTRL_DELETE",
    }

    def __enter__(self) -> "_WindowsKeyReader":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    def read_key(self) -> str:
        ch: str = msvcrt.getwch()  # type: ignore[attr-defined,unused-ignore]
        if ch == "\r":
            return "ENTER"
        if ch == "\n":
            # Ctrl+J (\x0a). Windows Terminal also sends this for Ctrl+Enter.
            return "CTRL_J"
        if ch == "\x1b":
            return "ESC"
        if ch in ("\x08", "\x7f"):
            return "BACKSPACE"
        if ch == "\t":
            return "TAB"
        if ch == " ":
            return "SPACE"
        if ch in ("\x00", "\xe0"):
            code = msvcrt.getwch()  # type: ignore[attr-defined,unused-ignore]
            return self.KEY_MAP.get(code, "")
        if len(ch) == 1:
            code = ord(ch)
            if 1 <= code <= 26:
                return f"CTRL_{chr(code + 64)}"
        return ch


class _PosixKeyReader:
    """POSIX terminal keyboard reader using termios/tty."""

    _ESC_MAP = {
        b"[A": "UP_ARROW",
        b"[B": "DOWN_ARROW",
        b"[C": "RIGHT_ARROW",
        b"[D": "LEFT_ARROW",
        b"[H": "HOME",
        b"[F": "END",
        b"[1~": "HOME",
        b"[4~": "END",
        b"[5~": "PAGE_UP",
        b"[6~": "PAGE_DOWN",
        b"[3~": "DELETE",
        b"[2~": "INSERT",
        b"[11~": "F1",
        b"[12~": "F2",
        b"[13~": "F3",
        b"[14~": "F4",
        b"[15~": "F5",
        b"[17~": "F6",
        b"[18~": "F7",
        b"[19~": "F8",
        b"[20~": "F9",
        b"[21~": "F10",
        b"[23~": "F11",
        b"[24~": "F12",
        b"OP": "F1",
        b"OQ": "F2",
        b"OR": "F3",
        b"OS": "F4",
        b"OH": "HOME",
        b"OF": "END",
        b"[Z": "SHIFT_TAB",
        # rxvt-style Ctrl+Arrow (best-effort)
        b"Oa": "CTRL_UP_ARROW",
        b"Ob": "CTRL_DOWN_ARROW",
        b"Oc": "CTRL_RIGHT_ARROW",
        b"Od": "CTRL_LEFT_ARROW",
    }

    # xterm \x1b[<code>;5~ Ctrl+navigation sequences (best-effort).
    _CSI_TILDE_CTRL_MAP = {
        "1": "CTRL_HOME",
        "3": "CTRL_DELETE",
        "4": "CTRL_END",
        "5": "CTRL_PAGE_UP",
        "6": "CTRL_PAGE_DOWN",
    }

    # CSI letter finals used in xterm \x1b[1;5<final> Ctrl+Arrow sequences.
    _CSI_FINAL_MAP = {
        "A": "UP_ARROW",
        "B": "DOWN_ARROW",
        "C": "RIGHT_ARROW",
        "D": "LEFT_ARROW",
        "H": "HOME",
        "F": "END",
    }

    def __init__(self, esc_timeout: float = 0.01):
        self.esc_timeout = esc_timeout
        self.fd = sys.stdin.fileno()
        self._old_settings: list[Any] | None = None

    def __enter__(self) -> "_PosixKeyReader":
        self._old_settings = termios.tcgetattr(self.fd)
        tty.setcbreak(self.fd)
        # Disable CR/LF translation so \r (Enter) and \n (Ctrl+J) stay distinct.
        attrs = termios.tcgetattr(self.fd)
        attrs[0] &= ~(termios.ICRNL | termios.INLCR)
        termios.tcsetattr(self.fd, termios.TCSADRAIN, attrs)
        # Enable bracketed paste mode so pasted blocks can be consumed as text.
        sys.stdout.write("\x1b[?2004h")
        sys.stdout.flush()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        # Disable bracketed paste mode on exit.
        sys.stdout.write("\x1b[?2004l")
        sys.stdout.flush()
        if self._old_settings is not None:
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self._old_settings)

    def _read_bracketed_paste_payload(self, initial: bytes) -> str:
        """Read paste payload until bracketed-paste end marker."""
        end_marker = b"\x1b[201~"
        payload = bytearray(initial)

        while True:
            marker_at = payload.find(end_marker)
            if marker_at != -1:
                data = bytes(payload[:marker_at])
                text = data.decode("utf-8", errors="ignore")
                return text.replace("\r\n", "\n").replace("\r", "\n")

            # Short timeout prevents hanging on malformed sequences.
            rlist, _, _ = select.select([self.fd], [], [], 0.05)
            if not rlist:
                data = bytes(payload)
                text = data.decode("utf-8", errors="ignore")
                return text.replace("\r\n", "\n").replace("\r", "\n")
            payload.extend(os.read(self.fd, 1))

    def _decode_control_char_key(self, key: str) -> str | None:
        """Map raw control characters to named key tokens."""
        if key in ("\x7f", "\x08"):
            return "BACKSPACE"
        if key == "\r":
            return "ENTER"
        if key == "\n":
            # Ctrl+J (\x0a). Windows Terminal also sends this for Ctrl+Enter.
            return "CTRL_J"
        if key == "\t":
            return "TAB"
        if key == " ":
            return "SPACE"
        if len(key) == 1:
            code = ord(key)
            if 1 <= code <= 26:
                return f"CTRL_{chr(code + 64)}"
        return None

    def _parse_ctrl_escape_sequence(self, seq_bytes: bytes) -> str:
        """Parse CSI escape sequences, emitting tokens only for Ctrl combos."""
        text = seq_bytes.decode("ascii", errors="ignore")
        csi_match = re.match(r"^\[(?P<params>[0-9;]*)(?P<final>[A-Za-z~])$", text)
        if not csi_match:
            return ""

        params_text = csi_match.group("params")
        final = csi_match.group("final")
        params = [part for part in params_text.split(";") if part]
        mod_param = params[1] if len(params) >= 2 else None

        if final == "~" and params:
            if mod_param == "5":
                return self._CSI_TILDE_CTRL_MAP.get(params[0], "")
            return ""

        # CSI letter finals (e.g. \x1b[1;5A = Ctrl+Up): only when Ctrl (;5).
        base = self._CSI_FINAL_MAP.get(final)
        if not base or mod_param != "5":
            return ""
        return f"CTRL_{base}"

    def read_key(self) -> str:
        ch = os.read(self.fd, 1)
        if not ch:
            return ""

        key = ch.decode("utf-8", errors="ignore")

        if key == "\x1b":
            rlist, _, _ = select.select([self.fd], [], [], self.esc_timeout)
            if rlist:
                seq = bytearray(os.read(self.fd, 1))
                while select.select([self.fd], [], [], self.esc_timeout)[0]:
                    seq.extend(os.read(self.fd, 1))

                seq_bytes = bytes(seq)
                if seq_bytes.startswith(b"[200~"):
                    return self._read_bracketed_paste_payload(seq_bytes[len(b"[200~") :])
                mapped = self._ESC_MAP.get(seq_bytes)
                if mapped:
                    return mapped
                ctrl = self._parse_ctrl_escape_sequence(seq_bytes)
                if ctrl:
                    return ctrl
                return ""
            return "ESC"

        control_key = self._decode_control_char_key(key)
        if control_key is not None:
            return control_key
        return key


def get_key_reader(esc_timeout: float = 0.01) -> KeyReader:
    """Return a platform-appropriate key reader."""
    if IS_WINDOWS:
        return _WindowsKeyReader()
    return _PosixKeyReader(esc_timeout=esc_timeout)
