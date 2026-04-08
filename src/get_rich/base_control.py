from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from docstring_inheritance import GoogleDocstringInheritanceInitMeta
from rich.align import Align
from rich.console import Console, RenderableType
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .key_reader import KeyReader, get_key_reader


@dataclass(frozen=True)
class _FrameLayout:
    body_width: int | None
    expand: bool
    title_width: int
    is_header_inside: bool
    is_header_side: bool
    is_header_left: bool
    is_header_top: bool


class BaseControl(metaclass=GoogleDocstringInheritanceInitMeta):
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
        - on_confirm(control):
            Called when user confirms a selection.
            Return True to accept the selection and exit, or False to reject
            and continue the control loop.
        - should_exit(control):
            Called at the start of each loop iteration to check if the control
            should exit early (e.g., for custom quit logic).
            Return True to exit immediately, or False to continue.
    """

    DEFAULT_KEYBINDINGS: dict[str, Sequence[str]] = {}

    def __init__(
        self,
        *,
        console: Console | None = None,
        transient: bool = True,
        keybindings: dict[str, Sequence[str]] | None = None,
        before_run: Callable[["BaseControl"], None] | None = None,
        after_run: Callable[["BaseControl"], None] | None = None,
        on_change: Callable[["BaseControl"], None] | None = None,
        on_key: Callable[[str, "BaseControl"], str | None] | None = None,
        on_confirm: Callable[["BaseControl"], bool] | None = None,
        should_exit: Callable[["BaseControl"], bool] | None = None,
    ) -> None:
        """Initialize the BaseControl.

        Args:
            console (Console | None):
                Optional Rich Console to use.
            transient (bool):
                Whether to clear the control from the console after exit.
            keybindings (dict[str, Sequence[str]] | None):
                Optional key binding overrides, merged with the control's
                defaults — unspecified actions keep their default keys.
                See the specific control class for available action names.
            before_run (Callable[[BaseControl], None] | None):
                Optional callback before running the control.
            after_run (Callable[[BaseControl], None] | None):
                Optional callback after running the control.
            on_change (Callable[[BaseControl], None] | None):
                Optional callback when state changes.
            on_key (Callable[[str, BaseControl], str | None] | None):
                Optional callback for each key press. Return None to skip
                default processing, or return a key string to process.
            on_confirm (Callable[[BaseControl], bool] | None):
                Optional callback when user confirms selection.
            should_exit (Callable[[BaseControl], bool] | None):
                Optional callback to determine if the control should exit.
        """
        self.console = console or Console()
        self.transient = transient
        self.keybindings = self._merge_keybindings(keybindings)

        # Lifecycle callbacks
        self.before_run = before_run
        self.after_run = after_run
        self.on_change = on_change
        self.on_key = on_key
        self.on_confirm = on_confirm
        self.should_exit = should_exit

        # Result storage and error state
        self.result = None
        self._error_message: str | None = None

    def _merge_keybindings(
        self, overrides: dict[str, Sequence[str]] | None
    ) -> dict[str, list[str]]:
        merged: dict[str, list[str]] = {
            key: list(values) for key, values in self.DEFAULT_KEYBINDINGS.items()
        }
        if overrides:
            for action, keys in overrides.items():
                merged[action] = list(keys)
        return merged

    def _get_reader(self) -> KeyReader:
        return get_key_reader()

    def _should_exit_now(self) -> bool:
        """Check shared early-exit callback hook."""
        return bool(self.should_exit and self.should_exit(self))

    def _intercept_key(self, key: str) -> str | None:
        """Run shared on_key interception pipeline."""
        if self.on_key:
            return self.on_key(key, self)
        return key

    def _handle_common_key(self, key: str) -> str | None:
        """Handle common key actions shared across controls.

        Returns:
            "cancel" when transient controls should exit on cancel keys,
            otherwise None.
        """
        if key in self.keybindings.get("cancel", []) and self.transient:
            return "cancel"
        return None

    def _frame_render_footer_row(
        self,
        table: Table,
        *,
        footer_parts: list[str],
        footer_separator: str,
        footer_style: str,
    ) -> None:
        """Render a shared single-row footer when footer parts are provided."""
        if footer_parts:
            footer_text = Text(footer_separator.join(footer_parts))
            footer_text.justify = "center"
            table.add_row(footer_text, style=footer_style)

    def _frame_build_footer_text(
        self,
        *,
        footer_parts: list[str],
        footer_separator: str,
        footer_style: str,
    ) -> Text | None:
        """Build shared footer text when footer parts are provided."""
        if not footer_parts:
            return None
        footer_text = Text(footer_separator.join(footer_parts), style=footer_style)
        footer_text.justify = "center"
        return footer_text

    def _frame_add_blank_rows(self, table: Table, rows_to_add: int) -> None:
        """Append blank rows to the table."""
        for _ in range(max(0, rows_to_add)):
            table.add_row(Text(""))

    def _frame_wrap_panel(
        self,
        renderable,
        *,
        title,
        body_style: str,
        border_style: str,
        expand: bool,
        width: int | None = None,
    ) -> Panel:
        """Wrap a renderable in a common panel container."""
        panel_kwargs = {
            "title": title,
            "style": body_style,
            "border_style": border_style,
            "expand": expand,
        }
        if width:
            panel_kwargs["width"] = width
        return Panel(renderable, **panel_kwargs)

    def _frame_resolve_layout(
        self,
        *,
        width: int | None,
        show_border: bool,
        title: Text | None,
        header_location: str,
    ) -> _FrameLayout:
        """Resolve shared frame layout details from width and header placement."""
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

    def _frame_add_standard_rows(
        self,
        table: Table,
        *,
        layout: _FrameLayout,
        title: Text | None,
        header: Text | None,
        header_style: str,
        show_border: bool,
    ) -> None:
        """Render shared title/header rows that belong inside the body frame."""
        if not show_border and title:
            title_row = title.copy()
            title_row.style = header_style
            title_row.justify = "center"
            table.add_row(title_row)

        if header and layout.is_header_inside and layout.is_header_top:
            header_row = header.copy()
            if not header_row.style:
                header_row.style = header_style
            table.add_row(header_row)

    def _frame_render_error_below(
        self,
        table: Table,
        *,
        error_message: str | None,
        error_style: str,
    ) -> None:
        """Render shared inline error row when configured below the body."""
        if error_message:
            table.add_row(Text.from_markup(error_message, style=error_style))

    def _frame_pad_body_rows(
        self,
        table: Table,
        *,
        height: int | None,
        show_border: bool,
        footer_rows: int,
    ) -> None:
        """Pad the body area to the configured height before footer rendering."""
        if height is None:
            return

        target_rows = height
        if show_border:
            target_rows -= 2
        target_rows -= footer_rows
        blank_rows_needed = max(0, target_rows - table.row_count)
        self._frame_add_blank_rows(table, blank_rows_needed)

    def _frame_stack_content_and_footer(
        self,
        content: RenderableType,
        *,
        footer: RenderableType | None,
        expand: bool,
    ) -> RenderableType:
        """Stack shared footer below arbitrary content."""
        if footer is None:
            return content

        container = Table.grid(expand=expand)
        container.add_column()
        container.add_row(content)
        container.add_row(footer)
        return container

    def _frame_wrap_inside_side_header(
        self,
        content: RenderableType,
        *,
        header: Text,
        is_left: bool,
        expand: bool,
        body_width: int | None,
    ) -> RenderableType:
        """Place a header beside the body content inside the frame."""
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

    def _frame_wrap_outside_top_header(
        self,
        content: RenderableType,
        *,
        header: Text,
        expand: bool,
        body_width: int | None,
    ) -> RenderableType:
        """Place a header above the framed content."""
        container = Table.grid(expand=expand)
        container.add_column(width=body_width if body_width else None, no_wrap=True)
        container.add_row(header.copy())
        container.add_row(content)
        return container

    def _frame_wrap_outside_side_header(
        self,
        content: RenderableType,
        *,
        header: Text,
        is_left: bool,
        expand: bool,
        width: int | None,
    ) -> RenderableType:
        """Place a header beside the framed content."""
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

    def _frame_wrap_content(
        self,
        content: RenderableType,
        *,
        title: Text | None,
        body_style: str,
        border_style: str,
        expand: bool,
        show_border: bool,
        width: int | None,
    ) -> RenderableType:
        """Apply the shared bordered or borderless wrapper."""
        if not show_border:
            return content
        panel_width = width + 4 if (not expand and width) else None
        return self._frame_wrap_panel(
            content,
            title=title,
            body_style=body_style,
            border_style=border_style,
            expand=expand,
            width=panel_width,
        )

    def _frame_overlay_error(
        self,
        renderable: RenderableType,
        *,
        error_message: str | None,
        error_style: str,
        width: int | None,
    ) -> RenderableType:
        """Overlay a shared error panel over the final renderable."""
        if not error_message:
            return renderable
        aligned_text = Align(
            Text.from_markup(error_message), align="center", vertical="middle"
        )
        panel_kwargs = {
            "title": "Error",
            "style": error_style,
        }
        if width is not None and width > 0:
            panel_kwargs["width"] = width
        return Panel(aligned_text, **panel_kwargs)

    def _frame_render(
        self,
        body_table: Table,
        *,
        layout: _FrameLayout,
        title: Text | None,
        header: Text | None,
        footer: RenderableType | None,
        height: int | None,
        body_style: str,
        header_style: str,
        border_style: str,
        error_style: str,
        error_mode: str,
        show_border: bool,
        width: int | None,
    ) -> RenderableType:
        """Render the shared frame around a subclass-provided body table."""
        self._frame_add_standard_rows(
            body_table,
            layout=layout,
            title=title,
            header=header,
            header_style=header_style,
            show_border=show_border,
        )

        if error_mode == "below":
            self._frame_render_error_below(
                body_table,
                error_message=self._error_message,
                error_style=error_style,
            )

        self._frame_pad_body_rows(
            body_table,
            height=height,
            show_border=show_border,
            footer_rows=1 if footer is not None else 0,
        )

        content: RenderableType = body_table
        if header and layout.is_header_inside and layout.is_header_side:
            content = self._frame_wrap_inside_side_header(
                content,
                header=header,
                is_left=layout.is_header_left,
                expand=layout.expand,
                body_width=layout.body_width,
            )

        content = self._frame_stack_content_and_footer(
            content,
            footer=footer,
            expand=layout.expand,
        )

        renderable = self._frame_wrap_content(
            content,
            title=title,
            body_style=body_style,
            border_style=border_style,
            expand=layout.expand,
            show_border=show_border,
            width=layout.body_width,
        )

        if header and not layout.is_header_inside:
            if layout.is_header_side:
                renderable = self._frame_wrap_outside_side_header(
                    renderable,
                    header=header,
                    is_left=layout.is_header_left,
                    expand=layout.expand,
                    width=width,
                )
            else:
                renderable = self._frame_wrap_outside_top_header(
                    renderable,
                    header=header,
                    expand=layout.expand,
                    body_width=layout.body_width,
                )

        if error_mode == "overlay":
            return self._frame_overlay_error(
                renderable,
                error_message=self._error_message,
                error_style=error_style,
                width=width,
            )

        return renderable
