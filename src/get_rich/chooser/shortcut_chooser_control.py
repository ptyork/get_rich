from __future__ import annotations

from typing import Any, Callable, Iterable, Mapping, Sequence

from rich.console import Console, RenderableType
from rich.text import Text

from .chooser_control import Chooser
from .chooser_messages import ChooserMessages
from .chooser_styles import ChooserStyles


class ShortcutChooser(Chooser):
    """One item from a list, picked by pressing its key.

    Without `shortcut_keys` the items are numbered 1 to 9, then 0. A
    shortcut moves the highlight; with `no_confirm=True` it also confirms.
    `run()` returns `(choice, index)`, or `(None, None)` if cancelled.

    Example:
        >>> action, _ = ShortcutChooser(
        ...     choices=["New", "Open", "Quit"], shortcut_keys=["n", "o", "q"], no_confirm=True
        ... ).run()
    """

    ################################################################@##########
    # INIT: __init__
    ################################################################@##########
    def __init__(
        self,
        *,
        choices: Iterable[str],
        shortcut_keys: Sequence[str] | None = None,
        no_confirm: bool = False,
        show_shortcuts: bool = True,
        strict_mode: bool = False,
        # enable_filtering is managed internally by ShortcutChooser
        selected_index: int | None = None,
        selected_value: str | None = None,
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
        before_run: Callable[["ShortcutChooser"], None] | None = None,
        after_run: Callable[["ShortcutChooser"], None] | None = None,
        on_change: Callable[["ShortcutChooser"], None] | None = None,
        on_key: Callable[[str, "ShortcutChooser"], str | None] | None = None,
        on_confirm: Callable[..., bool | str] | None = None,
        should_confirm: Callable[["ShortcutChooser"], bool] | None = None,
    ) -> None:
        """
        Initialize a ShortcutChooser.

        Args:
            shortcut_keys (Sequence[str] | None):
                Optional list of keys corresponding to each choice. If None,
                auto mode uses 1-9, 0 for choices. If provided, can be
                shorter/longer than choices list.
            no_confirm (bool):
                If True, pressing a shortcut key immediately confirms the selection.
            show_shortcuts (bool):
                If True (default), shows shortcut keys in the display.
            strict_mode (bool):
                If True, raises exceptions for misconfigured keys (duplicates,
                too few, or too many keys). If False (default), tolerates these
                conditions.
        """
        self.shortcut_keys: list[str] = []
        self.shortcut_key_to_index: dict[str, int] = {}
        self.no_confirm: bool = no_confirm
        self.show_shortcuts: bool = show_shortcuts
        self.strict_mode: bool = strict_mode
        self.auto_mode: bool = shortcut_keys is None

        super().__init__(
            choices=choices,
            title_text=title_text,
            header_text=header_text,
            height=height,
            max_height=max_height,
            width=width,
            min_width=min_width,
            max_width=max_width,
            selected_index=selected_index,
            selected_value=selected_value,
            keybindings=keybindings,
            wrap_navigation=wrap_navigation,
            styles=styles,
            messages=messages,
            console=console,
            transient=transient,
            cancellable=cancellable,
            before_run=before_run,
            after_run=after_run,
            on_change=on_change,
            on_key=on_key,
            on_confirm=on_confirm,
            should_confirm=should_confirm,
        )

        """Initialize shortcut key mappings."""
        num_choices = len(self.all_choices)

        if shortcut_keys is None:
            # Auto mode: use 1-9, 0 for up to the first 10 choices
            self.shortcut_keys = [
                str((i + 1) % 10) for i in range(min(num_choices, 10))
            ]
        else:
            # Check for issues
            if self.strict_mode:
                test_set = set(shortcut_keys)
                if len(test_set) != num_choices:
                    raise ValueError(
                        f"Must have exactly {num_choices} unique shortcut keys"
                    )

            # Use only the keys we need
            self.shortcut_keys = list(shortcut_keys)[:num_choices]

        # Build the mapping from key to index and update the choices
        self.shortcut_key_to_index = {}
        for i, key in enumerate(self.shortcut_keys):
            # In non-strict mode, later duplicates overwrite earlier ones
            self.shortcut_key_to_index[key] = i
            if self.show_shortcuts:
                self.all_choices[i].shortcut_key = key

    ################################################################@##########
    # OVERRIDE: _get_footer_renderable
    ################################################################@##########
    def _get_footer_renderable(self) -> RenderableType | None:
        """Show only navigation guidance for shortcut mode."""
        if self.footer_text is not None:
            return super()._get_footer_renderable()
        return self._build_footer_text(
            footer_parts=[self.messages.nav_instructions],
            footer_separator=self.messages.footer_separator,
        )

    ################################################################@##########
    # OVERRIDE: _choice_text
    ################################################################@##########
    def _choice_text(self, choice: Chooser.Choice) -> Text:
        """The choice with its shortcut key in front, if it has one."""
        if not choice.shortcut_key:
            return choice.value.copy()
        prefix = Text(choice.shortcut_key, style=self.styles.shortcut_prefix_style)
        return Text.assemble(prefix, " ", choice.value)

    ################################################################@##########
    # OVERRIDE: _handle_other_key
    ################################################################@##########
    def _handle_other_key(self, key: str) -> bool:
        """Handle shortcut keys for direct selection."""
        if key in self.shortcut_key_to_index:
            # Set the filtered index to the shortcut's target
            index = self.shortcut_key_to_index[key]
            self.highlighted_choice = self.all_choices[index]

            if self.no_confirm:
                # Immediately confirm selection
                return True
        return False
