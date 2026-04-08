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
    pass


class TextBuffer:
    """Editable text buffer that can be embedded or driven by a parent control."""

    def __init__(
        self,
        value: str = "",
        *,
        multiline: bool = False,
        max_length: int | None = None,
    ) -> None:
        self.multiline = multiline
        self.max_length = max_length
        self._lines: list[str] = [""]
        self.cursor_row = 0
        self.cursor_col = 0
        self._scroll_col = 0
        self.value = value

    def _normalize_single_line_text(self, text: str) -> str:
        """Convert newline variants to a single space for single-line buffers."""
        return re.sub(r"\r\n|\r|\n", " ", text)

    @property
    def value(self) -> str:
        return "\n".join(self._lines)

    @value.setter
    def value(self, new_value: str) -> None:
        if not self.multiline:
            lines = [self._normalize_single_line_text(new_value)]
        else:
            lines = new_value.split("\n")
            if not lines:
                lines = [""]
        self._lines = lines
        self.cursor_row = len(self._lines) - 1
        self.cursor_col = len(self._lines[self.cursor_row])

    @property
    def cursor_position(self) -> int:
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
        return tuple(self._lines), self.cursor_row, self.cursor_col

    def _current_line(self) -> str:
        return self._lines[self.cursor_row]

    def insert_text(self, text: str) -> None:
        if not self.multiline:
            text = self._normalize_single_line_text(text)

        for char in text:
            if char == "\n" and self.multiline:
                self.insert_newline()
                continue

            if (
                not self.multiline
                and self.max_length is not None
                and len(self._current_line()) >= self.max_length
            ):
                continue

            line = self._current_line()
            self._lines[self.cursor_row] = (
                line[: self.cursor_col] + char + line[self.cursor_col :]
            )
            self.cursor_col += 1

    def insert_newline(self) -> None:
        if not self.multiline:
            return
        line = self._current_line()
        before = line[: self.cursor_col]
        after = line[self.cursor_col :]
        self._lines[self.cursor_row] = before
        self._lines.insert(self.cursor_row + 1, after)
        self.cursor_row += 1
        self.cursor_col = 0

    def backspace(self) -> None:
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
        line = self._current_line()
        if self.cursor_col < len(line):
            self._lines[self.cursor_row] = (
                line[: self.cursor_col] + line[self.cursor_col + 1 :]
            )
            return

        if self.multiline and self.cursor_row < len(self._lines) - 1:
            self._lines[self.cursor_row] = line + self._lines[self.cursor_row + 1]
            del self._lines[self.cursor_row + 1]

    def move_left(self) -> None:
        if self.cursor_col > 0:
            self.cursor_col -= 1
        elif self.multiline and self.cursor_row > 0:
            self.cursor_row -= 1
            self.cursor_col = len(self._lines[self.cursor_row])

    def move_right(self) -> None:
        line = self._current_line()
        if self.cursor_col < len(line):
            self.cursor_col += 1
        elif self.multiline and self.cursor_row < len(self._lines) - 1:
            self.cursor_row += 1
            self.cursor_col = 0

    def move_home(self) -> None:
        self.cursor_col = 0

    def move_end(self) -> None:
        self.cursor_col = len(self._current_line())

    def move_up(self) -> None:
        if not self.multiline or self.cursor_row == 0:
            return
        self.cursor_row -= 1
        self.cursor_col = min(self.cursor_col, len(self._current_line()))

    def move_down(self) -> None:
        if not self.multiline or self.cursor_row >= len(self._lines) - 1:
            return
        self.cursor_row += 1
        self.cursor_col = min(self.cursor_col, len(self._current_line()))

    def handle_key(self, key: str) -> bool:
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
            if any(char in key for char in ("\n", "\r")) or any(
                char.isprintable() for char in key
            ):
                self.insert_text(key)
                return True
        return False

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
        return "underline2" if is_double else "underline"

    def _ensure_cursor_visible(self, content_width: int, visible_text_length: int) -> None:
        if content_width <= 0:
            self._scroll_col = 0
            return

        self._scroll_col = max(0, min(self._scroll_col, visible_text_length))

        # Iteratively solve with dynamic indicator widths.
        for _ in range(4):
            left_hidden = self._scroll_col > 0
            available = content_width - (1 if left_hidden else 0)
            right_hidden = (self._scroll_col + available) < visible_text_length
            if right_hidden:
                available -= 1
            available = max(1, available)

            if self.cursor_col < self._scroll_col:
                self._scroll_col = self.cursor_col
                continue
            if self.cursor_col >= self._scroll_col + available:
                self._scroll_col = self.cursor_col - available + 1
                continue
            break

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
        line = Text()
        if prefix is not None:
            line.append_text(prefix)

        if not show_caret or cursor_col is None:
            content = value
            if len(content) <= width:
                line.append(content, style=styles.input_style)
                return line

            content = content[: max(0, width - 1)]
            line.append(content, style=styles.input_style)
            line.append(">", style=f"reverse {styles.input_style} {styles.caret_style}".strip()
            )
            return line

        mode = styles.caret_mode.lower()
        if mode not in {"block", "underline", "double_underline"}:
            mode = "block"
        is_underline = mode in {"underline", "double_underline"}
        is_double_underline = mode == "double_underline"

        text_for_window = value if cursor_col < len(value) else value + " "
        visible_length = len(text_for_window)
        self._ensure_cursor_visible(width, visible_length)

        left_hidden = self._scroll_col > 0
        available = width - (1 if left_hidden else 0)
        right_hidden = (self._scroll_col + available) < visible_length
        if right_hidden:
            available -= 1
        available = max(1, available)

        if cursor_col < self._scroll_col:
            self._scroll_col = cursor_col
        elif cursor_col >= self._scroll_col + available:
            self._scroll_col = cursor_col - available + 1

        left_hidden = self._scroll_col > 0
        available = width - (1 if left_hidden else 0)
        right_hidden = (self._scroll_col + available) < visible_length
        if right_hidden:
            available -= 1
        available = max(1, available)

        start = self._scroll_col
        end = min(visible_length, start + available)
        segment = text_for_window[start:end]

        if left_hidden:
            line.append("<", style=f"reverse {styles.input_style} {styles.caret_style}".strip())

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
            line.append(">", style=f"reverse {styles.input_style} {styles.caret_style}".strip()
            )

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
            mask = styles.mask_char[:1] or "*"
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