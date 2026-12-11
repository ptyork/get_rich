from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from rich.align import Align
from rich.console import Console, ConsoleOptions, RenderableType
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ..base_control import BaseControl
from ..base_styles import _BaseStyles
from ..key_reader import KeyReader, get_key_reader
from ..text_control_utils import safe_from_markup
from .dialog_messages import DialogMessages, _DialogMessages, _merge_dialog_messages
from ..chooser.chooser_styles import ChooserStyles
from .dialog_styles import DialogStyles, _DialogStyles, _merge_dialog_styles

_SHARED_FRAME_PROPS = (
    "body_style",
    "header_style",
    "footer_style",
    "border_style",
    "show_border",
    "header_location",
    "error_style",
)

AnyControl = BaseControl[Any]


@dataclass(frozen=True)
class _NamedControl:
    name: str
    label: Text | None
    control: AnyControl
    initial_width: int | None = None


# Below this many columns for the controls, labels move above them.
_MIN_CONTROL_WIDTH = 20


@dataclass(frozen=True)
class Button:
    """A dialog button.

    `on_press` is called with the dialog when the button is pressed. Return
    False to keep the dialog open (after `add_error`, say); anything else
    closes it and becomes what `run()` returns. A button without `on_press`
    cancels: it closes the dialog and `run()` returns None.

    `Dialog.save` is the usual `on_press` for a Save button: it checks every
    control and returns the dialog's values.
    """

    label: str
    on_press: Callable[[Dialog], Any] | None = None


class Dialog:
    """Several controls in one frame, with Tab between them and a row of buttons.

    The buttons default to Save (`Dialog.save`: check every control, then
    return a dict of each control's value by name) and Cancel (return None).
    Pass `buttons` for others; see `Button`. After `run()`, `pressed` is the
    label of the button that closed the dialog.

    The dialog's hooks wrap its controls' hooks:

    - Start: the dialog's `before_run`, then each control's `before_run` in
      the order the controls were added.
    - Each key: the dialog's `on_key`, then the focused control's `on_key`.
    - A button: its `on_press`. `validate()` runs each control's validators
      and `on_confirm`.
    - End: each control's `after_run`, then the dialog's `after_run`. Each
      control's `result` is set first: its value if a button with `on_press`
      closed the dialog, its cancel value otherwise.

    A control's confirm key (Enter) checks that control and, if it passes,
    moves to the next one, ending on the buttons. Its `should_confirm` only
    checks it. Neither closes the dialog.

    Errors: `validate()` checks every control and moves focus to the first one
    that fails. With the `error_mode` style `inline` (the default), each
    control's error shows under it; with `summary`, they are listed above the
    buttons, worded by the `field_error` message. `add_error` adds one, to a
    control or above the buttons. After a failed check, each edit checks that
    control again, so its error updates or disappears as the user types; any
    edit clears the dialog's own error.

    Not a BaseControl subclass: it renders and runs its controls itself.
    """

    DEFAULT_KEYBINDINGS: dict[str, list[str]] = {
        "next": ["TAB"],
        "previous": ["SHIFT_TAB"],
        "cancel": ["ESC"],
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
        styles: DialogStyles | ChooserStyles | dict[str, Any] | None = None,
        before_run: Callable[[Dialog], None] | None = None,
        after_run: Callable[[Dialog], None] | None = None,
        on_change: Callable[[Dialog], None] | None = None,
        on_key: Callable[[str, Dialog], str | None] | None = None,
        should_confirm: Callable[[Dialog], bool] | None = None,
        buttons: Sequence[Button] | None = None,
    ) -> None:
        """Create an empty dialog; add controls with `add_control`.

        Args:
            console (Console | None):
                Rich Console to draw on. Every added control is switched to it.
            title_text (str | Text | None):
                Frame title. A string may contain Rich markup.
            header_text (str | Text | None):
                Text above the controls.
            footer_text (str | Text | None):
                Text below the buttons. Defaults to key instructions from
                `messages`; an empty string hides it.
            messages (DialogMessages | dict[str, Any] | None):
                Message overrides.
            width (int | None):
                None fits the widest control, 0 fills the terminal, and a
                positive number is the width in columns.
            transient (bool):
                Whether to clear the dialog from the terminal when it closes.
            keybindings (Mapping[str, Sequence[str]] | None):
                Overrides for the `next`, `previous` and `cancel` keys.
            styles (DialogStyles | ChooserStyles | dict[str, Any] | None):
                Style overrides. A chooser preset such as `OCEAN_BLUE` works:
                its frame colors and selection styles apply to the dialog
                and to every control inside that hasn't set its own.
            before_run (Callable[[Dialog], None] | None):
                Called with the dialog once, before its controls' `before_run`.
            after_run (Callable[[Dialog], None] | None):
                Called with the dialog once, after its controls' `after_run`.
            on_change (Callable[[Dialog], None] | None):
                Called with the dialog after a key changes any control's value.
            on_key (Callable[[str, Dialog], str | None] | None):
                Called with each key name and the dialog, before the dialog or
                the focused control handles it. Return None to swallow the
                key, or a key name to handle instead.
            should_confirm (Callable[[Dialog], bool] | None):
                Called with the dialog after it handles each key. Return True
                to press the first button without waiting for the user.
            buttons (Sequence[Button] | None):
                The buttons, left to right. The first is the default: Enter
                on the last control moves to it, and `should_confirm` presses
                it. Esc presses the first button without `on_press`; with
                no such button, Esc does nothing.
                Defaults to Save (`Dialog.save`) and Cancel.
        """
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
        self.result: Any = None
        self.pressed: str | None = None
        self._error_message: str | None = None
        self._controls: list[_NamedControl] = []
        self._focused_index = 0
        self._check_on_edit = False
        self._accepted = False
        self._is_active = True
        self.before_run = before_run
        self.after_run = after_run
        self.on_change = on_change
        self.on_key = on_key
        self.should_confirm = should_confirm

        self.keybindings: dict[str, list[str]] = {
            k: list(v) for k, v in self.DEFAULT_KEYBINDINGS.items()
        }
        if keybindings:
            for action, keys in keybindings.items():
                self.keybindings[action] = list(keys)

        self._buttons: tuple[Button, ...] = (
            tuple(buttons) if buttons is not None else (Button("Save", Dialog.save), Button("Cancel"))
        )
        if not self._buttons:
            raise ValueError("A dialog needs at least one button")
        self._button_index = 0
        self._sync_active_states()

    ################################################################@##########
    # CONTROL REGISTRATION
    ################################################################@##########

    def add_control(self, name: str, label: str | Text | None, control: AnyControl) -> None:
        """Add a control under a label.

        Args:
            name (str):
                The control's key in the dict `run()` returns.
            label (str | Text | None):
                Drawn by the dialog, beside or above the control (see the
                `label_position` style); a string may contain Rich markup.
                The control's own prompt, header and title are then hidden.
                None draws no label: the control uses the full width and
                shows its own prompt or header, such as a `TextArea` with
                `header_text`.
            control (BaseControl):
                The control. Its key hints move to the dialog's footer while
                it has focus.
        """
        if not name:
            raise ValueError("Control name must be non-empty")
        if any(nc.name == name for nc in self._controls):
            raise ValueError(f"Control name '{name}' is already in use")
        initial_width = control.width
        self._inject_dialog_frame_styles(control)
        control.console = self.console
        control._show_label = label is None
        control._show_footer = False
        label_text = Text.from_markup(label) if isinstance(label, str) else label
        self._controls.append(
            _NamedControl(
                name=name,
                label=label_text,
                control=control,
                initial_width=initial_width,
            )
        )
        if not self._is_action_focus() and not self._controls[self._focused_index].control.FOCUSABLE:
            self._move_focus(1)  # focus starts on the first control that can take it
        self._sync_active_states()

    def _inject_dialog_frame_styles(self, control: AnyControl) -> None:
        try:
            control_defaults = type(control.frame_styles)()
        except Exception:
            control_defaults = _BaseStyles()

        target_values = {
            # Controls inherit the dialog's body style from the frame around
            # them, so a focused row's background isn't hidden behind it.
            "body_style": "",
            "header_style": self.styles.header_style,
            "footer_style": self.styles.footer_style,
            "border_style": self.styles.border_style,
            "show_border": False,
            "header_location": self.styles.header_location,
            "error_style": self.styles.error_style,
        }

        for prop in _SHARED_FRAME_PROPS:
            current = getattr(control.frame_styles, prop)
            default = getattr(control_defaults, prop)
            if current == default:
                setattr(control.frame_styles, prop, target_values[prop])

        # A chooser in a dialog shows markers for its answer, since its caret
        # only shows while it has focus.
        if getattr(control.frame_styles, "show_selection_markers", False) is None:
            setattr(control.frame_styles, "show_selection_markers", True)

        # A long list or text scrolls within a few rows instead of taking
        # over the dialog, unless the control set its own height.
        if control.height is None and control.max_height is None:
            control.max_height = self.styles.control_max_height

        # Choosers and Confirm also take the dialog's highlights.
        for prop in ("selection_style", "inactive_selection_style"):
            if hasattr(control.frame_styles, prop):
                if getattr(control.frame_styles, prop) == getattr(control_defaults, prop, None):
                    setattr(control.frame_styles, prop, getattr(self.styles, prop))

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
        # Skip controls that can't take focus, like a Note. The buttons always can.
        while not self._is_action_focus() and not self._controls[self._focused_index].control.FOCUSABLE:
            self._focused_index = (self._focused_index + delta) % slots
        if self._is_action_focus():
            self._button_index = 0  # always arrive on Save
        self._sync_active_states()

    def _sync_active_states(self) -> None:
        for idx, named in enumerate(self._controls):
            named.control.is_active = self._is_active and idx == self._focused_index

    def _render_buttons(self) -> Text:
        """Save and Cancel: padded labels on a background, arrows on the focused one."""
        row = Text()
        for index, label in enumerate(button.label for button in self._buttons):
            if index:
                row.append("  ")
            if self._is_active and self._is_action_focus() and index == self._button_index:
                row.append(f"► {label} ◄", style=self.styles.selection_style)
            else:
                row.append(f"  {label}  ", style=self.styles.button_style)
        return row

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########

    @property
    def value(self) -> dict[str, Any]:
        """Each control's current value, by name. Controls that only show
        something, like a Note, have no value and aren't included."""
        return {nc.name: nc.control.value for nc in self._controls if nc.control.FOCUSABLE}

    ################################################################@##########
    # PUBLIC: helpers for a button's on_press
    ################################################################@##########

    def control(self, name: str) -> AnyControl:
        """The control added under `name`. Raises KeyError if there is none."""
        for nc in self._controls:
            if nc.name == name:
                return nc.control
        raise KeyError(name)

    def validate(self) -> bool:
        """Check every control: its validators, then its `on_confirm`.

        Shows each failing control's error and moves focus to the first one.
        Returns True if they all pass.
        """
        self._error_message = None

        def _confirm_control(control: AnyControl) -> bool:
            confirm_for_dialog = getattr(control, "_confirm_for_dialog", None)
            if callable(confirm_for_dialog):
                return bool(confirm_for_dialog())
            return control._confirm()

        failed = [idx for idx, nc in enumerate(self._controls) if not _confirm_control(nc.control)]
        if failed:
            self._check_on_edit = True
            self._focused_index = failed[0]
            self._sync_active_states()
        return not failed

    def add_error(self, message: str, field: str | None = None) -> None:
        """Show an error: under the control named `field` (moving focus to
        it), or above the buttons if `field` is None. The next edit clears it."""
        if field is None:
            self._error_message = message
            return
        for idx, nc in enumerate(self._controls):
            if nc.name == field:
                nc.control._error_message = message
                if nc.control.FOCUSABLE:
                    self._focused_index = idx
                    self._sync_active_states()
                return
        raise KeyError(field)

    @staticmethod
    def save(dialog: Dialog) -> dict[str, Any] | bool:
        """The usual Save `on_press`: the dialog's values if `validate()` passes, else False."""
        return dialog.value if dialog.validate() else False

    ################################################################@##########
    # RENDERING
    ################################################################@##########

    def _active_bg(self) -> str:
        style = self.styles.active_control_background.strip()
        if not style:
            return ""
        return style if "on " in style else f"on {style}"

    def _focus_brackets(self, renderable: RenderableType, options: ConsoleOptions) -> tuple[Text, Text]:
        """Margin brackets for a focused row: [ ] for one line, tall ones for more."""
        if not self.styles.show_focus_brackets:
            return Text(" "), Text(" ")
        height = len(self.console.render_lines(renderable, options, pad=False))
        if height == 1:
            left, right = Text("["), Text("]")
        elif self.console.legacy_windows or not self.console.encoding.lower().startswith("utf"):
            left = Text("\n".join(["|"] * height))
            right = Text("\n".join(["|"] * height))
        else:
            left = Text("\n".join(["⎡"] + ["⎢"] * (height - 2) + ["⎣"]))
            right = Text("\n".join(["⎤"] + ["⎥"] * (height - 2) + ["⎦"]))
        left.stylize(self.styles.focus_bracket_style)
        right.stylize(self.styles.focus_bracket_style)
        return left, right

    def _get_footer_renderable(self, focus: int | None = None) -> Text | None:
        """Build the dialog footer from footer_text (explicit override) or messages.

        The key hints follow what has focus (`focus`, default the current
        focus): after the dialog's own Tab hint come the focused control's
        keys, such as "↑↓ Navigate" for a chooser, or the buttons' keys.
        """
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
        focus = self._focused_index if focus is None else focus
        if focus >= len(self._controls):
            hints = [self.messages.button_choose_instructions, self.messages.button_confirm_instructions]
        else:
            hints = self._controls[focus].control._key_hints()
        # A dialog can be cancelled only if it has a cancel button for Esc to press.
        cancel_button = next((b for b in self._buttons if b.on_press is None), None)
        esc_hint = (
            ""
            if cancel_button is None
            else self.messages.cancel_instructions.replace("{button}", cancel_button.label)
        )
        parts = [part for part in (self.messages.nav_instructions, *hints, esc_hint) if part]
        if not parts:
            return None
        return Text(
            self.messages.footer_separator.join(parts),
            style=self.styles.footer_style,
        )

    def _resolve_content_width(self, label_width: int) -> int:
        """Return the content width (excluding dialog border) inside the frame.

        `label_width` is the label column's width, added to each labelled
        control's natural width.

        - width=None  → render each control at its natural width, take the max
        - width=0     → console width minus 4 for panel borders
        - width>0     → caller-specified width minus 4 for panel borders
        """
        if self.width is not None and self.width > 0:
            return max(1, self.width - 4)
        if self.width == 0:
            return max(1, self.console.width - 4)
        # width is None → auto-size.
        # Only controls that have an explicit (non-None) width, or whose natural
        # maximum is less than the full console width, contribute to the measurement.
        # Unbounded controls (e.g. TextArea with no width set) are excluded from
        # the measurement pass and will be stretched to fit the resolved width.
        console_width = self.console.width
        max_content_width = max(1, console_width - 4)
        widths: list[int] = []
        for nc in self._controls:
            # A note wraps to whatever width the other controls set.
            if not nc.control.FOCUSABLE and nc.initial_width is None:
                continue
            saved = nc.control.width
            nc.control.width = nc.initial_width
            m = self.console.measure(nc.control._render()).maximum
            nc.control.width = saved
            if nc.initial_width is not None or m < console_width:
                widths.append(min(m, console_width) + (label_width if nc.label is not None else 0))
        widths.append(self._render_buttons().cell_len)
        if self.title_text:
            widths.append(self.title_text.cell_len + 4)
        # Size for the longest footer, so focus changes don't resize the dialog.
        for focus in range(len(self._controls) + 1):
            footer = self._get_footer_renderable(focus)
            if footer is not None:
                fm = self.console.measure(footer).maximum
                if fm < console_width:
                    widths.append(fm)
        if widths:
            return max(1, min(max(widths), max_content_width))
        # All controls are unbounded — fill the console minus the dialog border.
        return max_content_width

    def _render(self) -> RenderableType:
        self._sync_active_states()

        # Fields show their own errors only in inline mode, and never as overlays.
        field_error_mode = "below" if self.styles.error_mode == "inline" else "none"
        for nc in self._controls:
            nc.control.frame_styles.error_mode = field_error_mode

        # ── labels: a column on the left, or a line above each control ────────
        labels = [nc.label for nc in self._controls if nc.label is not None]
        labels_left = bool(labels) and self.styles.label_position == "left"
        label_width = max((label.cell_len for label in labels), default=0) + 2 if labels_left else 0
        if self.width is not None and self.width > 0:
            available = max(1, self.width - 4)
        else:
            available = max(1, self.console.width - 4)
        if labels_left and label_width + _MIN_CONTROL_WIDTH > available:
            labels_left, label_width = False, 0

        # ── resolve and apply widths to every child ───────────────────────────
        content_width = self._resolve_content_width(label_width)
        if labels and not labels_left and self.width is None:
            # Labels above need room for their own line.
            widest_label = max(label.cell_len for label in labels)
            content_width = max(1, min(available, max(content_width, widest_label)))
        for nc in self._controls:
            labelled_beside = labels_left and nc.label is not None
            nc.control.width = max(1, content_width - (label_width if labelled_beside else 0))

        # ── rows, top to bottom: (left margin, content, right margin, style) ──
        # The margins are drawn here rather than by the panel, so a row's
        # style reaches the border and the margins can hold focus brackets.
        rows: list[tuple[Text, RenderableType, Text, str]] = []
        blank = Text(" ")
        if self.header_text:
            header = (
                Text.from_markup(self.header_text)
                if isinstance(self.header_text, str)
                else self.header_text.copy()
            )
            if not header.style and not header.spans:
                header.style = self.styles.header_style
            rows.append((blank, header, blank, ""))

        active_bg = self._active_bg()
        options = self.console.options.update_width(content_width)
        separator = self.styles.control_separator

        for idx, nc in enumerate(self._controls):
            focused = self._is_active and idx == self._focused_index
            rendered = nc.control._render()
            if nc.label is not None:
                label = nc.label.copy()
                label.stylize(self.styles.label_style)
                if focused:
                    label.stylize(self.styles.active_label_style)
                row = Table.grid(expand=False)
                if labels_left:
                    row.add_column(width=label_width, no_wrap=True)
                    row.add_column(width=max(1, content_width - label_width))
                    row.add_row(label, rendered)
                else:
                    row.add_column(width=content_width)
                    row.add_row(label)
                    row.add_row(rendered)
                rendered = row
            left, right = self._focus_brackets(rendered, options) if focused else (blank, blank)
            rows.append((left, rendered, right, active_bg if focused else ""))

            if separator and idx < len(self._controls) - 1:
                # Inside the margins, so it reads as a divider, not part of the frame.
                sep_text = Text(separator * content_width, style=self.styles.control_separator_style)
                sep_text.truncate(content_width, overflow="crop")
                rows.append((blank, sep_text, blank, ""))

        rows.append((blank, Text(""), blank, ""))
        errors = []
        if self.styles.error_mode == "summary":
            errors = [
                self.messages.field_error.format(
                    name=nc.label.plain if nc.label is not None and nc.label.plain else nc.name,
                    error=nc.control._error_message,
                )
                for nc in self._controls
                if nc.control._error_message
            ]
        if self._error_message:
            errors.append(self._error_message)
        for error in errors:
            rows.append((blank, safe_from_markup(error, style=self.styles.error_style), blank, ""))
        if errors:
            rows.append((blank, Text(""), blank, ""))
        buttons = Align.center(self._render_buttons())
        if self._is_active and self._is_action_focus():
            left, right = self._focus_brackets(buttons, options)
            rows.append((left, buttons, right, active_bg))
        else:
            rows.append((blank, buttons, blank, ""))

        footer = self._get_footer_renderable()
        if footer is not None:
            rows.append((blank, Text(""), blank, ""))
            rows.append((blank, footer, blank, ""))

        table = Table.grid(expand=False)
        table.style = self.styles.body_style  # also without a border
        table.add_column(width=1)
        table.add_column(width=content_width)
        table.add_column(width=1)
        for left, middle, right, style in rows:
            table.add_row(left, middle, right, style=style)
        content: RenderableType = table

        # ── panel / border ────────────────────────────────────────────────────
        if self.styles.show_border:
            panel_kw: dict[str, Any] = {
                "title": self.title_text,
                "style": self.styles.body_style,
                "border_style": self.styles.border_style,
                "expand": False,
                "width": content_width + 4,
                "padding": 0,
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
            if key in ("LEFT_ARROW", "UP_ARROW"):
                self._button_index = max(0, self._button_index - 1)
            elif key in ("RIGHT_ARROW", "DOWN_ARROW"):
                self._button_index = min(len(self._buttons) - 1, self._button_index + 1)
            elif key == "ENTER":
                return "press"
            return None

        if not self._controls:
            return None

        focused = self._controls[self._focused_index].control
        intercepted = focused._intercept_key(key)
        if intercepted is None:
            return None

        value_before = focused.value
        action = focused._handle_key(intercepted)
        if focused.value != value_before:
            self._error_message = None
            # Once a field has failed, check it again on every edit.
            if self._check_on_edit or focused._error_message:
                focused._error_message = focused._validate()
        if action == "confirm":
            # Enter checks the field and, if it passes, moves to the next one.
            if focused._confirm():
                self._move_focus(1)
            else:
                focused._prepare()
        elif focused._should_confirm_now():
            focused._confirm()
        return None

    ################################################################@##########
    # BUTTONS
    ################################################################@##########

    def _press(self, button: Button) -> bool:
        """Press a button. Returns whether the dialog closes."""
        if button.on_press is None:
            self.result = None
            self._accepted = False
        else:
            outcome = button.on_press(self)
            if outcome is False:
                return False
            self.result = outcome
            self._accepted = True
        self.pressed = button.label
        return True

    ################################################################@##########
    # PUBLIC: run
    ################################################################@##########

    def run(self, *, reader: KeyReader | None = None) -> Any:
        """Show the dialog until a button closes it; return what that button returned."""
        self.result = None
        self.pressed = None
        self._accepted = False
        self._is_active = True
        if self.before_run:
            self.before_run(self)
        for nc in self._controls:
            if nc.control.before_run:
                nc.control.before_run(nc.control)
            nc.control._prepare()

        cancel_button = next((b for b in self._buttons if b.on_press is None), None)
        with reader or get_key_reader() as key_reader:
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
                    if key == "CTRL_C":  # never a cancel: stop the program, like input()
                        raise KeyboardInterrupt

                    if self.on_key:
                        intercepted = self.on_key(key, self)
                        if intercepted is None:
                            live.update(self._render())
                            live.refresh()
                            continue
                        key = intercepted

                    if key in self.keybindings.get("cancel", []):
                        # Let a focused control with active filter text clear its filter first.
                        if not self._is_action_focus() and self._controls:
                            focused = self._controls[self._focused_index].control
                            if getattr(focused, "filter_text", ""):
                                if focused._intercept_key(key) is None:
                                    live.update(self._render())
                                    live.refresh()
                                    continue
                        # Esc presses the cancel button; with none, it does nothing.
                        if cancel_button is None:
                            continue
                        self._press(cancel_button)
                        break

                    values_before = self.value
                    action = self._handle_key(key)

                    if self.on_change and self.value != values_before:
                        self.on_change(self)

                    pressed = None
                    if action == "press":
                        pressed = self._buttons[self._button_index]
                    elif self.should_confirm and self.should_confirm(self):
                        pressed = self._buttons[0]
                    if pressed is not None and self._press(pressed):
                        break

                    live.update(self._render())
                    live.refresh()

        # Final frame shows the accepted values without active focus chrome.
        self._is_active = False
        self._sync_active_states()
        # A button with on_press accepted the values; Esc or a cancel button didn't.
        accepted = self._accepted
        if accepted and not self.transient:
            self.console.print(self._render())

        for nc in self._controls:
            if accepted:
                nc.control.result = nc.control.value
            else:
                nc.control._cancel()
            if nc.control.after_run:
                nc.control.after_run(nc.control)
        if self.after_run:
            self.after_run(self)

        return self.result
