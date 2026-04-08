from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict


class TextEditingStyles(TypedDict, total=False):
    """Common text-editing style fields shared across controls."""

    input_style: str
    """Style for text content in editable buffers."""

    caret_style: str
    """Style for caret-highlighted cells/characters."""

    caret_mode: str
    """Caret mode: block, underline, or double_underline."""

    mask_char: str
    """Character used in place of actual character in masked input"""


@dataclass
class _TextEditingStyles:
    input_style: str = ""
    caret_style: str = "blink bright_white"
    caret_mode: str = "block"
    mask_char: str = "*"
