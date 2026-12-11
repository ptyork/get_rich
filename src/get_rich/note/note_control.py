from __future__ import annotations

from collections.abc import Callable
from typing import Any

from rich.console import Console, RenderableType
from rich.table import Table
from rich.text import Text

from ..base_control import BaseControl, _BodyRenderSpace
from .note_styles import NoteStyles, _NoteStyles, _merge_note_styles


class Note(BaseControl[None]):
    """Plain text: a warning, a hint, a status line.

    In a Dialog it can't take focus, Tab skips it, and it isn't in the
    dialog's values. Set `text` at any time, from an `on_change` hook for
    example, to change what it says. On its own, `run()` prints it.
    """

    FOCUSABLE = False
    CANCELLABLE = False

    ################################################################@##########
    # INIT: __init__
    ################################################################@##########
    def __init__(
        self,
        text: str | Text = "",
        *,
        console: Console | None = None,
        title_text: str | Text | None = None,
        header_text: str | Text | None = None,
        footer_text: str | Text | None = None,
        width: int | None = None,
        min_width: int | None = None,
        max_width: int | None = None,
        styles: NoteStyles | dict[str, Any] | None = None,
        before_run: Callable[[Note], None] | None = None,
        after_run: Callable[[Note], None] | None = None,
    ) -> None:
        """Initialize a Note.

        Args:
            text (str | Text):
                What the note says. A string may contain Rich markup. Long
                text wraps to the width the note is given.
            styles (NoteStyles | dict[str, Any] | None):
                Style overrides, such as a preset: NOTE_DANGER, NOTE_WARNING,
                NOTE_SUCCESS or NOTE_INFO.
        """
        merged_styles = _merge_note_styles(styles)
        super().__init__(
            console=console,
            title_text=title_text,
            header_text=header_text,
            footer_text=footer_text,
            width=width,
            min_width=min_width,
            max_width=max_width,
            styles=merged_styles,
            before_run=before_run,
            after_run=after_run,
        )
        self.styles: _NoteStyles = merged_styles
        self.text = text
        self.is_active = False

    ################################################################@##########
    # PROPERTY: text
    ################################################################@##########
    @property
    def text(self) -> Text:
        """What the note says. Set it to a string (Rich markup) or a Text."""
        return self._text

    @text.setter
    def text(self, value: str | Text) -> None:
        self._text = Text.from_markup(value) if isinstance(value, str) else value

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########
    @property
    def value(self) -> None:
        return None

    ################################################################@##########
    # INTERNAL: _glyph_in_title
    ################################################################@##########
    def _glyph_in_title(self) -> bool:
        if not self.styles.glyph:
            return False
        if self.styles.glyph_position == "title":
            return True
        title_shown = self.title_text is not None and self._show_label
        return self.styles.glyph_position == "auto" and title_shown

    ################################################################@##########
    # OVERRIDE: _render_at_current_width
    ################################################################@##########
    def _render_at_current_width(self) -> RenderableType:
        if self.title_text is None:
            return super()._render_at_current_width()
        # The title takes header_style, even on a border (which would color
        # it like the border), so it reads against the note's own background.
        title = self.title_text
        decorated = title.copy()
        if self._glyph_in_title():
            # ! Warning !: the glyph on both sides of the title.
            glyph = Text(self.styles.glyph, style=self.styles.glyph_style)
            decorated = Text.assemble(glyph, " ", decorated, " ", glyph)
        decorated.stylize_before(self.frame_styles.header_style)
        self.title_text = decorated
        try:
            return super()._render_at_current_width()
        finally:
            self.title_text = title

    ################################################################@##########
    # OVERRIDE: _render_body
    ################################################################@##########
    def _render_body(self, body_space: _BodyRenderSpace) -> Table:
        # A set width (or a Dialog's) fills it, so a colored note is a solid block.
        sized = self.width is not None
        table = Table.grid(expand=sized)
        if sized:
            table.width = body_space.width
        pad = self.styles.padding
        glyph = self.styles.glyph and not self._glyph_in_title()
        if pad:
            table.add_column(width=pad)
        if glyph:
            # Its own column, so wrapped lines line up under the text.
            table.add_column(no_wrap=True)
        table.add_column(ratio=1 if sized else None)
        if pad:
            table.add_column(width=pad)

        text = self.text.copy()
        text.stylize_before(self.styles.text_style)
        cells: list[RenderableType] = [Text("")] * bool(pad)
        if glyph:
            cells.append(Text(self.styles.glyph + " ", style=self.styles.glyph_style))
        cells.append(text)
        cells += [Text("")] * bool(pad)
        table.add_row(*cells)
        return table

    ################################################################@##########
    # OVERRIDE: _handle_key / _confirm / _key_hints
    ################################################################@##########
    def _handle_key(self, key: str) -> str | None:
        return None  # a note never has focus

    def _confirm(self) -> bool:
        return True

    def _key_hints(self) -> list[str]:
        return []

    ################################################################@##########
    # OVERRIDE: run
    ################################################################@##########
    def run(self, *, reader: Any = None) -> None:
        """Print the note and return None. There's nothing to answer."""
        if self.before_run:
            self.before_run(self)
        self.console.print(self._render())
        if self.after_run:
            self.after_run(self)
