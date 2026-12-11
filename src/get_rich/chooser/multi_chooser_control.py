"""Multi-select chooser with checkboxes."""

from __future__ import annotations

from typing import Any, Callable, Iterable, Mapping, Sequence
from rich.console import Console
from rich.text import Text

from .chooser_control import Chooser
from .chooser_messages import ChooserMessages
from .chooser_styles import ChooserStyles


class MultiChooser(Chooser[tuple[list[str], list[int]] | tuple[None, None]]):
    """Several items from a list, with checkboxes.

    Space ticks the highlighted item and Enter confirms. `run()` returns
    `(choices, indices)`, or `(None, None)` if cancelled with Esc.
    `min_selected` and `max_selected` are checked when the user confirms.

    Example:
        >>> extras, indices = MultiChooser(choices=["Tests", "Docs", "CI"], min_selected=1).run()
    """

    SHOW_SELECTION_MARKERS = True
    SELECTED_MARKER = "☒"
    UNSELECTED_MARKER = "☐"
    SELECTED_MARKER_ASCII = "[x]"
    UNSELECTED_MARKER_ASCII = "[ ]"

    ################################################################@##########
    # INIT: __init__
    ################################################################@##########
    def __init__(
        self,
        *,
        choices: Iterable[str],
        min_selected: int | None = None,
        max_selected: int | None = None,
        selected_indices: list[int] | None = None,
        selected_values: list[str] | None = None,
        # enable_filtering is managed internally by MultiChooser
        # selected_index is replaced by selected_indices
        # selected_value is replaced by selected_values
        wrap_navigation: bool = True,
        messages: ChooserMessages | dict[str, Any] | None = None,
        console: Console | None = None,
        title_text: str | Text | None = None,
        header_text: str | Text | None = None,
        # footer_text is N/A for choosers
        height: int | None = None,
        max_height: int | None = None,
        width: int | None = None,
        min_width: int | None = None,
        max_width: int | None = None,
        transient: bool = True,
        cancellable: bool | None = None,
        keybindings: Mapping[str, Sequence[str]] | None = None,
        styles: ChooserStyles | dict[str, Any] | None = None,
        before_run: Callable[["MultiChooser"], None] | None = None,
        after_run: Callable[["MultiChooser"], None] | None = None,
        on_change: Callable[["MultiChooser"], None] | None = None,
        on_key: Callable[[str, "MultiChooser"], str | None] | None = None,
        on_confirm: Callable[..., bool | str] | None = None,
        should_confirm: Callable[["MultiChooser"], bool] | None = None,
    ) -> None:
        """Initialize a MultiChooser.

        Args:
            min_selected (int | None):
                Minimum number of selected items required to confirm.
            max_selected (int | None):
                Maximum number of selected items allowed to confirm.
            selected_indices (list[int] | None):
                Pre-selected choice indices.
            selected_values (list[str] | None):
                Pre-selected choice values.
        """
        super().__init__(
            choices=choices,
            title_text=title_text,
            header_text=header_text,
            height=height,
            max_height=max_height,
            width=width,
            min_width=min_width,
            max_width=max_width,
            wrap_navigation=wrap_navigation,
            styles=styles,
            messages=messages,
            console=console,
            transient=transient,
            cancellable=cancellable,
            keybindings=keybindings,
            before_run=before_run,
            after_run=after_run,
            on_change=on_change,
            on_key=on_key,
            on_confirm=on_confirm,
            should_confirm=should_confirm,
        )

        if selected_indices:
            for i in selected_indices:
                self.all_choices[i].is_selected = True
        if selected_values:
            for choice in self.all_choices:
                if str(choice.value) in selected_values:
                    choice.is_selected = True

        self.min_selected = min_selected
        self.max_selected = max_selected
        self.result = (None, None)
        self.footer_parts.insert(1, self.messages.toggle_instructions)

    ################################################################@##########
    # OVERRIDE: _key_hints
    ################################################################@##########
    def _key_hints(self) -> list[str]:
        return [self.messages.nav_instructions, self.messages.toggle_instructions]

    ################################################################@##########
    # INTERNAL: _selected_count
    ################################################################@##########
    def _selected_count(self) -> int:
        return sum(1 for choice in self.all_choices if choice.is_selected)

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########
    @property
    def value(self) -> tuple[list[str], list[int]] | tuple[None, None]:
        values: list[str] = []
        indices: list[int] = []
        for choice in self.all_choices:
            if choice.is_selected:
                values.append(str(choice.value))
                indices.append(choice.index)
        return (values, indices)

    ################################################################@##########
    # OVERRIDE: _handle_other_key
    ################################################################@##########
    def _handle_other_key(self, key: str) -> bool:
        """Handle select key to toggle selection of current item."""
        if key in self.keybindings.get("select", []):
            choice = self.highlighted_choice
            if choice is None:
                return False
            choice.is_selected = not choice.is_selected
            if self.on_change:
                self.on_change(self)
            return False
        return super()._handle_other_key(key)

    ################################################################@##########
    # OVERRIDE: _is_chosen
    ################################################################@##########
    def _is_chosen(self, choice: Chooser.Choice) -> bool:
        return choice.is_selected

    ################################################################@##########
    # OVERRIDE: _validate
    ################################################################@##########
    def _validate(self) -> str | None:
        """Validate that selected count meets constraints."""
        count = self._selected_count()
        min_sel = self.min_selected
        max_sel = self.max_selected

        if min_sel is not None and max_sel is not None:
            if count < min_sel or count > max_sel:
                return self.messages.range_selected_error.format(
                    min=min_sel, max=max_sel
                )
            return None

        if min_sel is not None and count < min_sel:
            return self.messages.min_selected_error.format(min=min_sel)

        if max_sel is not None and count > max_sel:
            return self.messages.max_selected_error.format(max=max_sel)

        return None

    ################################################################@##########
    # OVERRIDE: _set_confirmed_result
    ################################################################@##########
    def _set_confirmed_result(self) -> None:
        self.result = self.value
