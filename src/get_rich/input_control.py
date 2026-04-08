from __future__ import annotations

import inspect
from collections.abc import Callable, Sequence
from typing import Any

from rich.console import Console, RenderableType
from rich.live import Live
from rich.table import Table
from rich.text import Text

from .base_control import BaseControl
from .input_messages import InputMessages, _InputMessages, _merge_input_messages
from .input_styles import InputStyles, _InputStyles, _merge_input_styles
from .key_reader import KeyReader
from .text_buffer import TextBuffer, TextBufferStyle

ValidatorResult = bool | str | None
InputValidator = Callable[[str], ValidatorResult] | Callable[[str, "Input"], ValidatorResult]


class Input(BaseControl):
    """A text input control using Rich Live rendering."""

    DEFAULT_KEYBINDINGS: dict[str, Sequence[str]] = {
        "left": ["LEFT_ARROW"],
        "right": ["RIGHT_ARROW"],
        "home": ["HOME"],
        "end": ["END"],
        "backspace": ["BACKSPACE"],
        "delete": ["DELETE"],
        "newline": ["CTRL_J"],
        "confirm": ["ENTER"],
        "cancel": ["ESC", "CTRL_C"],
    }

    def __init__(
        self,
        *,
        prompt: str,
        prompt_character: str = ": ",
        default_value: str = "",
        title_text: str = "",
        header_text: str = "",
        mask_text: bool = False,
        multiline: bool = False,
        max_length: int | None = None,
        height: int | None = None,
        width: int | None = None,
        styles: InputStyles | dict[str, Any] | None = None,
        messages: InputMessages | dict[str, Any] | None = None,
        validators: InputValidator | Sequence[InputValidator] | None = None,
        console: Console | None = None,
        transient: bool = True,
        keybindings: dict[str, Sequence[str]] | None = None,
        before_run: Callable[["Input"], None] | None = None,
        after_run: Callable[["Input"], None] | None = None,
        on_change: Callable[["Input"], None] | None = None,
        on_key: Callable[[str, "Input"], str | None] | None = None,
        on_confirm: Callable[[str, "Input"], bool] | None = None,
        should_exit: Callable[["Input"], bool] | None = None,
    ) -> None:
        """Initialize an Input control.

        Args:
            multiline (bool):
                If True, enable multiline editing in the buffer.
            keybindings (dict[str, Sequence[str]] | None):
                Optional key binding overrides merged with defaults.
                Available actions: ``left``, ``right`` — move caret;
                ``home``, ``end`` — jump to start/end of input;
                ``backspace`` — delete character before caret;
                ``delete`` — delete character after caret;
                ``newline`` — insert a newline (multiline mode only);
                ``confirm`` — submit input; ``cancel`` — exit
                (transient only). Modifier combos are supported as
                tokens like ``CTRL_ENTER`` and ``CTRL_SHIFT_ENTER``.
                ``CTRL_J`` (Ctrl+J, `\\x0a`) is the default newline key;
                on Windows Terminal it is also sent for Ctrl+Enter.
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

        self.prompt_text = Text.from_markup(prompt)
        self.prompt_character = prompt_character
        self.title_text = Text.from_markup(title_text) if title_text else None
        self.header_text = (
            Text.from_markup(header_text) if header_text else None
        )
        self.mask_text = mask_text
        self.multiline = multiline

        self.height = height
        self.width = width
        self.styles: _InputStyles = _merge_input_styles(styles)
        self.messages: _InputMessages = _merge_input_messages(messages)

        self.buffer = TextBuffer(
            default_value,
            multiline=multiline,
            max_length=max_length,
        )
        self.result: str | None = None
        self._error_message: str | None = None
        self._show_caret: bool = True
        self.validators = self._normalize_validators(validators)

        self.footer_parts: list[str] = [
            self.messages.edit_instructions,
            self.messages.nav_instructions,
            self.messages.confirm_instructions,
            self.messages.cancel_instructions,
        ]
        self.footer_parts = [part for part in self.footer_parts if part]

    @property
    def current_value(self) -> str:
        """Current input value."""
        return self.buffer.value

    @property
    def value(self) -> str:
        return self.buffer.value

    @value.setter
    def value(self, new_value: str) -> None:
        self.buffer.value = new_value

    @property
    def cursor_position(self) -> int:
        return self.buffer.cursor_position

    @cursor_position.setter
    def cursor_position(self, position: int) -> None:
        self.buffer.cursor_position = position

    def _normalize_validators(
        self, validators: InputValidator | Sequence[InputValidator] | None
    ) -> list[InputValidator]:
        if validators is None:
            return []
        if callable(validators):
            return [validators]
        return [validator for validator in validators if callable(validator)]

    def _invoke_with_supported_args(self, callback: Callable[..., Any], *args: Any) -> Any:
        """Call callback with as many positional args as it accepts."""
        signature = inspect.signature(callback)
        params = [
            param
            for param in signature.parameters.values()
            if param.kind in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ]
        has_varargs = any(
            param.kind == inspect.Parameter.VAR_POSITIONAL
            for param in signature.parameters.values()
        )

        if has_varargs:
            return callback(*args)

        return callback(*args[: len(params)])

    def _notify_change(self) -> None:
        if self.on_change:
            self.on_change(self)

    def _validate_input(self) -> str | None:
        for validator in self.validators:
            try:
                outcome = self._invoke_with_supported_args(validator, self.value, self)
            except ValueError as exc:
                return str(exc)

            if isinstance(outcome, str):
                if outcome:
                    return outcome
                continue

            if outcome is False:
                return self.messages.validation_failed

        return None

    def _render_input_line(self) -> Text:
        prompt = Text()
        prompt.append(self.prompt_text.plain, style=self.styles.prompt_style)
        prompt.append(self.prompt_character, style=self.styles.prompt_char_style)

        content_width: int | None = None
        if self.width and self.width > 0:
            border_width = 4 if self.styles.show_border else 0
            content_width = self.width - border_width - len(prompt.plain)
            content_width = max(1, content_width)

        return self.buffer.render(
            prefix=prompt,
            styles=TextBufferStyle(
                input_style=self.styles.input_style,
                caret_style=self.styles.caret_style,
                caret_mode=self.styles.caret_mode,
            ),
            show_caret=self._show_caret,
            mask_text=self.mask_text,
            content_width=content_width,
        )

    def _render(self) -> RenderableType:
        layout = self._frame_resolve_layout(
            width=self.width,
            show_border=self.styles.show_border,
            title=self.title_text,
            header_location=self.styles.header_location,
        )

        table = Table.grid(expand=layout.expand)
        if layout.body_width is not None:
            table.add_column(width=layout.body_width)
        else:
            table.add_column()

        table.add_row(self._render_input_line())

        footer = self._frame_build_footer_text(
            footer_parts=self.footer_parts,
            footer_separator=self.messages.footer_separator,
            footer_style=self.styles.footer_style,
        )

        return self._frame_render(
            table,
            layout=layout,
            title=self.title_text,
            header=self.header_text,
            footer=footer,
            height=self.height,
            body_style=self.styles.body_style,
            header_style=self.styles.header_style,
            border_style=self.styles.border_style,
            error_style=self.styles.error_style,
            error_mode=self.styles.error_mode,
            show_border=self.styles.show_border,
            width=self.width,
        )

    def _input_loop(self, reader: KeyReader, *, transient: bool = True) -> bool:
        self._show_caret = True
        with Live(
            self._render(),
            console=self.console,
            transient=transient,
            auto_refresh=False,
        ) as live:
            while True:
                if self._should_exit_now():
                    return False

                key = reader.read_key()
                if not key:
                    continue

                intercepted = self._intercept_key(key)
                if intercepted is None:
                    live.update(self._render())
                    live.refresh()
                    continue
                key = intercepted

                common_action = self._handle_common_key(key)
                if common_action == "cancel":
                    return False

                self._error_message = None

                if key in self.keybindings.get("confirm", []):
                    self._show_caret = False
                    live.update(self._render())
                    live.refresh()
                    return True
                else:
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

                live.update(self._render())
                live.refresh()

    def run(self, *, reader: KeyReader | None = None) -> str | None:
        """Run the input control and return the entered value or None when cancelled."""
        if self.before_run:
            self.before_run(self)

        with reader or self._get_reader() as key_reader:
            while True:
                confirmed = self._input_loop(key_reader, transient=True)
                if not confirmed:
                    self.result = None
                    break

                validation_error = self._validate_input()
                if validation_error:
                    self._error_message = validation_error
                    continue

                if self.on_confirm:
                    accepted = bool(
                        self._invoke_with_supported_args(
                            self.on_confirm, self.value, self
                        )
                    )
                    if not accepted:
                        continue

                self.result = self.value
                if not self.transient:
                    self._show_caret = False
                    self._error_message = None
                    self.console.print(self._render())
                break

        if self.after_run:
            self.after_run(self)

        return self.result
