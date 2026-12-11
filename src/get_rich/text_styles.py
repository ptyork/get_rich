from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict


class TextEditingStyles(TypedDict, total=False):
    """Common text-editing style fields shared across controls."""

    input_style: str
    """Style for text content in editable buffers."""

    inactive_input_style: str | None
    """Style for the text while the control isn't active (unfocused in a Dialog, or printed after it finishes). None keeps input_style."""

    caret_style: str
    """Style for caret-highlighted cells/characters."""

    caret_mode: str
    """Caret mode: block, underline, or double_underline."""

    mask_char: str
    """Character used in place of actual character in masked input"""


@dataclass
class _TextEditingStyles:
    input_style: str = ""
    inactive_input_style: str | None = None
    caret_style: str = "blink"
    caret_mode: str = "block"
    mask_char: str = "•"


def _current_input_style(styles: _TextEditingStyles, is_active: bool) -> str:
    """The input style for the control's state: inactive_input_style when inactive, if set."""
    if is_active or styles.inactive_input_style is None:
        return styles.input_style
    return styles.inactive_input_style
