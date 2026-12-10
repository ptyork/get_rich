from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Generic, Mapping, Sequence, TypeVar, cast

from docstring_inheritance import GoogleDocstringInheritanceInitMeta
from rich.align import Align
from rich.console import Console, RenderableType
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .base_messages import BaseMessages, _BaseMessages, _merge_base_messages
from .base_styles import _BaseStyles
from .key_reader import KeyReader, get_key_reader

if TYPE_CHECKING:
    from typing_extensions import Self

ResultT = TypeVar("ResultT")


@dataclass(frozen=True)
class _FrameLayout:
    body_width: int | None
    expand: bool
    title_width: int
    is_header_inside: bool
    is_header_side: bool
    is_header_left: bool
    is_header_top: bool


@dataclass(frozen=True)
class _BodyRenderSpace:
    width: int
    height: int


class BaseControl(Generic[ResultT], metaclass=GoogleDocstringInheritanceInitMeta):
    """
    Abstract base class for interactive controls.

    Supports lifecycle hooks and callbacks for customization:
        - before_run(control):
            Called once before the control enters its main loop.
            No return value.
        - after_run(control):
            Called once after the control exits its main loop.
            No return value.
        - on_change(control):
            Called when the selection or state changes (control-specific).
            No return value.
        - on_key(key, control):
            Called for every key press before default bindings are applied.
            Return None to skip default key processing, or return a string
            (possibly modified) to continue processing with that key.
        - on_confirm(answer..., control):
            Called when the user confirms, after validation passes, with the
            answer followed by the control: (value, control) for Input and
            TextArea, (value, index, control) for Confirm, Chooser and
            ShortcutChooser, (values, indices, control) for MultiChooser, and
            (path, control) for FileChooser. The callback may take fewer
            arguments. Return True to accept the answer and exit, or False to
            reject it and keep the control open.
        - should_confirm(control):
            Called after the control handles each key. Return True to confirm
            as if the user had pressed the confirm key: validators and
            on_confirm still run, so an invalid value shows its error and the
            control stays open. Use it to submit as soon as the answer is
            complete, such as the fourth digit of a PIN.
    """

    DEFAULT_KEYBINDINGS: dict[str, Sequence[str]] = {}

    ################################################################@##########
    # INIT: __init__
    ################################################################@##########
    def __init__(
        self,
        *,
        console: Console | None = None,
        title_text: str | Text | None = None,
        header_text: str | Text | None = None,
        footer_text: str | Text | None = None,
        height: int | None = None,
        max_height: int | None = None,
        width: int | None = None,
        transient: bool = True,
        keybindings: Mapping[str, Sequence[str]] | None = None,
        styles: _BaseStyles | None = None,
        messages: BaseMessages | dict[str, Any] | None = None,
        minimum_body_height: int = 1,
        before_run: Callable[[Self], None] | None = None,
        after_run: Callable[[Self], None] | None = None,
        on_change: Callable[[Self], None] | None = None,
        on_key: Callable[[str, Self], str | None] | None = None,
        on_confirm: Callable[..., bool] | None = None,
        should_confirm: Callable[[Self], bool] | None = None,
    ) -> None:
        """Initialize the BaseControl.

        Args:
            console (Console | None):
                Optional Rich Console to use.
            title_text (str | Text | None):
                Optional frame title. A string may contain Rich markup.
            header_text (str | Text | None):
                Optional frame header content.
            footer_text (str | Text | None):
                Optional frame footer content.
            height (int | None):
                Absolute control height including frame chrome. If set,
                body rows are padded to satisfy this height.
            max_height (int | None):
                Maximum height constraint used when height is not set.
            width (int | None):
                Control width. None = auto width, 0 = expand, >0 = fixed columns.
            transient (bool):
                Whether to clear the control from the console after exit.
            keybindings (Mapping[str, Sequence[str]] | None):
                Key binding overrides, merged with the control's defaults:
                actions you leave out keep their default keys. See each
                control's `DEFAULT_KEYBINDINGS` for its action names.
            styles (dict[str, Any] | None):
                Style overrides. Each control documents its keys on the
                Styles page.
            messages (dict[str, Any] | None):
                Message overrides. Each control documents its keys on the
                Messages page.
            minimum_body_height (int):
                Minimum body row budget used by controls that page/scroll.
            before_run (Callable[[Self], None] | None):
                Called with the control once, before it is first drawn.
            after_run (Callable[[Self], None] | None):
                Called with the control once, after it closes.
            on_change (Callable[[Self], None] | None):
                Called with the control after its text, cursor or highlighted
                item changes.
            on_key (Callable[[str, Self], str | None] | None):
                Called with each key name and the control, before the control
                handles the key. Return None to swallow the key, or a key name
                to handle instead.
            on_confirm (Callable[..., bool] | None):
                Called when the user confirms, after validation passes, with
                the answer followed by the control (see the class docstring).
                Return False to keep the control open.
            should_confirm (Callable[[Self], bool] | None):
                Called with the control after it handles each key. Return True
                to confirm without waiting for the confirm key; validators and
                on_confirm still run.
        """
        self.console = console or Console()
        self.transient = transient
        self.keybindings = self._merge_keybindings(keybindings)
        self.is_active = True

        # Shared frame properties
        self.title_text: Text | None = (
            Text.from_markup(title_text)
            if isinstance(title_text, str) and title_text
            else (title_text or None)
        )
        self.header_text = header_text
        self.footer_text = footer_text
        self.height = height
        self.max_height = max_height
        self.width = width
        self.frame_styles = styles or _BaseStyles()
        self.base_messages: _BaseMessages = _merge_base_messages(messages)
        self.minimum_body_height = max(1, minimum_body_height)

        # Lifecycle callbacks
        self.before_run: Callable[[Any], None] | None = before_run
        self.after_run: Callable[[Any], None] | None = after_run
        self.on_change: Callable[[Any], None] | None = on_change
        self.on_key: Callable[[str, Any], str | None] | None = on_key
        self.on_confirm: Callable[..., bool] | None = on_confirm
        self.should_confirm: Callable[[Any], bool] | None = should_confirm

        # Result storage and error state
        self.result: ResultT = cast(ResultT, None)
        self._error_message: str | None = None

    ################################################################@##########
    # INTERNAL: _merge_keybindings
    ################################################################@##########
    def _merge_keybindings(
        self, overrides: Mapping[str, Sequence[str]] | None
    ) -> dict[str, list[str]]:
        merged: dict[str, list[str]] = {
            key: list(values) for key, values in self.DEFAULT_KEYBINDINGS.items()
        }
        if overrides:
            for action, keys in overrides.items():
                merged[action] = list(keys)
        return merged

    ################################################################@##########
    # INTERNAL: _get_reader
    ################################################################@##########
    def _get_reader(self) -> KeyReader:
        return get_key_reader()

    ################################################################@##########
    # INTERNAL: _should_confirm_now
    ################################################################@##########
    def _should_confirm_now(self) -> bool:
        """Ask the should_confirm hook whether to confirm now."""
        return bool(self.should_confirm and self.should_confirm(self))

    ################################################################@##########
    # INTERNAL: _intercept_key
    ################################################################@##########
    def _intercept_key(self, key: str) -> str | None:
        """Run shared on_key interception pipeline."""
        if self.on_key:
            return self.on_key(key, self)
        return key

    ################################################################@##########
    # INTERNAL: _handle_common_key
    ################################################################@##########
    def _handle_common_key(self, key: str) -> str | None:
        """Handle common key actions shared across controls.

        Returns:
            "cancel" when transient controls should exit on cancel keys,
            otherwise None.
        """
        if key in self.keybindings.get("cancel", []) and self.transient:
            return "cancel"
        return None

    ################################################################@##########
    # INTERNAL: _frame_resolve_layout
    ################################################################@##########
    def _frame_resolve_layout(self) -> _FrameLayout:
        """Resolve shared frame layout details from width and header placement."""
        width = self.width
        show_border = self.frame_styles.show_border
        title = self.title_text
        header_location = self.frame_styles.header_location
        is_header_inside = header_location.startswith("inside_")
        is_header_side = "left" in header_location or "right" in header_location
        is_header_left = "left" in header_location
        is_header_top = "top" in header_location

        if not is_header_inside and is_header_side:
            body_width = None
            expand = False
            title_width = 0
        else:
            border_width = 4 if show_border else 0
            title_width = (len(title) + 2) if title else 0
            body_width = None
            if width is not None and width > 0:
                body_width = width - border_width
            expand = width == 0

        return _FrameLayout(
            body_width=body_width,
            expand=expand,
            title_width=title_width,
            is_header_inside=is_header_inside,
            is_header_side=is_header_side,
            is_header_left=is_header_left,
            is_header_top=is_header_top,
        )

    ################################################################@##########
    # INTERNAL: _frame_resolve_body_space
    ################################################################@##########
    def _frame_resolve_body_space(
        self,
        *,
        header: Text | None,
        footer: RenderableType | None,
    ) -> tuple[_FrameLayout, _BodyRenderSpace]:
        """Resolve frame layout and body render space for subclass body rendering."""
        layout = self._frame_resolve_layout()

        if layout.body_width is not None:
            body_width = layout.body_width
        else:
            border_width = 4 if self.frame_styles.show_border else 0
            body_width = max(1, self.console.width - border_width)

        absolute_height: int | None
        if self.height is not None:
            absolute_height = self.height
        elif self.max_height is not None:
            absolute_height = self.max_height
        else:
            absolute_height = None

        if absolute_height is None:
            body_height = -1
        else:
            reserved_rows = 0
            if self.frame_styles.show_border:
                reserved_rows += 2
            if footer is not None:
                reserved_rows += 1
            if self.frame_styles.error_mode == "below" and self._error_message:
                reserved_rows += 1
            if not self.frame_styles.show_border and self.title_text:
                reserved_rows += 1
            if (
                header
                and self.frame_styles.header_location.startswith("inside_")
                and "top" in self.frame_styles.header_location
            ):
                reserved_rows += 1

            body_height = max(1, absolute_height - reserved_rows)

        return layout, _BodyRenderSpace(width=body_width, height=body_height)

    ################################################################@##########
    # INTERNAL: _frame_wrap_inside_side_header
    ################################################################@##########
    def _frame_wrap_inside_side_header(
        self,
        content: RenderableType,
        *,
        header: Text,
        layout: _FrameLayout,
    ) -> RenderableType:
        """Place a header beside the body content inside the frame."""
        is_left = layout.is_header_left
        expand = layout.expand
        body_width = layout.body_width
        outer = Table.grid(expand=expand)
        outer.add_column()

        inner = Table.grid(expand=expand)
        header_cell = header.copy()
        if is_left:
            inner.add_column(no_wrap=True)
            inner.add_column(width=body_width, no_wrap=True)
            inner.add_row(header_cell, content)
        else:
            inner.add_column(width=body_width, no_wrap=True)
            inner.add_column(no_wrap=True)
            inner.add_row(content, header_cell)

        outer.add_row(inner)
        return outer

    ################################################################@##########
    # INTERNAL: _frame_wrap_outside_top_header
    ################################################################@##########
    def _frame_wrap_outside_top_header(
        self,
        content: RenderableType,
        *,
        header: Text,
        layout: _FrameLayout,
    ) -> RenderableType:
        """Place a header above the framed content."""
        expand = layout.expand
        body_width = layout.body_width
        container = Table.grid(expand=expand)
        container.add_column(width=body_width if body_width else None, no_wrap=True)
        container.add_row(header.copy())
        container.add_row(content)
        return container

    ################################################################@##########
    # INTERNAL: _frame_wrap_outside_side_header
    ################################################################@##########
    def _frame_wrap_outside_side_header(
        self,
        content: RenderableType,
        *,
        header: Text,
        layout: _FrameLayout,
    ) -> RenderableType:
        """Place a header beside the framed content."""
        is_left = layout.is_header_left
        expand = layout.expand
        width = self.width
        header_cell = header.copy()

        if width is not None and width > 0:
            outer = Table.grid(expand=False)
            outer.add_column(width=width)
            inner = Table.grid(expand=False, padding=(0, 1))
            if is_left:
                inner.add_column(justify="left", ratio=1)
                inner.add_column()
                inner.add_row(header_cell, content)
            else:
                inner.add_column()
                inner.add_column(justify="left", ratio=1)
                inner.add_row(content, header_cell)
            outer.add_row(inner)
            return outer

        container = Table.grid(expand=expand, padding=(0, 1))
        container.show_lines = True
        if is_left:
            container.add_column(justify="left")
            container.add_column()
            container.add_row(header_cell, content)
        else:
            container.add_column()
            container.add_column(justify="left")
            container.add_row(content, header_cell)
        return container

    ################################################################@##########
    # INTERNAL: _frame_render
    ################################################################@##########
    def _frame_render(
        self,
        body_table: Table,
        *,
        layout: _FrameLayout,
        header: Text | None,
        footer: RenderableType | None,
    ) -> RenderableType:
        """Render the shared frame around a subclass-provided body table."""
        # Rows that must appear ABOVE the body content.
        # Rich's Table is append-only, so we build these separately and wrap.
        pre_rows: list[Text] = []

        if not self.frame_styles.show_border and self.title_text:
            title_row = self.title_text.copy()
            title_row.style = self.frame_styles.header_style
            title_row.justify = "center"
            pre_rows.append(title_row)

        if header and layout.is_header_inside and layout.is_header_top:
            header_row = header.copy()
            if not header_row.style:
                header_row.style = self.frame_styles.header_style
            pre_rows.append(header_row)

        # Error row belongs BELOW body content.
        if self.frame_styles.error_mode == "below" and self._error_message:
            body_table.add_row(
                Text.from_markup(self._error_message, style=self.frame_styles.error_style)
            )

        # Pad to fixed height. Subtract pre_rows so body_table fills
        # only its share of the budgeted rows.
        if self.height is not None:
            target_rows = self.height
            if self.frame_styles.show_border:
                target_rows -= 2
            target_rows -= 1 if footer is not None else 0
            target_rows -= len(pre_rows)
            for _ in range(max(0, target_rows - body_table.row_count)):
                body_table.add_row(Text(""))

        # Build content: pre_rows above body_table when present.
        content: RenderableType
        if pre_rows:
            wrapper = Table.grid(expand=layout.expand)
            wrapper.add_column()
            for row in pre_rows:
                wrapper.add_row(row)
            wrapper.add_row(body_table)
            content = wrapper
        else:
            content = body_table
        if header and layout.is_header_inside and layout.is_header_side:
            content = self._frame_wrap_inside_side_header(
                content,
                header=header,
                layout=layout,
            )

        if footer is not None:
            container = Table.grid(expand=layout.expand)
            container.add_column()
            container.add_row(content)
            container.add_row(footer)
            content = container

        if self.frame_styles.show_border:
            panel_width = layout.body_width + 4 if (not layout.expand and layout.body_width) else None
            panel_kwargs: dict[str, Any] = {
                "title": self.title_text,
                "style": self.frame_styles.body_style,
                "border_style": self.frame_styles.border_style,
                "expand": layout.expand,
            }
            if panel_width:
                panel_kwargs["width"] = panel_width
            renderable: RenderableType = Panel(content, **panel_kwargs)
        else:
            renderable = content

        if header and not layout.is_header_inside:
            if layout.is_header_side:
                renderable = self._frame_wrap_outside_side_header(
                    renderable,
                    header=header,
                    layout=layout,
                )
            else:
                renderable = self._frame_wrap_outside_top_header(
                    renderable,
                    header=header,
                    layout=layout,
                )

        if self.frame_styles.error_mode == "overlay" and self._error_message:
            aligned_text = Align(
                Text.from_markup(self._error_message),
                align="center",
                vertical="middle",
            )
            renderable_lines = self.console.render_lines(renderable=renderable)
            renderable_height = len(renderable_lines)
            panel_kwargs = {
                "title": self.base_messages.error_title,
                "subtitle": self.base_messages.error_subtitle,
                "height": renderable_height,
                "style": self.frame_styles.error_style,
            }
            if self.width is not None and self.width > 0:
                panel_kwargs["width"] = self.width
            return Panel(aligned_text, **panel_kwargs)

        return renderable

    ################################################################@##########
    # OVERRIDE POINT: _get_header_renderable
    ################################################################@##########
    def _get_header_renderable(self) -> Text | None:
        """Return dynamic header content, defaulting to the configured header_text."""
        if self.header_text is None:
            return None
        if isinstance(self.header_text, Text):
            return self.header_text.copy()
        return Text.from_markup(self.header_text)

    ################################################################@##########
    # OVERRIDE POINT: _get_footer_renderable
    ################################################################@##########
    def _get_footer_renderable(self) -> RenderableType | None:
        """Return dynamic footer content, defaulting to the configured footer_text."""
        if not self.footer_text:  # None or empty string
            return None
        if isinstance(self.footer_text, Text):
            return self.footer_text.copy()
        return Text.from_markup(self.footer_text)

    ################################################################@##########
    # INTERNAL: _build_footer_text
    ################################################################@##########
    def _build_footer_text(
        self,
        *,
        footer_parts: list[str],
        footer_separator: str,
    ) -> Text | None:
        """Helper method to build shared footer text when footer parts are provided."""
        if not footer_parts:
            return None
        footer_text = Text(footer_separator.join(footer_parts), style=self.frame_styles.footer_style)
        footer_text.justify = "center"
        return footer_text

    ################################################################@##########
    # OVERRIDE POINT: _prepare
    ################################################################@##########
    def _prepare(self) -> None:
        """Hook executed before entering the interaction loop."""

    ################################################################@##########
    # ABSTRACT: _render_body
    ################################################################@##########
    def _render_body(self, body_space: _BodyRenderSpace) -> Table:
        """Render the control-specific body using the available body space."""
        raise NotImplementedError()

    ################################################################@##########
    # INTERNAL: _render
    ################################################################@##########
    def _render(self) -> RenderableType:
        """Render current control state including shared frame/chrome."""
        header = self._get_header_renderable()
        footer = self._get_footer_renderable()
        layout, body_space = self._frame_resolve_body_space(
            header=header,
            footer=footer,
        )
        body_table = self._render_body(body_space)
        return self._frame_render(
            body_table,
            layout=layout,
            header=header,
            footer=footer,
        )

    ################################################################@##########
    # ABSTRACT: _handle_key
    ################################################################@##########
    def _handle_key(self, key: str) -> str | None:
        """Handle a key press and return action token (confirm/cancel/None)."""
        raise NotImplementedError()

    ################################################################@##########
    # ABSTRACT: _confirm
    ################################################################@##########
    def _confirm(self) -> bool:
        """Handle confirmation. Return False to continue editing."""
        raise NotImplementedError()

    ################################################################@##########
    # ABSTRACT: value
    ################################################################@##########
    @property
    def value(self) -> ResultT:
        """Return the current control value for result storage."""
        raise NotImplementedError()

    ################################################################@##########
    # OVERRIDE POINT: _cancel
    ################################################################@##########
    def _cancel(self) -> None:
        """Handle cancel action and set cancel result state."""
        self.result = cast(ResultT, None)

    ################################################################@##########
    # PUBLIC: run
    ################################################################@##########
    def run(self, *, reader: KeyReader | None = None) -> ResultT:
        """Run control lifecycle and return result."""
        if self.before_run:
            self.before_run(self)

        self._prepare()
        confirmed = False

        with reader or self._get_reader() as key_reader:
            with Live(
                self._render(),
                console=self.console,
                transient=True,
                auto_refresh=False,
            ) as live:
                while True:
                    key = key_reader.read_key()
                    if not key:
                        continue

                    # Clear any active error overlay on the next key press.
                    if self._error_message:
                        self._error_message = None
                        live.update(self._render())
                        live.refresh()

                    intercepted = self._intercept_key(key)
                    if intercepted is None:
                        live.update(self._render())
                        live.refresh()
                        continue
                    key = intercepted

                    common_action = self._handle_common_key(key)
                    if common_action == "cancel":
                        self._cancel()
                        break

                    action = self._handle_key(key)
                    if action == "cancel":
                        self._cancel()
                        break

                    if action == "confirm" or self._should_confirm_now():
                        if self._confirm():
                            self.result = self.value
                            confirmed = True
                            break
                        self._prepare()

                    live.update(self._render())
                    live.refresh()

        if confirmed and not self.transient:
            self.console.print(self._render())

        if self.after_run:
            self.after_run(self)

        return self.result
