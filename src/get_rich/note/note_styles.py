from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, cast

from ..base_styles import BaseStyles, _BaseStyles


class NoteStyles(BaseStyles, total=False):
    """Style configuration for Note.

    All fields are optional; users only specify what they want to customize.
    """

    text_style: str
    """Style for the note's text."""

    glyph: str
    """A symbol marking the kind of note, such as !. Empty (the default) shows none. Emoji-capable symbols like ⚠ or ✔ may be drawn as color pictures, two columns wide."""

    glyph_style: str
    """Style for the glyph."""

    glyph_position: str
    """Where the glyph goes: "title" (on both sides of the title: ⚠ Warning ⚠), "text" (before the text, with wrapped lines indented to match), or "auto" (the title if one is shown, otherwise the text)."""

    padding: int
    """Blank columns on each side of the text, so text on a colored background doesn't touch its edges."""


@dataclass
class _NoteStyles(_BaseStyles):
    show_border: bool = False
    text_style: str = ""
    glyph: str = ""
    glyph_style: str = "bold"
    glyph_position: str = "auto"
    padding: int = 0


def _merge_note_styles(
    user_styles: NoteStyles | dict[str, Any] | None = None,
) -> _NoteStyles:
    """Merge user styles with defaults."""
    defaults_dict = asdict(_NoteStyles())
    user_dict = cast(dict[str, Any], user_styles or {})
    for key in defaults_dict:
        if key in user_dict:
            defaults_dict[key] = user_dict[key]
    defaults_dict["padding"] = max(0, int(defaults_dict["padding"]))
    return _NoteStyles(**defaults_dict)


# Each kind has its own glyph, so it's recognizable with no color at all.
# The glyphs are in every common terminal font and aren't emoji, so no
# terminal swaps in a color picture (✖ ⚠ ✔ ℹ all get swapped, and Fira Code
# has none of them).
#
# Danger, warning and success are fixed colors on their own background, so
# they look the same in any theme or dialog. Each color is in the 256-color
# palette, so terminals without truecolor show exactly the same thing, and
# text, title and border all pass WCAG AA (4.5:1). Info is just the glyph, in
# the surrounding colors.

NOTE_DANGER: NoteStyles = {
    "body_style": "#ffffff on #af0000",
    "border_style": "#ffffff",
    "header_style": "bold #ffffff",
    "glyph": "×",
    "padding": 1,
}

NOTE_WARNING: NoteStyles = {
    "body_style": "#000000 on #ffd75f",
    "border_style": "#000000",
    "header_style": "bold #000000",
    "glyph": "!",
    "padding": 1,
}

NOTE_SUCCESS: NoteStyles = {
    "body_style": "#ffffff on #008700",
    "border_style": "#ffffff",
    "header_style": "bold #ffffff",
    "glyph": "✓",
    "padding": 1,
}

NOTE_INFO: NoteStyles = {
    "glyph": "i",
    "padding": 1,
}
