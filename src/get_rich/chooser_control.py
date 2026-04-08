from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable, Sequence

from rich.console import Console, RenderableType
from rich.live import Live
from rich.table import Table
from rich.text import Text

from .base_control import BaseControl
from .key_reader import KeyReader
from .chooser_styles import ChooserStyles, _ChooserStyles, _merge_styles
from .chooser_messages import ChooserMessages, _ChooserMessages, _merge_messages
from .text_buffer import TextBuffer, TextBufferStyle


# TODO:
#   - Add support for multiple columns (automatic up to specified max_cols)
#   - Add tabular layouts using Craftable library with column defs and headers


class Chooser(BaseControl):
    """A scrollable inline chooser widget using Rich."""

    DEFAULT_KEYBINDINGS: dict[str, Sequence[str]] = {
        "up": ["UP_ARROW"],
        "down": ["DOWN_ARROW"],
        "confirm": ["ENTER"],
        "cancel": ["ESC", "CTRL_C"],
        "home": ["HOME"],
        "end": ["END"],
        "page_up": ["PAGE_UP"],
        "page_down": ["PAGE_DOWN"],
        "backspace": ["BACKSPACE"],
        "select": ["SPACE"],
    }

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

        def __eq__(self, other) -> bool:
            if isinstance(other, str):
                return str(self) == other
            if isinstance(other, Chooser.Choice):
                return self.value == other.value
            return False

    def __init__(
        self,
        *,
        choices: Iterable[str],
        title_text: str = "",
        header_text: str = "",
        height: int | None = None,
        max_height: int | None = None,
        width: int | None = None,
        selected_index: int | None = None,
        selected_value: str | None = None,
        wrap_navigation: bool = True,
        styles: ChooserStyles | dict[str, Any] | None = None,
        messages: ChooserMessages | dict[str, Any] | None = None,
        enable_filtering: bool = False,
        console: Console | None = None,
        transient: bool = True,
        keybindings: dict[str, Sequence[str]] | None = None,
        before_run: Callable[[], None] | None = None,
        after_run: Callable[[tuple[str, int] | None], None] | None = None,
        on_change: Callable[[], None] | None = None,
        on_key: Callable[[str], str | None] | None = None,
        on_confirm: Callable[[str, int], bool] | None = None,
        should_exit: Callable[[], bool] | None = None,
    ) -> None:
        """
        Initialize a Chooser.

        Args:
            choices (Iterable[str]):
                List of choice strings
            title_text (str):
                Title text displayed at the top of the chooser
            header_text (str):
                Header text displayed below the title
            height (int | None):
                Absolute height of the control including borders, title, header, and footer.
                If specified, will pad with blank rows to reach this height. None = auto-size.
            enable_filtering (bool):
                If True, enables text filtering functionality (default: False).
            max_height (int | None):
                Maximum height constraint without padding. None = use console height.
            width (int | None):
                Width of the chooser. None = auto-size to content (default),
                0 = expand to fill screen width, >0 = fixed width in columns.
            selected_index (int | None):
                Optional initial selected index
            selected_value (str | None):
                Optional initial selected value (overrides index if found)
            wrap_navigation (bool):
                If True, navigation wraps around at ends
            styles (ChooserStyles | dict[str, Any] | None):
                Optional styles overrides. See ChooserStyles for defaults.
            messages (ChooserMessages | dict[str, Any] | None):
                Optional messages overrides.
            keybindings (dict[str, Sequence[str]] | None):
                Optional key binding overrides merged with defaults.
                Available actions: ``up``, ``down`` — navigate;
                ``home``, ``end`` — jump to first/last item;
                ``page_up``, ``page_down`` — scroll by one page;
                ``confirm`` — confirm selection; ``cancel`` — exit
                (transient only); ``backspace`` — delete filter character;
                ``select`` — toggle selection (MultiChooser only).
        """
        super().__init__(
            console=console,
            transient=transient,
            keybindings=keybindings,
            before_run=before_run,
            after_run=after_run,
            on_change=on_change,
            on_key=on_key,
            on_confirm=on_confirm,
            should_exit=should_exit,
        )

        self.all_choices: list[Chooser.Choice] = []
        for i, choice in enumerate(choices):
            value = Text.from_markup(choice)
            self.all_choices.append(Chooser.Choice(i, value))

        self.styles: _ChooserStyles = _merge_styles(styles)
        self.title_text: Text = Text.from_markup(title_text) if title_text else None
        self.header_text: Text = (
            Text.from_markup(header_text, style=self.styles.header_style)
            if header_text
            else None
        )
        self.height: int | None = height
        self.max_height: int | None = max_height
        self.width: int | None = width
        self.messages: _ChooserMessages = _merge_messages(messages)

        # Filtering attributes
        self.enable_filtering: bool = enable_filtering
        self._filter_buffer = TextBuffer(multiline=False)
        self.filtered_choices: list[Chooser.Choice] = []

        self._highlighted_index: int = 0
        self._highlighted_choice: Chooser.Choice | None = None
        self.on_confirm: Callable[[str, int], bool] | None = on_confirm
        self.result: tuple[str, int] | tuple[None, None] | None = None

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
    # VIRTUAL: _validate_selection
    ################################################################@##########
    def _validate_selection(self) -> str | None:
        """Validate the current selection. Return error message or None.

        Override in subclasses to add validation logic.
        """
        return None

    ################################################################@##########
    # VIRTUAL: _handle_other_key
    ################################################################@##########
    def _handle_other_key(self, key: str) -> bool:
        """Handle any remaining keys. Can be overridden by subclasses."""
        return False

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
    # VIRTUAL: _render_header
    ################################################################@##########
    def _render_header(self, table: Table) -> None:
        """Render header line if applicable. Can be overridden by subclasses."""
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
    # VIRTUAL: _render_footer
    ################################################################@##########
    def _get_footer_renderable(
        self, display_choices: list[Chooser.Choice]
    ) -> RenderableType | None:
        """Build footer content. Can be overridden by subclasses."""
        return self._frame_build_footer_text(
            footer_parts=self.footer_parts,
            footer_separator=self.messages.footer_separator,
            footer_style=self.styles.footer_style,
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
        if choice.is_highlighted:
            caret = self.styles.selection_caret
            choice_text = Text.from_markup(
                f"{caret} {choice.value.markup}",
                style=self.styles.selection_style,
            )
            return choice_text, self.styles.body_style
        else:
            choice_text = Text.from_markup(f"  {choice.value.markup}")
            return choice_text, self.styles.body_style

    ################################################################@##########
    # UTILITY: _render
    ################################################################@##########
    def _render(self) -> RenderableType:
        display_choices = self._get_display_choices()

        if display_choices and self.highlighted_choice in display_choices:
            self._highlighted_index = display_choices.index(self.highlighted_choice)
        else:
            self._highlighted_index = 0

        layout = self._frame_resolve_layout(
            width=self.width,
            show_border=self.styles.show_border,
            title=self.title_text,
            header_location=self.styles.header_location,
        )

        # Create and populate the choices table
        choices_table = Table(
            style=self.styles.body_style,
            padding=self.styles.option_padding,
            collapse_padding=True,
            show_edge=False,
            show_header=False,
            expand=layout.expand,
            min_width=layout.title_width,
        )
        choices_table.add_column(width=layout.body_width, no_wrap=True)

        self._render_header(choices_table)

        # Calculate visible window for scrolling
        # Pass current row count so we know what's already in the table
        max_items = self._visible_count(display_choices, choices_table.row_count)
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

        return self._frame_render(
            choices_table,
            layout=layout,
            title=self.title_text,
            header=self.header_text,
            footer=self._get_footer_renderable(display_choices),
            height=self.height,
            body_style=self.styles.body_style,
            header_style=self.styles.header_style,
            border_style=self.styles.border_style,
            error_style=self.styles.error_style,
            error_mode=self.styles.error_mode,
            show_border=self.styles.show_border,
            width=self.width,
        )

    ################################################################@##########
    # UTILITY: _visible_count
    ################################################################@##########
    def _visible_count(
        self,
        display_choices: list[Chooser.Choice] | None = None,
        table_rows_so_far: int = 0,
    ) -> int:
        """Calculate the number of visible item slots based on absolute height constraints.

        Args:
            display_choices: List of choices to display
            table_rows_so_far: Number of rows already in the table (title, header, etc.)
        """
        if display_choices is None:
            display_choices = self._get_display_choices()

        # Determine the maximum absolute height
        if self.height is not None:
            absolute_height = self.height
        elif self.max_height is not None:
            absolute_height = self.max_height
        else:
            absolute_height = self.console.height

        # Calculate available rows for items
        available_rows = absolute_height

        # Subtract borders if enabled
        if self.styles.show_border:
            available_rows -= 2

        # Subtract rows already in the table (title, header text, filter row, etc.)
        available_rows -= table_rows_so_far

        # Subtract 1 for footer if present
        if self.footer_parts and any(self.footer_parts):
            available_rows -= 1

        # Add a safety-net size to ensure there's enough room for the items
        # and scrolling if needed.
        if len(display_choices) > available_rows:
            available_rows = max(available_rows, self.MIN_VISIBLE_WHEN_SCROLLING)
            available_rows = min(len(display_choices), available_rows)

        return max(1, available_rows)

    ################################################################@##########
    # UTILITY: _filter_choices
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

        # Adjust filtered index to match selected choice
        display_choices = self._get_display_choices()
        if self.highlighted_choice and self.highlighted_choice in display_choices:
            pass
        elif display_choices:
            self.highlighted_choice = display_choices[0]
        else:
            self.highlighted_choice = None

    ################################################################@##########
    # INTERNAL: _choose
    ################################################################@##########
    def _choose(self, reader: KeyReader) -> bool:
        """Run the main event loop until user confirms or cancels.

        Returns:
            True if user confirmed selection, False if cancelled.
        """
        with Live(
            self._render(),
            console=self.console,
            transient=self.transient,
            auto_refresh=False,
        ) as live:
            while True:
                # Check if we should exit early via shared base logic
                if self._should_exit_now():
                    return False

                key = reader.read_key()

                # Ignore empty keys (unrecognized sequences, etc.)
                if not key:
                    continue

                # If an error overlay is active, clear it on any key press and re-render
                if self._error_message:
                    self._error_message = None
                    live.update(self._render())
                    live.refresh()
                    continue

                # Shared on_key interception pipeline
                intercepted = self._intercept_key(key)
                if intercepted is None:
                    live.update(self._render())
                    live.refresh()
                    continue
                key = intercepted

                # Shared transient-aware cancel handling
                common_action = self._handle_common_key(key)
                if common_action == "cancel":
                    return False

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
                    return True

                else:
                    if self._handle_filter_key(key):
                        update_choice = False
                    elif self._handle_other_key(key):
                        return True
                    else:
                        update_choice = False

                if display_choices and update_choice:
                    self.highlighted_choice = display_choices[self._highlighted_index]

                live.update(self._render())
                live.refresh()

    ################################################################@##########
    # PUBLIC: run
    ################################################################@##########
    def run(
        self, *, reader: KeyReader | None = None
    ) -> tuple[str, int] | tuple[None, None]:
        """Run the chooser and return the selected value and index."""
        if self.before_run:
            self.before_run(self)

        self._prepare_choices()

        with reader or self._get_reader() as key_reader:
            while True:
                confirmed = self._choose(key_reader)

                if not confirmed:
                    self.result = (None, None)
                    break

                # Validate selection
                error = self._validate_selection()
                if error:
                    self._error_message = error
                    continue

                # Call confirmation hook if present
                if self.on_confirm:
                    if not self.on_confirm(self):
                        # Hook wants to continue
                        self._prepare_choices()
                        continue

                # All good - set result and return
                choice = self.highlighted_choice
                if choice is None:
                    self.result = (None, None)
                else:
                    self.result = (str(choice.value), choice.index)
                break

        if self.after_run:
            self.after_run(self)

        return self.result  # type: ignore[return-value]
