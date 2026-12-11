from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Mapping

from rich.console import Console, RenderableType
from rich.table import Table
from rich.text import Text

from ..base_control import BaseControl, _BodyRenderSpace
from ..chooser.chooser_styles import ChooserStyles
from .confirm_messages import (
    ConfirmMessages,
    _ConfirmMessages,
    _merge_confirm_messages,
)
from .confirm_styles import ConfirmStyles, _ConfirmStyles, _merge_confirm_styles


class Confirm(BaseControl[tuple[str, int] | tuple[None, None]]):
    """One of a row of answers after a prompt, such as Yes / No.

    `run()` returns `(choice, index)`, or `(None, None)` if cancelled (only
    possible with `cancellable=True`). Left and Right, or Tab, move between
    the choices.

    Example:
        >>> answer, index = Confirm(prompt="Delete?", choices=["Yes", "No"], default_index=1).run()
    """

    # Answer the question: Esc doesn't cancel unless cancellable=True.
    CANCELLABLE = False
    DEFAULT_KEYBINDINGS: dict[str, Sequence[str]] = {
        "left": ["LEFT_ARROW", "UP_ARROW", "SHIFT_TAB"],
        "right": ["RIGHT_ARROW", "DOWN_ARROW", "TAB"],
        "home": ["HOME"],
        "end": ["END"],
        "confirm": ["ENTER"],
        "cancel": ["ESC"],
    }

    ################################################################@##########
    # INIT: __init__
    ################################################################@##########
    def __init__(
        self,
        *,
        prompt: str = "",
        choices: Sequence[str],
        default_index: int = 0,
        wrap_navigation: bool = True,
        messages: ConfirmMessages | dict[str, Any] | None = None,
        console: Console | None = None,
        title_text: str | Text | None = None,
        header_text: str | Text | None = None,
        footer_text: str | Text | None = None,
        # height is managed internally by Confirm (always one-row body)
        # max_height is managed internally by Confirm (always one-row body)
        width: int | None = None,
        min_width: int | None = None,
        max_width: int | None = None,
        transient: bool = True,
        cancellable: bool | None = None,
        keybindings: Mapping[str, Sequence[str]] | None = None,
        styles: ConfirmStyles | ChooserStyles | dict[str, Any] | None = None,
        # minimum_body_height is managed internally by Confirm
        before_run: Callable[["Confirm"], None] | None = None,
        after_run: Callable[["Confirm"], None] | None = None,
        on_change: Callable[["Confirm"], None] | None = None,
        on_key: Callable[[str, "Confirm"], str | None] | None = None,
        on_confirm: Callable[..., bool | str] | None = None,
        should_confirm: Callable[["Confirm"], bool] | None = None,
    ) -> None:
        """Initialize a Confirm control.

        Args:
            prompt (str):
                Prompt text rendered before choices. Include any prompt marker
                characters directly in this string. Hidden inside a Dialog
                that labels the control.
            choices (Sequence[str]):
                Choice labels rendered horizontally. Labels support Rich markup.
            default_index (int):
                Initially highlighted choice index.
            wrap_navigation (bool):
                If True, horizontal navigation wraps around at the ends.
            messages (ConfirmMessages | dict[str, Any] | None):
                Optional footer message overrides.
        """
        if not choices:
            raise ValueError("Confirm requires at least one choice")
        if default_index < 0 or default_index >= len(choices):
            raise ValueError(
                f"default_index must be between 0 and {len(choices) - 1}, got {default_index}"
            )

        merged_styles = _merge_confirm_styles(styles)

        super().__init__(
            console=console,
            title_text=Text.from_markup(title_text)
            if isinstance(title_text, str) and title_text
            else title_text,
            header_text=header_text,
            footer_text=footer_text,
            width=width,
            min_width=min_width,
            max_width=max_width,
            styles=merged_styles,
            messages=messages,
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

        self.prompt_text = Text.from_markup(prompt)
        self.choices: list[Text] = [Text.from_markup(choice) for choice in choices]
        self.highlighted_index = default_index
        self.wrap_navigation = wrap_navigation

        self.styles: _ConfirmStyles = merged_styles
        self.messages: _ConfirmMessages = _merge_confirm_messages(messages)

        self.result = (None, None)

        self.footer_parts: list[str] = [
            self.messages.nav_instructions,
            self.messages.confirm_instructions,
        ]
        self.footer_parts = [part for part in self.footer_parts if part]

    ################################################################@##########
    # PROPERTY: highlighted_choice
    ################################################################@##########
    @property
    def highlighted_choice(self) -> Text:
        return self.choices[self.highlighted_index]

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########
    @property
    def value(self) -> tuple[str, int] | tuple[None, None]:
        if not self.choices:
            return (None, None)
        return (self.highlighted_choice.plain, self.highlighted_index)

    ################################################################@##########
    # INTERNAL: _notify_change
    ################################################################@##########
    def _notify_change(self) -> None:
        if self.on_change:
            self.on_change(self)

    ################################################################@##########
    # INTERNAL: _render_choice
    ################################################################@##########
    def _render_choice(self, choice: Text, *, is_highlighted: bool) -> Text:
        padding = " " * self.styles.choice_padding
        rendered = Text()

        # The arrows mark the cursor, so they show only while active; an
        # inactive control marks its answer with ( ) instead.
        if not is_highlighted:
            prefix, suffix = self.styles.unselected_prefix, self.styles.unselected_suffix
        elif self.is_active:
            prefix, suffix = self.styles.selected_prefix, self.styles.selected_suffix
        else:
            prefix, suffix = self.styles.inactive_selected_prefix, self.styles.inactive_selected_suffix
        choice_body = Text(prefix)
        choice_body.append(padding)
        choice_body.append_text(choice.copy())
        choice_body.append(padding)
        choice_body.append(suffix)
        choice_body.stylize(
            (
                self.styles.selection_style
                if self.is_active
                else self.styles.inactive_selection_style
            )
            if is_highlighted
            else self.styles.choice_style
        )
        rendered.append_text(choice_body)

        return rendered

    ################################################################@##########
    # OVERRIDE: _get_footer_renderable
    ################################################################@##########
    def _get_footer_renderable(self) -> RenderableType | None:
        if self.footer_text is not None:
            return super()._get_footer_renderable()
        return self._build_footer_text(
            footer_parts=self.footer_parts,
            footer_separator=self.messages.footer_separator,
        )

    ################################################################@##########
    # OVERRIDE: _render_body
    ################################################################@##########
    def _render_body(self, body_space: _BodyRenderSpace) -> Table:
        table = Table.grid(expand=self.width == 0)
        body_width = None
        if self.width is not None and self.width > 0:
            body_width = self.width - (4 if self.frame_styles.show_border else 0)
        if body_width is not None:
            table.add_column(width=body_width)
        else:
            table.add_column()

        line = Text(style=self.frame_styles.body_style)
        if self._show_label and self.prompt_text.plain:
            prompt = self.prompt_text.copy()
            prompt.stylize(self.styles.prompt_style)
            line.append_text(prompt)
            line.append(" ")

        for index, choice in enumerate(self.choices):
            if index > 0 and self.styles.choice_separator:
                line.append(self.styles.choice_separator)
            line.append_text(
                self._render_choice(choice, is_highlighted=index == self.highlighted_index)
            )

        table.add_row(line)
        return table

    ################################################################@##########
    # OVERRIDE: _key_hints
    ################################################################@##########
    def _key_hints(self) -> list[str]:
        return [self.messages.choose_instructions]

    ################################################################@##########
    # OVERRIDE: _handle_key
    ################################################################@##########
    def _handle_key(self, key: str) -> str | None:
        next_index = self.highlighted_index

        if key in self.keybindings.get("left", []):
            if self.highlighted_index > 0:
                next_index -= 1
            elif self.wrap_navigation:
                next_index = len(self.choices) - 1

        elif key in self.keybindings.get("right", []):
            if self.highlighted_index < len(self.choices) - 1:
                next_index += 1
            elif self.wrap_navigation:
                next_index = 0

        elif key in self.keybindings.get("home", []):
            next_index = 0

        elif key in self.keybindings.get("end", []):
            next_index = len(self.choices) - 1

        elif key in self.keybindings.get("confirm", []):
            return "confirm"

        if next_index != self.highlighted_index:
            self.highlighted_index = next_index
            self._notify_change()

        return None

    ################################################################@##########
    # OVERRIDE: _confirm
    ################################################################@##########
    def _confirm(self) -> bool:
        selected_value = self.highlighted_choice.plain

        if not self._run_on_confirm(selected_value, self.highlighted_index):
            return False

        self.result = (selected_value, self.highlighted_index)
        self._error_message = None
        return True

    ################################################################@##########
    # OVERRIDE: _cancel
    ################################################################@##########
    def _cancel(self) -> None:
        self.result = (None, None)
