from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Iterable, Mapping, Sequence, TypeVar, cast

from rich.console import Console, RenderableType
from rich.table import Table
from rich.text import Text

from ..base_control import BaseControl, _BodyRenderSpace
from ..text_buffer import TextBuffer, TextBufferStyle
from .chooser_messages import ChooserMessages, _ChooserMessages, _merge_messages
from .chooser_styles import ChooserStyles, _ChooserStyles, _merge_styles


if TYPE_CHECKING:
    from typing_extensions import Self
    from typing_extensions import TypeVar as _TypeVarWithDefault

    # Chooser's result type; subclasses like MultiChooser and FileChooser narrow it.
    # The default lets type checkers treat a plain `Chooser(...)` as
    # `Chooser[tuple[str, int] | tuple[None, None]]`.
    ChooserResultT = _TypeVarWithDefault(
        "ChooserResultT",
        default=tuple[str, int] | tuple[None, None],
    )
else:
    ChooserResultT = TypeVar("ChooserResultT")


class Chooser(BaseControl[ChooserResultT]):
    """One item from a list that scrolls.

    `run()` returns `(choice, index)`, or `(None, None)` if cancelled with
    Esc. Choices may contain Rich markup; the returned value is the plain
    text. `enable_filtering=True` narrows the list as the user types.

    Example:
        >>> color, index = Chooser(choices=["Red", "Green", "Blue"]).run()
    """

    DEFAULT_KEYBINDINGS: dict[str, Sequence[str]] = {
        "up": ["UP_ARROW"],
        "down": ["DOWN_ARROW"],
        "confirm": ["ENTER"],
        "cancel": ["ESC"],
        "home": ["HOME"],
        "end": ["END"],
        "page_up": ["PAGE_UP"],
        "page_down": ["PAGE_DOWN"],
        "backspace": ["BACKSPACE"],
        "select": ["SPACE"],
    }

    # Defaults for the selection-marker styles, used when they're None.
    SHOW_SELECTION_MARKERS = False
    SELECTED_MARKER = "●"
    UNSELECTED_MARKER = "○"
    SELECTED_MARKER_ASCII = "(*)"
    UNSELECTED_MARKER_ASCII = "( )"

    SCROLL_TOP_OFFSET = 3
    MIN_VISIBLE_WHEN_SCROLLING = SCROLL_TOP_OFFSET + 2

    @dataclass
    class Choice:
        index: int
        value: Text
        is_highlighted: bool = False  # Currently selected/cursor position
        is_selected: bool = False  # For MultiChooser - checked/selected state
        shortcut_key: str | None = None  # For ShortcutChooser - shortcut key to display

        def __str__(self) -> str:
            return str(self.value)

        def __eq__(self, other: object) -> bool:
            if isinstance(other, str):
                return str(self) == other
            if isinstance(other, Chooser.Choice):
                return self.value == other.value
            return False

    def __init__(
        self,
        *,
        choices: Iterable[str],
        enable_filtering: bool = False,
        selected_index: int | None = None,
        selected_value: str | None = None,
        wrap_navigation: bool = True,
        messages: ChooserMessages | dict[str, Any] | None = None,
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
        styles: ChooserStyles | dict[str, Any] | None = None,
        # minimum_body_height is managed internally by Chooser
        before_run: Callable[[Self], None] | None = None,
        after_run: Callable[[Self], None] | None = None,
        on_change: Callable[[Self], None] | None = None,
        on_key: Callable[[str, Self], str | None] | None = None,
        on_confirm: Callable[..., bool | str] | None = None,
        should_confirm: Callable[[Self], bool] | None = None,
    ) -> None:
        """
        Initialize a Chooser.

        Args:
            choices (Iterable[str]):
                List of choice strings
            enable_filtering (bool):
                If True, enables in-control text filtering.
            selected_index (int | None):
                Optional initial selected index
            selected_value (str | None):
                Optional initial selected value (overrides index if found)
            wrap_navigation (bool):
                If True, navigation wraps around at ends
            messages (ChooserMessages | dict[str, Any] | None):
                Optional messages overrides.
        """
        merged_styles = _merge_styles(styles)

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
            styles=merged_styles,
            messages=messages,
            transient=transient,
            cancellable=cancellable,
            keybindings=keybindings,
            minimum_body_height=self.MIN_VISIBLE_WHEN_SCROLLING,
            before_run=before_run,
            after_run=after_run,
            on_change=on_change,
            on_key=on_key,
            on_confirm=on_confirm,
            should_confirm=should_confirm,
        )

        self.all_choices: list[Chooser.Choice] = []
        for i, choice_text in enumerate(choices):
            self.all_choices.append(Chooser.Choice(i, Text.from_markup(choice_text)))

        self.styles: _ChooserStyles = merged_styles
        self.messages: _ChooserMessages = _merge_messages(messages)

        # Filtering attributes
        self.enable_filtering: bool = enable_filtering
        self._filter_buffer = TextBuffer(multiline=False)
        self.filtered_choices: list[Chooser.Choice] = []

        self._highlighted_index: int = 0
        self._highlighted_choice: Chooser.Choice | None = None
        self.result = cast(ChooserResultT, (None, None))
        self._last_body_height: int = -1

        self.wrap_navigation = wrap_navigation

        # Footer parts for flexible footer rendering
        self.footer_parts: list[str] = [
            self.messages.nav_instructions,
            self.messages.confirm_instructions,
        ]

        # PRE-select choices if requested
        if selected_index is not None and 0 <= selected_index < len(self.all_choices):
            self.highlighted_choice = self.all_choices[selected_index]
        elif selected_value:
            for i, choice in enumerate(self.all_choices):
                if choice.value.plain.lower() == selected_value.lower():
                    self.highlighted_choice = choice
                    break

    ################################################################@##########
    # PROPERTY: filter_text
    ################################################################@##########
    @property
    def filter_text(self) -> str:
        return self._filter_buffer.value

    @filter_text.setter
    def filter_text(self, value: str) -> None:
        self._filter_buffer.value = value

    ################################################################@##########
    # PROPERTY: highlighted_choice
    ################################################################@##########
    @property
    def highlighted_choice(self) -> Chooser.Choice | None:
        """Get the currently highlighted choice."""
        return self._highlighted_choice

    @highlighted_choice.setter
    def highlighted_choice(self, choice: Chooser.Choice | None) -> None:
        """Set the highlighted choice and update is_highlighted flags."""
        # Clear is_highlighted on old choice
        if self._highlighted_choice is not None:
            self._highlighted_choice.is_highlighted = False
        # Set is_highlighted on new choice
        if choice is not None:
            choice.is_highlighted = True
        self._highlighted_choice = choice
        if self.on_change:
            self.on_change(self)

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########
    @property
    def value(self) -> ChooserResultT:
        choice = self.highlighted_choice
        if choice is None:
            return cast(ChooserResultT, (None, None))
        return cast(ChooserResultT, (str(choice.value), choice.index))

    ################################################################@##########
    # VIRTUAL: _get_display_choices
    ################################################################@##########
    def _get_display_choices(self) -> list[Chooser.Choice]:
        """Get the list of choices to display. Can be overridden by subclasses."""
        if self.enable_filtering:
            return self.filtered_choices
        return self.all_choices

    ################################################################@##########
    # VIRTUAL: _prepare_choices
    ################################################################@##########
    def _prepare_choices(self) -> None:
        """Prepare choices for display. Can be overridden by subclasses for filtering."""
        if self.enable_filtering:
            self._filter_choices()
        elif not self.highlighted_choice:
            if self.all_choices:
                self.highlighted_choice = self.all_choices[0]
            else:
                self.highlighted_choice = None

    ################################################################@##########
    # VIRTUAL: _handle_other_key
    ################################################################@##########
    def _handle_other_key(self, key: str) -> bool:
        """Handle any remaining keys. Can be overridden by subclasses."""
        return False

    ################################################################@##########
    # OVERRIDE: _intercept_key
    ################################################################@##########
    def _intercept_key(self, key: str) -> str | None:
        """Esc first clears typed filter text; only the next Esc cancels."""
        intercepted = super()._intercept_key(key)
        if intercepted in self.keybindings.get("cancel", []) and self.filter_text:
            self.filter_text = ""
            self._filter_choices()
            return None
        return intercepted

    ################################################################@##########
    # INTERNAL: _handle_filter_key
    ################################################################@##########
    def _handle_filter_key(self, key: str) -> bool:
        if not self.enable_filtering:
            return False

        normalized_key = key
        if key in self.keybindings.get("backspace", []):
            normalized_key = "BACKSPACE"
        elif key in self.keybindings.get("home", []):
            normalized_key = "HOME"
        elif key in self.keybindings.get("end", []):
            normalized_key = "END"
        elif key in self.keybindings.get("up", []):
            normalized_key = "UP_ARROW"
        elif key in self.keybindings.get("down", []):
            normalized_key = "DOWN_ARROW"

        previous_value = self.filter_text
        previous_snapshot = self._filter_buffer.snapshot()
        consumed = self._filter_buffer.handle_key(normalized_key)
        if not consumed:
            return False

        if self.filter_text != previous_value:
            self._filter_choices()
        elif self._filter_buffer.snapshot() != previous_snapshot:
            if self.on_change:
                self.on_change(self)
        return True

    ################################################################@##########
    # VIRTUAL: _render_body_top_row
    ################################################################@##########
    def _render_body_top_row(self, table: Table) -> None:
        """Render body-top metadata row(s), such as filtering UI."""
        if self.enable_filtering:
            display_choices = self._get_display_choices()
            total_items = len(self.all_choices)
            displayed_items = len(display_choices)
            count_text = f"({displayed_items}/{total_items})"

            filter_label = Text.from_markup(self.messages.filter_label)
            filter_display = self._filter_buffer.render(
                prefix=filter_label,
                styles=TextBufferStyle(
                    input_style=self.styles.filter_input.input_style,
                    caret_style=self.styles.filter_input.caret_style,
                    caret_mode=self.styles.filter_input.caret_mode,
                ),
            )

            # Create a table to right-align the count
            header_table = Table.grid(expand=True)
            header_table.add_column(ratio=1)
            header_table.add_column(justify="right", width=len(count_text) + 1)
            header_table.add_row(filter_display, count_text)

            table.add_row(header_table)

    ################################################################@##########
    def _selection_style(self) -> str:
        """The highlight for the control's state: active or inactive."""
        if self.is_active:
            return self.styles.selection_style
        return self.styles.inactive_selection_style

    ################################################################@##########
    # OVERRIDE: _key_hints
    ################################################################@##########
    def _key_hints(self) -> list[str]:
        return [self.messages.nav_instructions]

    ################################################################@##########
    # VIRTUAL: _get_footer_renderable
    ################################################################@##########
    def _get_footer_renderable(self) -> RenderableType | None:
        """Build footer content. Can be overridden by subclasses."""
        if self.footer_text is not None:
            return super()._get_footer_renderable()
        return self._build_footer_text(
            footer_parts=self.footer_parts,
            footer_separator=self.messages.footer_separator,
        )

    ################################################################@##########
    # VIRTUAL: _render_choice_row
    ################################################################@##########
    def _render_choice_row(self, choice: Choice) -> tuple[Text, str]:
        """Render a single choice row. Override to customize display.

        Args:
            choice: The choice to render (contains all state: is_highlighted, is_selected, etc.)

        Returns:
            tuple of (Text to display, style for the row)
        """
        styles = self.styles
        show_markers = (
            self.SHOW_SELECTION_MARKERS
            if styles.show_selection_markers is None
            else styles.show_selection_markers
        )
        chosen = self._is_chosen(choice)

        # The caret marks the cursor, so it shows only while active. When
        # inactive, the markers show the answer; without them, the caret stays
        # on it so the answer never rests on the highlight style alone.
        caret = styles.selection_caret
        show_caret = choice.is_highlighted and (self.is_active or not show_markers)
        row = Text(caret if show_caret else " " * Text(caret).cell_len)
        row.append(" ")

        if show_markers:
            ascii_fallback = (
                self.console.legacy_windows
                or not self.console.encoding.lower().startswith("utf")
            )
            default_selected = self.SELECTED_MARKER_ASCII if ascii_fallback else self.SELECTED_MARKER
            default_unselected = (
                self.UNSELECTED_MARKER_ASCII if ascii_fallback else self.UNSELECTED_MARKER
            )
            selected = default_selected if styles.selected_marker is None else styles.selected_marker
            unselected = (
                default_unselected if styles.unselected_marker is None else styles.unselected_marker
            )
            selected_text = Text(selected)
            unselected_text = Text(unselected)
            width = max(selected_text.cell_len, unselected_text.cell_len)
            marker_text = selected_text if chosen else unselected_text
            pad = max(0, width - marker_text.cell_len)
            row.append(marker_text.plain + (" " * (pad + 1)))

        row.append_text(self._choice_text(choice))
        # Returned as the table row's style, so the highlight also covers the
        # padding out to the control's full width, not just the text.
        if self.is_active and choice.is_highlighted:
            return row, f"{styles.body_style} {styles.selection_style}".strip()
        if not self.is_active and chosen:
            return row, f"{styles.body_style} {styles.inactive_selection_style}".strip()
        return row, styles.body_style

    ################################################################@##########
    # VIRTUAL: _choice_text
    ################################################################@##########
    def _choice_text(self, choice: Choice) -> Text:
        """The choice's own text, without caret or marker. Override to decorate it."""
        return choice.value.copy()

    ################################################################@##########
    # VIRTUAL: _is_chosen
    ################################################################@##########
    def _is_chosen(self, choice: Choice) -> bool:
        """Whether the choice is part of the answer: the highlighted one, for a Chooser."""
        return choice.is_highlighted

    ################################################################@##########
    # OVERRIDE: _render_body
    ################################################################@##########
    def _render_body(self, body_space: _BodyRenderSpace) -> Table:
        display_choices = self._get_display_choices()

        if display_choices and self.highlighted_choice is not None:
            match_idx = next(
                (i for i, c in enumerate(display_choices) if c is self.highlighted_choice),
                None,
            )
            self._highlighted_index = match_idx if match_idx is not None else 0
        else:
            self._highlighted_index = 0

        self._last_body_height = body_space.height

        body_width = None
        if self.width is not None and self.width > 0:
            body_width = max(1, self.width - (4 if self.frame_styles.show_border else 0))

        title_width = (self.title_text.cell_len + 2) if self.title_text else 0

        # Create and populate the choices table. It always expands: Rich still
        # measures it at its natural width, so it doesn't make the chooser any
        # wider, but it fills the frame when a title, header or footer is wider.
        choices_table = Table(
            style=self.frame_styles.body_style,
            padding=self.styles.option_padding,
            collapse_padding=True,
            show_edge=False,
            show_header=False,
            expand=True,
        )
        # The title's minimum goes on the column: a table's own min_width also
        # caps how far Rich lets it expand, which cut the highlight short.
        choices_table.add_column(width=body_width, min_width=title_width or None, no_wrap=True)

        self._render_body_top_row(choices_table)

        # Calculate visible window for scrolling
        # Pass current row count so we know what's already in the table
        max_items = self._visible_count(
            display_choices,
            table_rows_so_far=choices_table.row_count,
            available_body_height=body_space.height,
        )
        total_items = len(display_choices)

        if total_items <= max_items:
            # Everything fits - no scrolling
            start = 0
            end = total_items
            show_up_arrow = show_down_arrow = False
        else:
            # Position selection SCROLL_TOP_OFFSET rows from top
            adjusted_top_offset = min(self.SCROLL_TOP_OFFSET, max_items // 2)
            start = max(0, self._highlighted_index - adjusted_top_offset)

            # Check if arrows will be needed and reserve rows for them
            show_up_arrow = start > 0
            show_down_arrow = (start + max_items) < total_items

            # a row for every True arrow -- int(true) = 1
            arrow_rows = int(show_up_arrow) + int(show_down_arrow)

            # When showing up arrow, skip an extra row so two items scroll under it.
            # Less awkward and more natural feeling.
            if show_up_arrow:
                start += 1

            # Calculate end, ensuring we don't scroll past the bottom
            choice_rows = max_items - arrow_rows
            start = min(start, total_items - choice_rows)
            end = start + choice_rows

        # Optionally render the scroll indicator at the top.
        if show_up_arrow:
            up_text = Text.from_markup(
                "  " + self.styles.scroll_indicator_up,
                style=self.styles.scroll_indicator_style,
            )
            choices_table.add_row(up_text)

        # Render each of the real choices.
        for i, choice in enumerate(display_choices[start:end]):
            choice_text, row_style = self._render_choice_row(choice)
            choices_table.add_row(choice_text, style=row_style)

        if show_down_arrow:
            down_text = Text.from_markup(
                "  " + self.styles.scroll_indicator_down,
                style=self.styles.scroll_indicator_style,
            )
            choices_table.add_row(down_text)
        return choices_table

    ################################################################@##########
    # INTERNAL: _visible_count
    ################################################################@##########
    def _visible_count(
        self,
        display_choices: list[Chooser.Choice] | None = None,
        table_rows_so_far: int = 0,
        available_body_height: int | None = None,
    ) -> int:
        """Calculate the number of visible item slots based on absolute height constraints.

        Args:
            display_choices: List of choices to display
            table_rows_so_far: Number of rows already in the body table before options.
        """
        if display_choices is None:
            display_choices = self._get_display_choices()

        if available_body_height is None:
            available_body_height = self._last_body_height

        if available_body_height == -1:
            return max(1, len(display_choices))

        available_rows = max(1, available_body_height - table_rows_so_far)

        # Add a safety-net size when scrolling is needed.
        if len(display_choices) > available_rows:
            available_rows = max(available_rows, self.minimum_body_height)
            available_rows = min(len(display_choices), available_rows)

        return max(1, available_rows)

    ################################################################@##########
    # INTERNAL: _filter_choices
    ################################################################@##########
    def _filter_choices(self) -> None:
        """Apply current filter to choices."""
        # If no filter text, show all choices
        if not self.filter_text:
            self.filtered_choices = self.all_choices
        else:
            # Apply text filter
            filter_lower = self.filter_text.lower()
            self.filtered_choices = [
                choice
                for choice in self.all_choices
                if filter_lower in choice.value.plain.lower()
            ]

        # Adjust filtered index to match selected choice (by identity so duplicate labels work)
        display_choices = self._get_display_choices()
        if self.highlighted_choice is not None and any(
            c is self.highlighted_choice for c in display_choices
        ):
            pass
        elif display_choices:
            self.highlighted_choice = display_choices[0]
        else:
            self.highlighted_choice = None

    ################################################################@##########
    # OVERRIDE: _handle_key
    ################################################################@##########
    def _handle_key(self, key: str) -> str | None:
        """Handle a single key press for chooser interaction."""
        display_choices = self._get_display_choices()
        update_choice = True

        if key in self.keybindings.get("up", []):
            if self._highlighted_index > 0:
                self._highlighted_index -= 1
            elif self.wrap_navigation and display_choices:
                self._highlighted_index = len(display_choices) - 1

        elif key in self.keybindings.get("down", []):
            if self._highlighted_index < len(display_choices) - 1:
                self._highlighted_index += 1
            elif self.wrap_navigation and display_choices:
                self._highlighted_index = 0

        elif key in self.keybindings.get("home", []):
            self._highlighted_index = 0

        elif key in self.keybindings.get("end", []):
            if display_choices:
                self._highlighted_index = len(display_choices) - 1

        elif key in self.keybindings.get("page_up", []):
            step = max(1, self._visible_count(display_choices) - 1)
            self._highlighted_index = max(0, self._highlighted_index - step)

        elif key in self.keybindings.get("page_down", []):
            if display_choices:
                step = max(1, self._visible_count(display_choices) - 1)
                self._highlighted_index = min(
                    len(display_choices) - 1,
                    self._highlighted_index + step,
                )

        elif key in self.keybindings.get("confirm", []):
            return "confirm"

        else:
            if self._handle_filter_key(key):
                update_choice = False
            elif self._handle_other_key(key):
                return "confirm"
            else:
                update_choice = False

        if display_choices and update_choice:
            self.highlighted_choice = display_choices[self._highlighted_index]

        return None

    def _prepare(self) -> None:
        self._prepare_choices()

    def _set_confirmed_result(self) -> None:
        self.result = self.value

    def _cancel(self) -> None:
        self.result = cast(ChooserResultT, (None, None))

    def _confirm(self) -> bool:
        error = self._validate()
        if error:
            self._error_message = error
            return False

        answer = self.value
        args = answer if isinstance(answer, tuple) else (answer,)
        if not self._run_on_confirm(*args):
            return False

        self._error_message = None
        self._set_confirmed_result()
        return True
