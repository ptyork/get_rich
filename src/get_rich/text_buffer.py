from __future__ import annotations

from dataclasses import dataclass
import re

from rich.table import Table
from rich.text import Text

from .text_styles import _TextEditingStyles


NON_TEXT_KEYS = {
    "UP_ARROW",
    "DOWN_ARROW",
    "LEFT_ARROW",
    "RIGHT_ARROW",
    "HOME",
    "END",
    "PAGE_UP",
    "PAGE_DOWN",
    "DELETE",
    "INSERT",
    "ENTER",
    "TAB",
    "SHIFT_TAB",
    "ESC",
    "CTRL_C",
    "BACKSPACE",
    "SPACE",
    # Ctrl+navigation (best-effort)
    "CTRL_UP_ARROW",
    "CTRL_DOWN_ARROW",
    "CTRL_LEFT_ARROW",
    "CTRL_RIGHT_ARROW",
    "CTRL_HOME",
    "CTRL_END",
    "CTRL_PAGE_UP",
    "CTRL_PAGE_DOWN",
    "CTRL_DELETE",
    # Function keys
    "F1",
    "F2",
    "F3",
    "F4",
    "F5",
    "F6",
    "F7",
    "F8",
    "F9",
    "F10",
    "F11",
    "F12",
}


@dataclass
class TextBufferStyle(_TextEditingStyles):
    """Style configuration for text rendering, inherited from base editing styles."""


class TextBuffer:
    """Editable text buffer that can be embedded or driven by a parent control.

    Manages single- or multi-line text, cursor position, and key handling.
    Provides both direct insertion and key-driven editing operations.
    """

    def __init__(
        self,
        value: str = "",
        *,
        multiline: bool = False,
        max_length: int | None = None,
        max_lines: int | None = None,
        tab_size: int | None = None,
    ) -> None:
        """Initialize a TextBuffer.

        Args:
            value (str):
                Initial text content. Defaults to empty string.
            multiline (bool):
                If True, buffer supports multiple lines. If False, newlines become spaces.
                Defaults to False.
            max_length (int | None):
                Maximum length of the whole value, line breaks included. None means
                unlimited. Defaults to None.
            max_lines (int | None):
                Maximum number of lines. Only applies if multiline=True. Defaults to None.
            tab_size (int | None):
                If set to a positive integer, expand tab characters (`\\t`) to this many
                spaces on assignment and insertion. None preserves literal tabs.
        """
        self.multiline = multiline
        self.max_length = max_length
        self.max_lines = max_lines
        self.tab_size = tab_size
        self._lines: list[str] = [""]
        self.cursor_row = 0
        self.cursor_col = 0
        self._scroll_col = 0
        self.value = value

    ################################################################@##########
    # PROPERTIES: Content and Cursor State
    ################################################################@##########

    @property
    def value(self) -> str:
        """Get the full text content as a single joined string."""
        return "\n".join(self._lines)

    @value.setter
    def value(self, new_value: str) -> None:
        """Set the full text content (auto-normalizes for single/multiline mode)."""
        new_value = self._expand_tabs(new_value)
        if not self.multiline:
            lines = [self._normalize_single_line_text(new_value)]
        else:
            normalized = new_value.replace("\r\n", "\n").replace("\r", "\n")
            lines = normalized.split("\n")
            if not lines:
                lines = [""]
        self._lines = lines
        self.cursor_row = len(self._lines) - 1
        self.cursor_col = len(self._lines[self.cursor_row])

    @property
    def lines(self) -> tuple[str, ...]:
        """Get immutable snapshot of logical lines in the buffer."""
        return tuple(self._lines)

    @property
    def line_count(self) -> int:
        """Get current number of logical lines."""
        return len(self._lines)

    def line_length(self, row: int) -> int:
        """Get the length of a specific line (number of characters)."""
        return len(self._lines[row])

    @property
    def cursor_position(self) -> int:
        """Get cursor position as a flat index into the entire text (including newlines)."""
        if not self.multiline:
            return self.cursor_col
        position = 0
        for index, line in enumerate(self._lines):
            if index == self.cursor_row:
                return position + self.cursor_col
            position += len(line) + 1
        return position

    @cursor_position.setter
    def cursor_position(self, position: int) -> None:
        """Set cursor position from a flat index into the entire text."""
        position = max(0, position)
        if not self.multiline:
            self.cursor_row = 0
            self.cursor_col = min(position, len(self._lines[0]))
            return

        remaining = position
        for row, line in enumerate(self._lines):
            if remaining <= len(line):
                self.cursor_row = row
                self.cursor_col = remaining
                return
            remaining -= len(line)
            if row < len(self._lines) - 1:
                if remaining == 0:
                    self.cursor_row = row + 1
                    self.cursor_col = 0
                    return
                remaining -= 1

        self.cursor_row = len(self._lines) - 1
        self.cursor_col = len(self._lines[-1])

    def snapshot(self) -> tuple[tuple[str, ...], int, int]:
        """Return immutable snapshot of (lines, cursor_row, cursor_col) for undo/comparison."""
        return tuple(self._lines), self.cursor_row, self.cursor_col

    ################################################################@##########
    # PUBLIC API: Text Insertion and Editing
    ################################################################@##########

    def _total_length(self) -> int:
        """Return total character length of value, including line breaks."""
        return sum(len(line) for line in self._lines) + len(self._lines) - 1

    def insert_text(self, text: str) -> None:
        """Insert text at cursor position (handles newlines in multiline mode)."""
        text = self._expand_tabs(text)
        if not self.multiline:
            text = self._normalize_single_line_text(text)
        else:
            text = text.replace("\r\n", "\n").replace("\r", "\n")

        total_len = self._total_length() if self.max_length is not None else 0
        for char in text:
            if char == "\n" and self.multiline:
                before_lines = len(self._lines)
                self.insert_newline()
                if self.max_length is not None and len(self._lines) > before_lines:
                    total_len += 1
                continue

            # max_length limits the whole value, line breaks included.
            if self.max_length is not None and total_len >= self.max_length:
                continue

            line = self._current_line()
            self._lines[self.cursor_row] = (
                line[: self.cursor_col] + char + line[self.cursor_col :]
            )
            self.cursor_col += 1
            total_len += 1

    def insert_newline(self) -> None:
        """Insert a line break at cursor position (multiline mode only)."""
        if not self.multiline:
            return
        if self.max_lines is not None and len(self._lines) >= self.max_lines:
            return
        if self.max_length is not None and self._total_length() >= self.max_length:
            return
        line = self._current_line()
        before = line[: self.cursor_col]
        after = line[self.cursor_col :]
        self._lines[self.cursor_row] = before
        self._lines.insert(self.cursor_row + 1, after)
        self.cursor_row += 1
        self.cursor_col = 0

    def backspace(self) -> None:
        """Delete character before cursor (or join lines in multiline mode)."""
        if self.cursor_col > 0:
            line = self._current_line()
            self._lines[self.cursor_row] = (
                line[: self.cursor_col - 1] + line[self.cursor_col :]
            )
            self.cursor_col -= 1
            return

        if self.multiline and self.cursor_row > 0:
            previous_line = self._lines[self.cursor_row - 1]
            current_line = self._current_line()
            self.cursor_col = len(previous_line)
            self._lines[self.cursor_row - 1] = previous_line + current_line
            del self._lines[self.cursor_row]
            self.cursor_row -= 1

    def delete(self) -> None:
        """Delete character at cursor (or join next line in multiline mode)."""
        line = self._current_line()
        if self.cursor_col < len(line):
            self._lines[self.cursor_row] = (
                line[: self.cursor_col] + line[self.cursor_col + 1 :]
            )
            return

        if self.multiline and self.cursor_row < len(self._lines) - 1:
            self._lines[self.cursor_row] = line + self._lines[self.cursor_row + 1]
            del self._lines[self.cursor_row + 1]

    ################################################################@##########
    # PUBLIC API: Cursor Movement
    ################################################################@##########

    def move_left(self) -> None:
        """Move cursor one character left (or to end of previous line in multiline mode)."""
        if self.cursor_col > 0:
            self.cursor_col -= 1
        elif self.multiline and self.cursor_row > 0:
            self.cursor_row -= 1
            self.cursor_col = len(self._lines[self.cursor_row])

    def move_right(self) -> None:
        """Move cursor one character right (or to start of next line in multiline mode)."""
        line = self._current_line()
        if self.cursor_col < len(line):
            self.cursor_col += 1
        elif self.multiline and self.cursor_row < len(self._lines) - 1:
            self.cursor_row += 1
            self.cursor_col = 0

    def move_home(self) -> None:
        """Move cursor to the start of the current line."""
        self.cursor_col = 0

    def move_end(self) -> None:
        """Move cursor to the end of the current line."""
        self.cursor_col = len(self._current_line())

    def move_up(self) -> None:
        """Move cursor to the previous line (multiline mode only)."""
        if not self.multiline or self.cursor_row == 0:
            return
        self.cursor_row -= 1
        self.cursor_col = min(self.cursor_col, len(self._current_line()))

    def move_down(self) -> None:
        """Move cursor to the next line (multiline mode only)."""
        if not self.multiline or self.cursor_row >= len(self._lines) - 1:
            return
        self.cursor_row += 1
        self.cursor_col = min(self.cursor_col, len(self._current_line()))

    ################################################################@##########
    # PUBLIC API: Key Handling
    ################################################################@##########

    def handle_key(self, key: str) -> bool:
        """Handle a named key event and perform appropriate buffer operation.

        Returns True if the key was handled, False if unknown.
        """
        if key == "LEFT_ARROW":
            self.move_left()
            return True
        if key == "RIGHT_ARROW":
            self.move_right()
            return True
        if key == "UP_ARROW" and self.multiline:
            self.move_up()
            return True
        if key == "DOWN_ARROW" and self.multiline:
            self.move_down()
            return True
        if key == "HOME":
            self.move_home()
            return True
        if key == "END":
            self.move_end()
            return True
        if key == "BACKSPACE":
            self.backspace()
            return True
        if key == "DELETE":
            self.delete()
            return True
        if key == "SPACE":
            self.insert_text(" ")
            return True
        if key == "ENTER" and self.multiline:
            self.insert_newline()
            return True
        if len(key) == 1 and key.isprintable():
            self.insert_text(key)
            return True
        if len(key) > 1 and key not in NON_TEXT_KEYS and not self._is_modifier_combo_key(
            key
        ):
            sanitized = "".join(
                char for char in key if char in ("\n", "\r", "\t") or char.isprintable()
            )
            if sanitized:
                self.insert_text(sanitized)
                return True
        return False

    ################################################################@##########
    # INTERNAL: Helper Methods
    ################################################################@##########

    def _current_line(self) -> str:
        """Get the line at the current cursor row."""
        return self._lines[self.cursor_row]

    def _expand_tabs(self, text: str) -> str:
        """Expand tab characters to spaces when tab_size is a positive integer."""
        if self.tab_size is not None and self.tab_size > 0 and "\t" in text:
            return text.replace("\t", " " * self.tab_size)
        return text

    def _normalize_single_line_text(self, text: str) -> str:
        """Convert newline variants to a single space for single-line buffers."""
        return re.sub(r"\r\n|\r|\n", " ", text)

    def _is_modifier_combo_key(self, key: str) -> bool:
        """Return True for named key combos like CTRL_ENTER or ALT_UP_ARROW."""
        parts = key.split("_")
        if len(parts) < 2:
            return False

        valid_modifiers = {"CTRL", "ALT", "SHIFT", "META", "SUPER", "CMD", "WIN", "FN"}
        if all(mod in valid_modifiers for mod in parts[:-1]):
            return True

        for index in range(1, len(parts)):
            base_key = "_".join(parts[index:])
            modifiers = parts[:index]
            if base_key in NON_TEXT_KEYS and all(mod in valid_modifiers for mod in modifiers):
                return True
        return False

    def _underline_token(self, *, is_double: bool) -> str:
        """Return the Rich style token for underline mode."""
        return "underline2" if is_double else "underline"

    def _strip_blink_tokens(self, style: str) -> str:
        """Remove blink-related tokens from a style string."""
        return " ".join(
            token
            for token in style.split()
            if token not in {"blink", "slow_blink", "rapid_blink"}
        )

    ################################################################@##########
    # INTERNAL: Viewport Management (Horizontal Scrolling)
    ################################################################@##########

    def _ensure_cursor_visible(self, content_width: int, visible_text_length: int) -> None:
        """Adjust viewport scroll to keep cursor visible within content width."""
        if content_width <= 0:
            self._scroll_col = 0
            return

        self._scroll_col = max(0, min(self._scroll_col, visible_text_length))

        # Iteratively solve with dynamic indicator widths.
        for _ in range(4):
            _, _, _, _, available = self._resolve_viewport_window(
                content_width, visible_text_length
            )

            if self.cursor_col < self._scroll_col:
                self._scroll_col = self.cursor_col
                continue
            if self.cursor_col >= self._scroll_col + available:
                self._scroll_col = self.cursor_col - available + 1
                continue
            break

    def _resolve_viewport_window(
        self,
        width: int,
        visible_text_length: int,
    ) -> tuple[int, int, bool, bool, int]:
        """Compute viewport metrics: (start, end, left_hidden, right_hidden, available_width).

        Used to determine which portion of text is visible and where scroll indicators appear.
        """
        left_hidden = self._scroll_col > 0
        available = width - (1 if left_hidden else 0)
        right_hidden = (self._scroll_col + available) < visible_text_length
        if right_hidden:
            available -= 1
        available = max(1, available)

        start = self._scroll_col
        end = min(visible_text_length, start + available)
        return start, end, left_hidden, right_hidden, available

    ################################################################@##########
    # INTERNAL: Rendering
    ################################################################@##########

    def _render_line_with_viewport(
        self,
        value: str,
        *,
        cursor_col: int | None,
        show_caret: bool,
        styles: TextBufferStyle,
        width: int,
        prefix: Text | None = None,
    ) -> Text:
        """Render a line with per-character horizontal scrolling and viewport indicators.

        Used in TextArea scroll mode (wrap=False) to show < / > when text extends beyond width.
        """
        line = Text()
        if prefix is not None:
            line.append_text(prefix)

        indicator_style = (
            f"reverse {self._strip_blink_tokens(styles.input_style)} "
            f"{self._strip_blink_tokens(styles.caret_style)}"
        ).strip()

        if not show_caret or cursor_col is None:
            content = value
            if len(content) <= width:
                line.append(content, style=styles.input_style)
                return line

            content = content[: max(0, width - 1)]
            line.append(content, style=styles.input_style)
            line.append(">", style=indicator_style)
            return line

        mode = styles.caret_mode.lower()
        if mode not in {"block", "underline", "double_underline"}:
            mode = "block"
        is_underline = mode in {"underline", "double_underline"}
        is_double_underline = mode == "double_underline"

        text_for_window = value if cursor_col < len(value) else value + " "
        visible_length = len(text_for_window)
        self._ensure_cursor_visible(width, visible_length)

        start, end, left_hidden, right_hidden, available = self._resolve_viewport_window(
            width, visible_length
        )
        if cursor_col < self._scroll_col:
            self._scroll_col = cursor_col
            start, end, left_hidden, right_hidden, available = self._resolve_viewport_window(
                width, visible_length
            )
        elif cursor_col >= self._scroll_col + available:
            self._scroll_col = cursor_col - available + 1
            start, end, left_hidden, right_hidden, available = self._resolve_viewport_window(
                width, visible_length
            )

        segment = text_for_window[start:end]

        if left_hidden:
            line.append("<", style=indicator_style)

        cursor_in_segment = start <= cursor_col < end
        if not cursor_in_segment:
            line.append(segment, style=styles.input_style)
        else:
            relative = cursor_col - start
            line.append(segment[:relative], style=styles.input_style)
            current_char = segment[relative]
            if is_underline:
                line.append(
                    current_char,
                    style=(
                        f"{styles.input_style} "
                        f"{self._underline_token(is_double=is_double_underline)} "
                        f"{styles.caret_style}"
                    ).strip(),
                )
            else:
                line.append(
                    current_char,
                    style=f"{styles.input_style} reverse {styles.caret_style}".strip(),
                )
            line.append(segment[relative + 1 :], style=styles.input_style)

        if right_hidden:
            line.append(">", style=indicator_style)

        return line

    def _render_line(
        self,
        value: str,
        *,
        cursor_col: int | None,
        show_caret: bool,
        styles: TextBufferStyle,
        prefix: Text | None = None,
    ) -> Text:
        """Render a line with caret at a specific position (no viewport scrolling).

        Used in TextArea wrap mode (wrap=True) and in inline static rendering.
        """
        line = Text()
        if prefix is not None:
            line.append_text(prefix)

        if not show_caret or cursor_col is None:
            line.append(value, style=styles.input_style)
            return line

        line.append(value[:cursor_col], style=styles.input_style)

        at_end = cursor_col >= len(value)
        mode = styles.caret_mode.lower()
        if mode not in {"block", "underline", "double_underline"}:
            mode = "block"

        is_underline = mode in {"underline", "double_underline"}
        is_double_underline = mode == "double_underline"

        if at_end:
            if is_underline:
                line.append(
                    " ",
                    style=(
                        f"{styles.input_style} "
                        f"{self._underline_token(is_double=is_double_underline)} "
                        f"{styles.caret_style}"
                    ).strip(),
                )
            else:
                line.append(
                    " ",
                    style=f"reverse {styles.input_style} {styles.caret_style}".strip(),
                )
            return line

        current_char = value[cursor_col]
        if is_underline:
            line.append(
                current_char,
                style=(
                    f"{styles.input_style} "
                    f"{self._underline_token(is_double=is_double_underline)} "
                    f"{styles.caret_style}"
                ).strip(),
            )
        else:
            line.append(
                current_char,
                style=f"{styles.input_style} reverse {styles.caret_style}".strip(),
            )
        line.append(value[cursor_col + 1 :], style=styles.input_style)
        return line

    def render(
        self,
        *,
        styles: TextBufferStyle | None = None,
        prefix: Text | str | None = None,
        show_caret: bool = True,
        mask_text: bool = False,
        content_width: int | None = None,
    ) -> Text | Table:
        """Render the buffer as a renderable Text or Table.

        For single-line buffers: returns Text (or Text with viewport if content_width set).
        For multiline buffers: returns a Table with each line as a row.
        """
        styles = styles or TextBufferStyle()
        prefix_text: Text | None
        if prefix is None:
            prefix_text = None
        elif isinstance(prefix, Text):
            prefix_text = prefix
        else:
            prefix_text = Text.from_markup(prefix)

        display_lines = self._lines
        if mask_text:
            mask = styles.mask_char[:1] or "•"
            display_lines = [mask * len(line) for line in self._lines]

        if not self.multiline:
            if content_width is not None and content_width > 0:
                return self._render_line_with_viewport(
                    display_lines[0],
                    cursor_col=self.cursor_col,
                    show_caret=show_caret,
                    styles=styles,
                    width=content_width,
                    prefix=prefix_text,
                )
            return self._render_line(
                display_lines[0],
                cursor_col=self.cursor_col,
                show_caret=show_caret,
                styles=styles,
                prefix=prefix_text,
            )

        table = Table.grid(expand=True)
        table.add_column()
        for row_index, line_value in enumerate(display_lines):
            table.add_row(
                self._render_line(
                    line_value,
                    cursor_col=self.cursor_col if row_index == self.cursor_row else None,
                    show_caret=show_caret,
                    styles=styles,
                    prefix=prefix_text if row_index == 0 else None,
                )
            )
        return table