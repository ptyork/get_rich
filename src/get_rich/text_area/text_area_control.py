from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Mapping

from rich.console import Console, RenderableType
from rich.table import Table
from rich.text import Text

from ..base_control import BaseControl, _BodyRenderSpace
from ..chooser.chooser_styles import ChooserStyles
from ..text_buffer import TextBuffer, TextBufferStyle
from ..text_styles import _current_input_style
from ..text_control_utils import (
    normalize_validators,
    run_validators,
)
from ..input.input_messages import InputMessages, _InputMessages, _merge_input_messages
from .text_area_styles import TextAreaStyles, _TextAreaStyles, _merge_text_area_styles

ValidatorResult = bool | str | None
TextAreaValidator = Callable[[str], ValidatorResult] | Callable[[str, "TextArea"], ValidatorResult]


@dataclass(frozen=True)
class _WrappedRow:
    """Internal representation of a wrapped line segment in wrap mode.

    Tracks which logical line this segment came from, its character boundaries,
    and the displayed text.

    Attributes:
        logical_row: Index of the original line in the buffer.
        start: Starting column in the logical line.
        end: Ending column in the logical line (where segment text ends).
        next_col: Column where next segment begins (skips spaces after word break).
        text: The displayed text for this visual row.
    """

    logical_row: int
    start: int
    end: int
    next_col: int
    text: str


class TextArea(BaseControl[str | None]):
    """Longer text in a box that wraps and scrolls.

    `run()` returns the text, or None if cancelled (only possible with
    `cancellable=True`). Enter confirms and Ctrl+J adds a line. Without a
    `height`, the box grows with its text until it fills the terminal.
    `wrap=False` scrolls long lines sideways instead of wrapping them.

    Example:
        >>> message = TextArea(title_text="Commit message", height=9).run()
    """

    # Answer the question: Esc doesn't cancel unless cancellable=True.
    CANCELLABLE = False
    DEFAULT_KEYBINDINGS: dict[str, Sequence[str]] = {
        "left": ["LEFT_ARROW"],
        "right": ["RIGHT_ARROW"],
        "up": ["UP_ARROW"],
        "down": ["DOWN_ARROW"],
        "home": ["HOME"],
        "end": ["END"],
        "page_up": ["PAGE_UP"],
        "page_down": ["PAGE_DOWN"],
        "backspace": ["BACKSPACE"],
        "delete": ["DELETE"],
        "tab": ["TAB"],
        "newline": ["CTRL_J"],
        "confirm": ["ENTER"],
        "cancel": ["ESC"],
    }

    def __init__(
        self,
        *,
        max_lines: int | None = None,
        default_value: str = "",
        max_length: int | None = None,
        mask_text: bool = False,
        wrap: bool = True,
        tab_size: int | None = 4,
        messages: InputMessages | dict[str, Any] | None = None,
        validators: TextAreaValidator | Sequence[TextAreaValidator] | None = None,
        console: Console | None = None,
        title_text: str | Text | None = None,
        header_text: str | Text | None = None,
        footer_text: str | Text | None = None,
        height: int | None = None,
        max_height: int | None = None,
        width: int | None = None,
        min_width: int | None = None,
        max_width: int | None = None,
        transient: bool = True,
        cancellable: bool | None = None,
        keybindings: Mapping[str, Sequence[str]] | None = None,
        styles: TextAreaStyles | ChooserStyles | dict[str, Any] | None = None,
        # minimum_body_height is managed internally by TextArea
        before_run: Callable[["TextArea"], None] | None = None,
        after_run: Callable[["TextArea"], None] | None = None,
        on_change: Callable[["TextArea"], None] | None = None,
        on_key: Callable[[str, "TextArea"], str | None] | None = None,
        on_confirm: Callable[..., bool | str] | None = None,
        should_confirm: Callable[["TextArea"], bool] | None = None,
    ) -> None:
        """Initialize a TextArea.

        TextArea-specific Args (BaseControl args inherited in superclass):
            default_value (str):
                Initial text content. Defaults to empty.
            max_length (int | None):
                Maximum length of the whole text, line breaks included. Defaults to None (unlimited).
            max_lines (int | None):
                Maximum number of lines in multiline mode. Defaults to None (unlimited).
            mask_text (bool):
                If True, render masked characters (preserving real value for copy/submission).
                Defaults to False.
            wrap (bool):
                If True, text wraps and scrolls vertically (wrap mode). If False, text scrolls
                horizontally per-line (horizontal-scroll mode). Defaults to True.
            tab_size (int | None):
                Number of spaces inserted for Tab and pasted `\\t` characters. Set to
                None (or 0) to preserve literal `\\t` characters. Defaults to 4.
            validators (TextAreaValidator | Sequence[TextAreaValidator] | None):
                Run in order when the user confirms; the first failure is
                shown and the control stays open. Each is called with the
                value (and optionally the control) and returns None or True to
                accept, False for the default message, or a message string.
                See `get_rich.validators` for ready-made ones.
        """
        merged_styles = _merge_text_area_styles(styles)

        super().__init__(
            console=console,
            title_text=Text.from_markup(title_text) if isinstance(title_text, str) and title_text else title_text,
            header_text=header_text,
            footer_text=footer_text,
            height=height,
            max_height=max_height,
            width=width,
            min_width=min_width,
            max_width=max_width,
            transient=transient,
            cancellable=cancellable,
            keybindings=keybindings,
            styles=merged_styles,
            messages=messages,
            before_run=before_run,
            after_run=after_run,
            on_change=on_change,
            on_key=on_key,
            on_confirm=on_confirm,
            should_confirm=should_confirm,
        )

        self.mask_text = mask_text
        self.wrap = wrap
        self.tab_size = tab_size
        self.styles: _TextAreaStyles = merged_styles
        self.messages: _InputMessages = _merge_input_messages(messages)
        self.validators = normalize_validators(validators)
        self.buffer = TextBuffer(
            default_value,
            multiline=True,
            max_length=max_length,
            max_lines=max_lines,
            tab_size=tab_size,
        )

        self._scroll_row = 0
        self._last_body_height: int = 1
        self._cached_wrap_content_width: int | None = None
        self._cached_wrap_rows: list[_WrappedRow] = []
        self._cached_wrap_lines: tuple[str, ...] = ()

        self.footer_parts: list[str] = [
            self.messages.edit_instructions,
            self.messages.nav_instructions,
            self.messages.confirm_instructions,
        ]
        self.footer_parts = [part for part in self.footer_parts if part]

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########

    @property
    def value(self) -> str:
        """Get the full text value from the buffer."""
        return self.buffer.value

    @value.setter
    def value(self, new_value: str) -> None:
        """Set the full text value in the buffer."""
        self.buffer.value = new_value

    ################################################################@##########
    # INTERNAL: Lifecycle and State Management
    ################################################################@##########

    def _notify_change(self) -> None:
        """Invoke on_change callback if registered."""
        if self.on_change:
            self.on_change(self)

    def _validate(self) -> str | None:
        """Run registered validators on current value; return error message if validation fails."""
        return run_validators(
            validators=self.validators,
            value=self.value,
            control=self,
            default_message=self.messages.validation_failed,
        )

    ################################################################@##########
    # OVERRIDE: _get_footer_renderable
    ################################################################@##########
    def _get_footer_renderable(self) -> RenderableType | None:
        """Build or return footer renderable (auto-built from messages if not explicitly set)."""
        if self.footer_text is not None:
            return super()._get_footer_renderable()
        return self._build_footer_text(
            footer_parts=self.footer_parts,
            footer_separator=self.messages.footer_separator,
        )

    ################################################################@##########
    # OVERRIDE: _key_hints
    ################################################################@##########
    def _key_hints(self) -> list[str]:
        return [self.messages.newline_instructions]

    ################################################################@##########
    # OVERRIDE: _prepare
    ################################################################@##########
    def _prepare(self) -> None:
        """Prepare control before run (clear wrap navigation cache)."""
        self._cached_wrap_content_width = None
        self._cached_wrap_rows = []
        self._cached_wrap_lines = ()

    ################################################################@##########
    # INTERNAL: Scrolling and Visibility
    ################################################################@##########

    def _ensure_cursor_row_visible(self, visible_rows: int) -> None:
        """Adjust vertical scroll to keep cursor row (in logical lines) visible."""
        max_scroll = max(0, self.buffer.line_count - visible_rows)
        self._scroll_row = max(0, min(self._scroll_row, max_scroll))

        if self.buffer.cursor_row < self._scroll_row:
            self._scroll_row = self.buffer.cursor_row
        elif self.buffer.cursor_row >= self._scroll_row + visible_rows:
            self._scroll_row = self.buffer.cursor_row - visible_rows + 1

        self._scroll_row = max(0, min(self._scroll_row, max_scroll))

    def _scrollbar_column(self, *, total_rows: int, visible_rows: int, row: int) -> str:
        """Return scrollbar character ('█' thumb, '░' track, or ' ' if no scroll needed) for a row."""
        if total_rows <= visible_rows:
            return " "

        thumb_size = max(1, (visible_rows * visible_rows) // max(1, total_rows))
        track_space = max(1, visible_rows - thumb_size)
        max_scroll = max(1, total_rows - visible_rows)
        thumb_start = (self._scroll_row * track_space) // max_scroll

        if thumb_start <= row < thumb_start + thumb_size:
            return "█"
        return "░"

    ################################################################@##########
    # INTERNAL: Rendering (Horizontal-Scroll Mode)
    ################################################################@##########

    def _render_body_scroll(self, body_width: int, visible_rows: int, display_lines: tuple[str, ...]) -> Table:
        """Render with per-line horizontal scrolling and optional vertical scrollbar."""
        total_rows = len(display_lines)

        self._ensure_cursor_row_visible(visible_rows)
        start = self._scroll_row
        end = min(total_rows, start + visible_rows)

        show_scrollbar = total_rows > visible_rows
        content_width = max(1, body_width - (1 if show_scrollbar else 0))

        table = Table.grid()
        table.add_column(width=content_width, style=_current_input_style(self.styles, self.is_active))
        if show_scrollbar:
            table.add_column(width=1, style=_current_input_style(self.styles, self.is_active))

        buffer_style = TextBufferStyle(
            caret_style=self.styles.caret_style,
            caret_mode=self.styles.caret_mode,
        )

        for viewport_row in range(visible_rows):
            source_row = start + viewport_row
            if source_row < end:
                value = display_lines[source_row]
                cursor_col = self.buffer.cursor_col if source_row == self.buffer.cursor_row else None
                line = self.buffer._render_line_with_viewport(
                    value,
                    cursor_col=cursor_col,
                    show_caret=self.is_active,
                    styles=buffer_style,
                    width=content_width,
                )
            else:
                line = Text("")

            if show_scrollbar:
                table.add_row(
                    line,
                    Text(
                        self._scrollbar_column(
                            total_rows=total_rows,
                            visible_rows=visible_rows,
                            row=viewport_row,
                        ),
                    ),
                )
            else:
                table.add_row(line)

        return table

    ################################################################@##########
    # INTERNAL: Rendering (Wrap Mode) - Line Segment and Visual Row Builders
    ################################################################@##########

    def _build_line_segments(
        self,
        line: str,
        content_width: int,
    ) -> list[tuple[int, int, int, str]]:
        """Return wrapped segments as (start_col, end_col, next_col, text)."""
        if content_width <= 0:
            return [(0, 0, 0, "")]
        if line == "":
            return [(0, 0, 0, "")]

        segments: list[tuple[int, int, int, str]] = []
        start = 0
        length = len(line)

        while start < length:
            remaining = length - start
            if remaining <= content_width:
                end = length
                segments.append((start, end, end, line[start:end]))
                break

            window = line[start : start + content_width]
            break_at = window.rfind(" ")
            if break_at > 0:
                break_col = start + break_at
                end = break_col
                while end > start and line[end - 1] == " ":
                    end -= 1

                next_col = break_col
                while next_col < length and line[next_col] == " ":
                    next_col += 1
                segment_text = line[start:end]
                segments.append((start, end, next_col, segment_text))
                start = next_col
                continue

            end = start + content_width
            segments.append((start, end, end, line[start:end]))
            start = end

        if not segments:
            segments.append((0, 0, 0, ""))
        return segments

    def _resolve_visual_home_end(self, line: str, content_width: int) -> tuple[int, int]:
        """Return visual-row home/end columns for current cursor position."""
        segments = self._build_line_segments(line, content_width)
        index, _ = self._resolve_cursor_segment(segments, self.buffer.cursor_col)
        start, end, _, _ = segments[index]
        return start, end

    def _resolve_cursor_segment(
        self,
        segments: list[tuple[int, int, int, str]],
        col: int,
    ) -> tuple[int, int]:
        """Return (segment_index, visual_col_in_segment) for a logical column."""
        for index, (start, end, next_col, text) in enumerate(segments):
            if col < end:
                return index, col - start
            if col == end:
                return index, len(text)
            if end < col < next_col:
                return index, len(text)

        last_index = len(segments) - 1
        return last_index, len(segments[last_index][3])

    def _resolve_cursor_wrapped_row(self, rows: list[_WrappedRow], col: int) -> tuple[int, int]:
        """Return (row_index, visual_col_in_row) for a logical column."""
        segments = [(row.start, row.end, row.next_col, row.text) for row in rows]
        return self._resolve_cursor_segment(segments, col)

    def _build_visual_rows(
        self,
        logical_lines: tuple[str, ...],
        content_width: int,
    ) -> tuple[list[str], int, int]:
        """Expand logical lines into wrapped visual rows.

        Returns (visual_lines, cursor_visual_row, cursor_visual_col).
        """
        visual_lines: list[str] = []
        cursor_visual_row = 0
        cursor_visual_col = 0

        for logical_row, line in enumerate(logical_lines):
            row_start = len(visual_lines)
            segments = self._build_line_segments(line, content_width)
            for _, _, _, text in segments:
                visual_lines.append(text)

            if logical_row == self.buffer.cursor_row:
                segment_index, visual_col = self._resolve_cursor_segment(
                    segments, self.buffer.cursor_col
                )
                cursor_visual_row = row_start + segment_index
                cursor_visual_col = visual_col

        return visual_lines, cursor_visual_row, cursor_visual_col

    ################################################################@##########
    # INTERNAL: Wrap Navigation Context and Caching
    ################################################################@##########

    def _current_body_space(self) -> _BodyRenderSpace:
        """Resolve current body space taking header/footer into account.
        
        Used by wrap navigation to compute wrap width consistently with render.
        """
        header = self._get_header_renderable() if self._show_label else None
        footer = self._get_footer_renderable() if self._show_footer else None
        _, body_space = self._frame_resolve_body_space(header=header, footer=footer)
        return body_space

    def _resolve_wrap_content_width(self) -> int:
        """Compute content width in wrap mode accounting for scrollbar.

        Matches the logic in _render_body so key handlers work on same geometry.
        """
        body_space = self._current_body_space()
        body_width = body_space.width

        render_width = max(1, body_width)
        content_width = max(1, render_width - 1)
        visual_lines, _, _ = self._build_visual_rows(self.buffer.lines, content_width)
        max_rows = max(1, body_space.height)
        visible_rows = min(len(visual_lines), max_rows) if self.height is None else max_rows
        visible_rows = max(1, visible_rows)
        if len(visual_lines) > visible_rows:
            render_width = max(1, body_width - 1)
            content_width = max(1, render_width - 1)
        return content_width

    def _build_visual_position_rows(
        self,
        logical_lines: tuple[str, ...],
        content_width: int,
    ) -> list[_WrappedRow]:
        """Build the full list of wrapped rows for cursor navigation.

        Returns list of _WrappedRow objects, each tracking its logical source and text bounds.
        """
        rows: list[_WrappedRow] = []
        for logical_row, line in enumerate(logical_lines):
            for start, end, next_col, text in self._build_line_segments(line, content_width):
                rows.append(
                    _WrappedRow(
                        logical_row=logical_row,
                        start=start,
                        end=end,
                        next_col=next_col,
                        text=text,
                    )
                )
        return rows

    def _get_wrap_navigation_context(self) -> tuple[int, list[_WrappedRow]]:
        """Return cached wrap geometry if still valid, or recompute and cache it.
        
        Avoids expensive layout recalculation on every key event.
        """
        lines = self.buffer.lines
        if (
            self._cached_wrap_content_width is not None
            and self._cached_wrap_rows
            and self._cached_wrap_lines == lines
        ):
            return self._cached_wrap_content_width, self._cached_wrap_rows

        content_width = self._resolve_wrap_content_width()
        rows = self._build_visual_position_rows(lines, content_width)
        return content_width, rows

    def _move_cursor_visual_row(
        self,
        direction: int,
        *,
        rows: list[_WrappedRow] | None = None,
    ) -> bool:
        """Move cursor up/down by visual wrapped row; returns True if moved."""
        lines = self.buffer.lines
        if not lines:
            return False

        if rows is None:
            _, rows = self._get_wrap_navigation_context()
        if not rows:
            return False

        current_row = self.buffer.cursor_row
        current_col = self.buffer.cursor_col

        current_index: int | None = None
        visual_col = 0
        for index, row in enumerate(rows):
            if row.logical_row != current_row:
                continue
            first_for_row = index
            last_for_row = index
            while (
                last_for_row + 1 < len(rows)
                and rows[last_for_row + 1].logical_row == current_row
            ):
                last_for_row += 1
            row_segments = rows[first_for_row : last_for_row + 1]
            segment_index, visual_col = self._resolve_cursor_wrapped_row(
                row_segments, current_col
            )
            current_index = first_for_row + segment_index
            break

        if current_index is None:
            # Fallback: use last visual row for current logical row.
            for index in range(len(rows) - 1, -1, -1):
                if rows[index].logical_row == current_row:
                    current_index = index
                    visual_col = len(rows[index].text)
                    break
        if current_index is None:
            return False

        target_index = current_index + direction
        if target_index < 0 or target_index >= len(rows):
            return False

        target_row = rows[target_index]
        target_col = target_row.start + min(visual_col, len(target_row.text))

        if target_row.logical_row == self.buffer.cursor_row and target_col == self.buffer.cursor_col:
            return False

        self.buffer.cursor_row = target_row.logical_row
        self.buffer.cursor_col = target_col
        return True

    ################################################################@##########
    # OVERRIDE: Rendering and Control Flow
    ################################################################@##########

    def _render_body(self, body_space: _BodyRenderSpace) -> Table:
        """Render the control body (dispatches to wrap or scroll mode)."""
        body_width = body_space.width
        max_rows = max(1, body_space.height)

        display_lines = self.buffer.lines

        if self.mask_text:
            mask = self.styles.mask_char[:1] or "•"
            display_lines = tuple(mask * len(line) for line in display_lines)

        if not self.wrap:
            visible_rows = (
                min(self.buffer.line_count, max_rows)
                if self.height is None
                else max_rows
            )
            visible_rows = max(1, visible_rows)
            self._last_body_height = visible_rows
            return self._render_body_scroll(body_width, visible_rows, display_lines)

        # Keep a dedicated caret gutter so end-of-line cursor stays visible.
        render_width = max(1, body_width)
        content_width = max(1, render_width - 1)
        visual_lines, cursor_visual_row, cursor_visual_col = self._build_visual_rows(
            display_lines, content_width
        )
        total_visual_rows = len(visual_lines)
        # Without a fixed height, grow with wrapped visual rows up to the limit.
        visible_rows = (
            min(total_visual_rows, max_rows)
            if self.height is None
            else max_rows
        )
        visible_rows = max(1, visible_rows)
        self._last_body_height = visible_rows
        show_scrollbar = total_visual_rows > visible_rows

        # If vertical scrollbar is needed, reserve a column for it and recompute.
        if show_scrollbar:
            render_width = max(1, body_width - 1)
            content_width = max(1, render_width - 1)
            visual_lines, cursor_visual_row, cursor_visual_col = self._build_visual_rows(
                display_lines, content_width
            )
            total_visual_rows = len(visual_lines)

        # Scroll to keep the cursor row visible (in visual-row units).
        max_scroll = max(0, total_visual_rows - visible_rows)
        self._scroll_row = max(0, min(self._scroll_row, max_scroll))
        if cursor_visual_row < self._scroll_row:
            self._scroll_row = cursor_visual_row
        elif cursor_visual_row >= self._scroll_row + visible_rows:
            self._scroll_row = cursor_visual_row - visible_rows + 1
        self._scroll_row = max(0, min(self._scroll_row, max_scroll))

        # Cache wrap geometry for key-navigation handlers.
        self._cached_wrap_content_width = content_width
        self._cached_wrap_rows = self._build_visual_position_rows(self.buffer.lines, content_width)
        self._cached_wrap_lines = self.buffer.lines

        table = Table.grid()
        table.add_column(width=render_width, style=_current_input_style(self.styles, self.is_active))
        if show_scrollbar:
            table.add_column(width=1, style=_current_input_style(self.styles, self.is_active))

        start = self._scroll_row
        end = min(total_visual_rows, start + visible_rows)

        for viewport_row in range(visible_rows):
            source_row = start + viewport_row
            if source_row < end:
                value = visual_lines[source_row]
                cell_cursor_col = cursor_visual_col if source_row == cursor_visual_row else None
                line = self.buffer._render_line(
                    value,
                    cursor_col=cell_cursor_col,
                    show_caret=self.is_active,
                    styles=TextBufferStyle(
                        caret_style=self.styles.caret_style,
                        caret_mode=self.styles.caret_mode,
                    ),
                )
            else:
                line = Text("")

            if show_scrollbar:
                table.add_row(
                    line,
                    Text(
                        self._scrollbar_column(
                            total_rows=total_visual_rows,
                            visible_rows=visible_rows,
                            row=viewport_row,
                        ),
                    ),
                )
            else:
                table.add_row(line)

        return table

    ################################################################@##########
    # OVERRIDE: Key Handling and Confirmation
    ################################################################@##########

    def _handle_key(self, key: str) -> str | None:
        """Handle special cases for multi-line input."""
        if key in self.keybindings.get("page_up", []):
            step = max(1, self._last_body_height - 1)
            before = self.buffer.snapshot()
            if self.wrap:
                _, rows = self._get_wrap_navigation_context()
                for _ in range(step):
                    if not self._move_cursor_visual_row(-1, rows=rows):
                        break
            else:
                for _ in range(step):
                    self.buffer.move_up()
            if self.buffer.snapshot() != before:
                self._notify_change()
            return None

        if key in self.keybindings.get("page_down", []):
            step = max(1, self._last_body_height - 1)
            before = self.buffer.snapshot()
            if self.wrap:
                _, rows = self._get_wrap_navigation_context()
                for _ in range(step):
                    if not self._move_cursor_visual_row(1, rows=rows):
                        break
            else:
                for _ in range(step):
                    self.buffer.move_down()
            if self.buffer.snapshot() != before:
                self._notify_change()
            return None

        if key in self.keybindings.get("tab", []):
            before = self.buffer.snapshot()
            self.buffer.insert_text("\t")
            if self.buffer.snapshot() != before:
                self._notify_change()
            return None

        normalized_key = key
        if key in self.keybindings.get("newline", []):
            normalized_key = "ENTER"
        elif key in self.keybindings.get("left", []):
            normalized_key = "LEFT_ARROW"
        elif key in self.keybindings.get("right", []):
            normalized_key = "RIGHT_ARROW"
        elif key in self.keybindings.get("up", []):
            normalized_key = "UP_ARROW"
        elif key in self.keybindings.get("down", []):
            normalized_key = "DOWN_ARROW"
        elif key in self.keybindings.get("home", []):
            normalized_key = "HOME"
        elif key in self.keybindings.get("end", []):
            normalized_key = "END"
        elif key in self.keybindings.get("backspace", []):
            normalized_key = "BACKSPACE"
        elif key in self.keybindings.get("delete", []):
            normalized_key = "DELETE"

        if key in self.keybindings.get("confirm", []) and key not in self.keybindings.get("newline", []):
            return "confirm"

        if self.wrap and normalized_key in {"UP_ARROW", "DOWN_ARROW"}:
            _, rows = self._get_wrap_navigation_context()
            before = self.buffer.snapshot()
            moved = self._move_cursor_visual_row(
                -1 if normalized_key == "UP_ARROW" else 1,
                rows=rows,
            )
            if moved and self.buffer.snapshot() != before:
                self._notify_change()
            return None

        if self.wrap and normalized_key in {"HOME", "END"}:
            content_width, _ = self._get_wrap_navigation_context()
            line = self.buffer.lines[self.buffer.cursor_row]
            visual_home, visual_end = self._resolve_visual_home_end(line, content_width)

            before = self.buffer.snapshot()
            self.buffer.cursor_col = visual_home if normalized_key == "HOME" else visual_end
            if self.buffer.snapshot() != before:
                self._notify_change()
            return None

        before = self.buffer.snapshot()
        if self.buffer.handle_key(normalized_key):
            if self.buffer.snapshot() != before:
                self._notify_change()
        return None

    def _confirm(self) -> bool:
        """Validate and confirm the text area value."""
        validation_error = self._validate()
        if validation_error:
            self._error_message = validation_error
            return False

        if not self._run_on_confirm(self.value):
            return False

        self.result = self.value
        self._error_message = None

        return True

    def _cancel(self) -> None:
        """Cancel the text area without returning a result."""
        self.result = None
