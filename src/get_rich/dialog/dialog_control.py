from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from rich.align import Align
from rich.console import Console, RenderableType
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ..base_control import BaseControl
from ..base_styles import _BaseStyles
from ..confirm.confirm_control import Confirm
from ..key_reader import KeyReader, get_key_reader
from .dialog_messages import DialogMessages, _DialogMessages, _merge_dialog_messages
from .dialog_styles import DialogStyles, _DialogStyles, _merge_dialog_styles

_SHARED_FRAME_PROPS = (
    "body_style",
    "header_style",
    "footer_style",
    "border_style",
    "show_border",
    "header_location",
    "error_style",
    "error_mode",
)

AnyControl = BaseControl[Any]


@dataclass(frozen=True)
class _NamedControl:
    name: str
    control: AnyControl


class Dialog:
    """Compositional multi-control dialog with tab navigation.

    Not a BaseControl subclass — manages its own rendering, width calculation,
    and run loop directly.
    """

    DEFAULT_KEYBINDINGS: dict[str, list[str]] = {
        "next": ["TAB"],
        "previous": ["SHIFT_TAB"],
        "cancel": ["ESC", "CTRL_C"],
    }

    def __init__(
        self,
        *,
        console: Console | None = None,
        title_text: str | Text | None = None,
        header_text: str | Text | None = None,
        footer_text: str | Text | None = None,
        messages: DialogMessages | dict[str, Any] | None = None,
        width: int | None = None,
        transient: bool = True,
        keybindings: Mapping[str, Sequence[str]] | None = None,
        styles: DialogStyles | dict[str, Any] | None = None,
    ) -> None:
        self.console = console or Console()
        self.title_text: Text | None = (
            Text.from_markup(title_text)
            if isinstance(title_text, str) and title_text
            else (title_text if isinstance(title_text, Text) else None)
        )
        self.header_text = header_text
        self.footer_text = footer_text
        self.messages: _DialogMessages = _merge_dialog_messages(messages)
        self.width = width
        self.transient = transient
        self.styles: _DialogStyles = _merge_dialog_styles(styles)
        self.dialog_styles = self.styles  # convenience alias used by existing tests
        self.result: dict[str, Any] | None = None
        self._error_message: str | None = None
        self._controls: list[_NamedControl] = []
        self._focused_index = 0
        self._focus_after_overlay: int | None = None

        self.keybindings: dict[str, list[str]] = {
            k: list(v) for k, v in self.DEFAULT_KEYBINDINGS.items()
        }
        if keybindings:
            for action, keys in keybindings.items():
                self.keybindings[action] = list(keys)

        self._actions = Confirm(
            prompt="",
            choices=["Save", "Cancel"],
            default_index=0,
            console=self.console,
            transient=True,
            messages={
                "nav_instructions": "",
                "confirm_instructions": "",
                "cancel_instructions": "",
            },
        )
        self._sync_active_states()

    ################################################################@##########
    # CONTROL REGISTRATION
    ################################################################@##########

    def add_control(self, name: str, control: AnyControl) -> None:
        if not name:
            raise ValueError("Control name must be non-empty")
        if any(nc.name == name for nc in self._controls):
            raise ValueError(f"Control name '{name}' is already in use")
        self._inject_dialog_frame_styles(control)
        control.console = self.console
        self._controls.append(_NamedControl(name=name, control=control))
        self._sync_active_states()

    def _inject_dialog_frame_styles(self, control: AnyControl) -> None:
        try:
            control_defaults = type(control.frame_styles)()
        except Exception:
            control_defaults = _BaseStyles()

        target_values = {
            "body_style": self.styles.body_style,
            "header_style": self.styles.header_style,
            "footer_style": self.styles.footer_style,
            "border_style": self.styles.border_style,
            "show_border": False,
            "header_location": self.styles.header_location,
            "error_style": self.styles.error_style,
            "error_mode": self.styles.error_mode,
        }

        for prop in _SHARED_FRAME_PROPS:
            current = getattr(control.frame_styles, prop)
            default = getattr(control_defaults, prop)
            if current == default:
                setattr(control.frame_styles, prop, target_values[prop])

    ################################################################@##########
    # FOCUS
    ################################################################@##########

    def _max_focus_index(self) -> int:
        return len(self._controls)

    def _is_action_focus(self) -> bool:
        return self._focused_index == self._max_focus_index()

    def _move_focus(self, delta: int) -> None:
        slots = self._max_focus_index() + 1
        self._focused_index = (self._focused_index + delta) % slots
        self._sync_active_states()

    def _sync_active_states(self) -> None:
        for idx, named in enumerate(self._controls):
            named.control.is_active = idx == self._focused_index
        self._actions.is_active = self._is_action_focus()

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########

    @property
    def value(self) -> dict[str, Any]:
        return {nc.name: nc.control.value for nc in self._controls}

    ################################################################@##########
    # RENDERING
    ################################################################@##########

    def _active_bg(self) -> str:
        style = self.styles.active_control_background.strip()
        if not style:
            return ""
        return style if "on " in style else f"on {style}"

    def _separator_line(self, width: int) -> Text:
        char = self.styles.control_separator_char[:1] or "-"
        return Text(char * max(3, width), style=self.styles.control_separator_style)

    def _get_footer_renderable(self) -> Text | None:
        """Build the dialog footer from footer_text (explicit override) or messages."""
        if self.footer_text is not None:
            if not self.footer_text:
                return None
            footer = (
                self.footer_text.copy()
                if isinstance(self.footer_text, Text)
                else Text.from_markup(self.footer_text)
            )
            if not footer.style and not footer.spans:
                footer.style = self.styles.footer_style
            return footer
        parts = [
            part
            for part in (
                self.messages.nav_instructions,
                self.messages.confirm_instructions,
                self.messages.cancel_instructions,
            )
            if part
        ]
        if not parts:
            return None
        return Text(
            self.messages.footer_separator.join(parts),
            style=self.styles.footer_style,
        )

    def _resolve_content_width(self) -> int:
        """Return the content width (excluding dialog border) to impose on all children.

        - width=None  → render each control at its natural width, take the max
        - width=0     → console width minus 4 for panel borders
        - width>0     → caller-specified width minus 4 for panel borders
        """
        if self.width is not None and self.width > 0:
            return self.width - 4
        if self.width == 0:
            return self.console.width - 4
        # width is None → auto-size.
        # Only controls that have an explicit (non-None) width, or whose natural
        # maximum is less than the full console width, contribute to the measurement.
        # Unbounded controls (e.g. TextArea with no width set) are excluded from
        # the measurement pass and will be stretched to fit the resolved width.
        console_width = self.console.width
        widths: list[int] = []
        for nc in self._controls:
            saved = nc.control.width
            nc.control.width = None
            m = self.console.measure(nc.control._render()).maximum
            nc.control.width = saved
            if m < console_width:
                widths.append(m)
        saved_actions = self._actions.width
        self._actions.width = None
        m = self.console.measure(self._actions._render()).maximum
        self._actions.width = saved_actions
        if m < console_width:
            widths.append(m)
        if self.title_text:
            widths.append(len(self.title_text.plain) + 4)
        footer = self._get_footer_renderable()
        if footer is not None:
            fm = self.console.measure(footer).maximum
            if fm < console_width:
                widths.append(fm)
        if widths:
            return max(widths)
        # All controls are unbounded — fill the console minus the dialog border.
        return console_width - 4

    def _render(self) -> RenderableType:
        self._sync_active_states()

        # ── resolve and apply content width to every child ────────────────────
        content_width = self._resolve_content_width()
        for nc in self._controls:
            nc.control.width = content_width
        self._actions.width = content_width

        # ── body table ────────────────────────────────────────────────────────
        table = Table.grid(expand=False)
        table.add_column(width=content_width)

        active_bg = self._active_bg()

        for idx, nc in enumerate(self._controls):
            row_style = active_bg if idx == self._focused_index else ""
            table.add_row(nc.control._render(), style=row_style)
            if self.styles.show_control_separator and idx < len(self._controls) - 1:
                table.add_row(self._separator_line(content_width))

        table.add_row(Text(""))
        actions_style = active_bg if self._is_action_focus() else ""
        table.add_row(Align.center(self._actions._render()), style=actions_style)

        # ── optional header text ──────────────────────────────────────────────
        content: RenderableType = table
        if self.header_text:
            hw = Table.grid(expand=False)
            hw.add_column()
            header = (
                Text.from_markup(self.header_text)
                if isinstance(self.header_text, str)
                else self.header_text.copy()
            )
            if not header.style and not header.spans:
                header.style = self.styles.header_style
            hw.add_row(header)
            hw.add_row(table)
            content = hw

        # ── optional footer text ──────────────────────────────────────────────
        footer = self._get_footer_renderable()
        if footer is not None:
            fw = Table.grid(expand=False)
            fw.add_column(width=content_width)
            fw.add_row(content)
            fw.add_row(Text(""))
            fw.add_row(footer)
            content = fw

        # ── panel / border ────────────────────────────────────────────────────
        if self.styles.show_border:
            panel_kw: dict[str, Any] = {
                "title": self.title_text,
                "style": self.styles.body_style,
                "border_style": self.styles.border_style,
                "expand": False,
                "width": content_width + 4,
            }
            content = Panel(content, **panel_kw)
        elif self.title_text:
            tw = Table.grid(expand=False)
            tw.add_column()
            title_row = self.title_text.copy()
            title_row.style = self.styles.header_style
            title_row.justify = "center"
            tw.add_row(title_row)
            tw.add_row(content)
            content = tw

        # ── error handling ────────────────────────────────────────────────────
        if self._error_message:
            if self.styles.error_mode == "overlay":
                lines = self.console.render_lines(renderable=content)
                aligned = Align(
                    Text.from_markup(self._error_message),
                    align="center",
                    vertical="middle",
                )
                overlay_kw: dict[str, Any] = {
                    "title": self.messages.error_title,
                    "subtitle": self.messages.error_subtitle,
                    "height": len(lines),
                    "style": self.styles.error_style,
                    "width": content_width + (4 if self.styles.show_border else 0),
                }
                return Panel(aligned, **overlay_kw)
            else:  # "below"
                ew = Table.grid(expand=False)
                ew.add_column()
                ew.add_row(content)
                ew.add_row(Text.from_markup(self._error_message))
                return ew

        return content

    ################################################################@##########
    # KEY HANDLING
    ################################################################@##########

    def _handle_key(self, key: str) -> str | None:
        if key in self.keybindings.get("next", []):
            self._move_focus(1)
            return None

        if key in self.keybindings.get("previous", []):
            self._move_focus(-1)
            return None

        if self._is_action_focus():
            action = self._actions._handle_key(key)
            if action == "confirm":
                selected = self._actions.highlighted_choice.plain.lower()
                return "cancel" if selected == "cancel" else "confirm"
            return None

        if not self._controls:
            return None

        focused = self._controls[self._focused_index].control
        intercepted = focused._intercept_key(key)
        if intercepted is None:
            return None

        action = focused._handle_key(intercepted)
        if action == "confirm":
            focused._confirm()
        return None

    ################################################################@##########
    # CONFIRM / CANCEL
    ################################################################@##########

    def _confirm(self) -> bool:
        for idx, nc in enumerate(self._controls):
            if not nc.control._confirm():
                self._focus_after_overlay = idx
                error_text = nc.control._error_message or f"Invalid value for {nc.name}"
                self._error_message = f"[{self.styles.error_style}]{error_text}[/]"
                return False
        self._error_message = None
        return True

    def _cancel(self) -> None:
        self.result = None

    ################################################################@##########
    # PUBLIC: run
    ################################################################@##########

    def run(self, *, reader: KeyReader | None = None) -> dict[str, Any] | None:
        confirmed = False
        for nc in self._controls:
            nc.control._prepare()

        with reader or get_key_reader() as key_reader:
            with Live(
                self._render(),
                console=self.console,
                transient=self.transient,
                auto_refresh=False,
            ) as live:
                while True:
                    key = key_reader.read_key()
                    if not key:
                        continue

                    # Dismiss dialog-level error overlay on any key,
                    # then return focus to the failing control.
                    if self._error_message:
                        self._error_message = None
                        if self._focus_after_overlay is not None:
                            self._focused_index = self._focus_after_overlay
                            self._focus_after_overlay = None
                        self._sync_active_states()
                        live.update(self._render())
                        live.refresh()
                        continue

                    if key in self.keybindings.get("cancel", []):
                        self._cancel()
                        break

                    action = self._handle_key(key)
                    if action == "cancel":
                        self._cancel()
                        break

                    if action == "confirm":
                        if self._confirm():
                            self.result = self.value
                            confirmed = True
                            break

                    live.update(self._render())
                    live.refresh()

        if confirmed and not self.transient:
            self.console.print(self._render())

        return self.result
