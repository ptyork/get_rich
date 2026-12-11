from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict


class BaseStyles(TypedDict, total=False):
    """Common frame/chrome styles shared across controls."""

    body_style: str
    """Style for frame body area."""

    header_style: str
    """Style for header text."""

    footer_style: str
    """Style for footer text."""

    border_style: str
    """Style for panel border."""

    show_border: bool
    """Whether to display a border around the control."""

    header_location: str
    """Header placement: inside_top, outside_top, inside_left, outside_left, inside_right, or outside_right."""

    error_style: str
    """Style for validation/error message display."""

    error_mode: str
    """Where errors show. Controls: below or overlay. Dialog: inline (under each control) or summary (listed above the buttons)."""


@dataclass
class _BaseStyles:
    body_style: str = ""
    header_style: str = "bold"
    footer_style: str = "grey70"
    border_style: str = "grey70"
    show_border: bool = True
    header_location: str = "inside_top"
    error_style: str = "bright_white on dark_red"
    error_mode: str = "below"
