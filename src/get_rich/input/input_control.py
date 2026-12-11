from __future__ import annotations

from collections.abc import Callable, Sequence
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
from .input_messages import InputMessages, _InputMessages, _merge_input_messages
from .input_styles import InputStyles, _InputStyles, _merge_input_styles

ValidatorResult = bool | str | None
InputValidator = Callable[[str], ValidatorResult] | Callable[[str, "Input"], ValidatorResult]


class Input(BaseControl[str | None]):
    """A line of text after a prompt.

    `run()` returns the text, or None if cancelled (only possible with
    `cancellable=True`). `mask_text` hides a password, `max_length` limits
    it, `validators` check it, and `multiline=True` lets Ctrl+J add lines
    like a chat box.

    Example:
        >>> name = Input(prompt="Name", default_value="Ada").run()
    """

    # Answer the question: Esc doesn't cancel unless cancellable=True.
    CANCELLABLE = False
    DEFAULT_KEYBINDINGS: dict[str, Sequence[str]] = {
        "left": ["LEFT_ARROW"],
        "right": ["RIGHT_ARROW"],
        "home": ["HOME"],
        "end": ["END"],
        "backspace": ["BACKSPACE"],
        "delete": ["DELETE"],
        "newline": ["CTRL_J"],
        "confirm": ["ENTER"],
        "cancel": ["ESC"],
    }

    def __init__(
        self,
        *,
        prompt: str = "",
        default_value: str = "",
        mask_text: bool = False,
        multiline: bool = False,
        max_length: int | None = None,
        messages: InputMessages | dict[str, Any] | None = None,
        validators: InputValidator | Sequence[InputValidator] | None = None,
        console: Console | None = None,
        title_text: str | Text | None = None,
        header_text: str | Text | None = None,
        footer_text: str | Text | None = None,
        # height is managed internally by Input (always auto-sized)
        # max_height is managed internally by Input (always auto-sized)
        width: int | None = None,
        min_width: int | None = None,
        max_width: int | None = None,
        transient: bool = True,
        cancellable: bool | None = None,
        keybindings: Mapping[str, Sequence[str]] | None = None,
        styles: InputStyles | ChooserStyles | dict[str, Any] | None = None,
        # minimum_body_height is managed internally by Input
        before_run: Callable[["Input"], None] | None = None,
        after_run: Callable[["Input"], None] | None = None,
        on_change: Callable[["Input"], None] | None = None,
        on_key: Callable[[str, "Input"], str | None] | None = None,
        on_confirm: Callable[..., bool | str] | None = None,
        should_confirm: Callable[["Input"], bool] | None = None,
    ) -> None:
        """Initialize an Input control.

        Args:
            prompt (str):
                Prompt label shown before the editable value. Hidden, with
                its prompt character, inside a Dialog that labels the control.
            default_value (str):
                Initial value shown in the input buffer.
            mask_text (bool):
                If True, render masked characters while preserving real value.
            multiline (bool):
                If True, Ctrl+J starts a new line and the control grows a line
                at a time, inline after the prompt, like a chat message box.
                It doesn't scroll, so it suits a few lines; use TextArea for
                longer text in a fixed-size box.
            max_length (int | None):
                Optional max character length of the whole value, line breaks included.
            messages (InputMessages | dict[str, Any] | None):
                Optional message/instruction overrides.
            validators (InputValidator | Sequence[InputValidator] | None):
                Run in order when the user confirms; the first failure is
                shown and the control stays open. Each is called with the
                value (and optionally the control) and returns None or True to
                accept, False for the default message, or a message string.
                See `get_rich.validators` for ready-made ones.
        """
        merged_styles = _merge_input_styles(styles)

        super().__init__(
            console=console,
            title_text=Text.from_markup(title_text) if isinstance(title_text, str) and title_text else title_text,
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
        self.mask_text = mask_text
        self.multiline = multiline

        self.styles: _InputStyles = merged_styles
        self.messages: _InputMessages = _merge_input_messages(messages)

        self.buffer = TextBuffer(
            default_value,
            multiline=multiline,
            max_length=max_length,
        )
        self.result: str | None = None
        self._error_message: str | None = None
        self.validators = normalize_validators(validators)

        self.footer_parts: list[str] = [
            self.messages.edit_instructions,
            self.messages.nav_instructions,
            self.messages.confirm_instructions,
        ]
        self.footer_parts = [part for part in self.footer_parts if part]

    ################################################################@##########
    # PROPERTY: current_value
    ################################################################@##########
    @property
    def current_value(self) -> str:
        """Current input value."""
        return self.buffer.value

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########
    @property
    def value(self) -> str:
        return self.buffer.value

    @value.setter
    def value(self, new_value: str) -> None:
        self.buffer.value = new_value

    ################################################################@##########
    # PROPERTY: cursor_position
    ################################################################@##########
    @property
    def cursor_position(self) -> int:
        return self.buffer.cursor_position

    @cursor_position.setter
    def cursor_position(self, position: int) -> None:
        self.buffer.cursor_position = position

    ################################################################@##########
    # INTERNAL: _notify_change
    ################################################################@##########
    def _notify_change(self) -> None:
        if self.on_change:
            self.on_change(self)

    ################################################################@##########
    # OVERRIDE: _validate
    ################################################################@##########
    def _validate(self) -> str | None:
        return run_validators(
            validators=self.validators,
            value=self.value,
            control=self,
            default_message=self.messages.validation_failed,
        )

    ################################################################@##########
    # INTERNAL: _render_input_line
    ################################################################@##########
    def _render_input_line(self) -> Text | Table:
        prompt = Text()
        if self._show_label:
            styled_prompt = self.prompt_text.copy()
            styled_prompt.stylize_before(self.styles.prompt_style)
            prompt.append_text(styled_prompt)
            prompt.append(self.styles.prompt_char, style=self.styles.prompt_char_style)

        content_width: int | None = None
        if self.width and self.width > 0:
            border_width = 4 if self.frame_styles.show_border else 0
            content_width = self.width - border_width - prompt.cell_len
            content_width = max(1, content_width)

        return self.buffer.render(
            prefix=prompt,
            styles=TextBufferStyle(
                input_style=_current_input_style(self.styles, self.is_active),
                caret_style=self.styles.caret_style,
                caret_mode=self.styles.caret_mode,
                mask_char=self.styles.mask_char,
            ),
            show_caret=self.is_active,
            mask_text=self.mask_text,
            content_width=content_width,
        )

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
            body_width = max(1, self.width - (4 if self.frame_styles.show_border else 0))
        if body_width is not None:
            table.add_column(width=body_width)
        else:
            table.add_column()

        table.add_row(self._render_input_line())
        return table

    ################################################################@##########
    # OVERRIDE: _key_hints
    ################################################################@##########
    def _key_hints(self) -> list[str]:
        return [self.messages.newline_instructions] if self.multiline else []

    ################################################################@##########
    # OVERRIDE: _handle_key
    ################################################################@##########
    def _handle_key(self, key: str) -> str | None:
        if key in self.keybindings.get("confirm", []):
            return "confirm"

        normalized_key = key
        if key in self.keybindings.get("newline", []):
            normalized_key = "ENTER"
        elif key in self.keybindings.get("left", []):
            normalized_key = "LEFT_ARROW"
        elif key in self.keybindings.get("right", []):
            normalized_key = "RIGHT_ARROW"
        elif key in self.keybindings.get("home", []):
            normalized_key = "HOME"
        elif key in self.keybindings.get("end", []):
            normalized_key = "END"
        elif key in self.keybindings.get("backspace", []):
            normalized_key = "BACKSPACE"
        elif key in self.keybindings.get("delete", []):
            normalized_key = "DELETE"

        before = self.buffer.snapshot()
        if self.buffer.handle_key(normalized_key):
            if self.buffer.snapshot() != before:
                self._notify_change()

        return None

    ################################################################@##########
    # OVERRIDE: _confirm
    ################################################################@##########
    def _confirm(self) -> bool:
        validation_error = self._validate()
        if validation_error:
            self._error_message = validation_error
            return False

        if not self._run_on_confirm(self.value):
            return False

        self.result = self.value
        self._error_message = None

        return True

    ################################################################@##########
    # OVERRIDE: _cancel
    ################################################################@##########
    def _cancel(self) -> None:
        self.result = None
