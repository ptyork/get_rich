from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, cast

from ..base_styles import BaseStyles, _BaseStyles


class ConfirmStyles(BaseStyles, total=False):
    """Style configuration for Confirm.

    All fields are optional; users only specify what they want to customize.
    """

    prompt_style: str
    """Style applied to the prompt text."""

    choice_style: str
    """Style applied to non-highlighted choices."""

    selection_style: str
    """Style applied to the currently highlighted choice."""

    selected_prefix: str
    """Optional text inserted before the highlighted choice."""

    selected_suffix: str
    """Optional text inserted after the highlighted choice."""

    unselected_prefix: str
    """Optional text inserted before all non-highlighted choices."""

    unselected_suffix: str
    """Optional text inserted after all non-highlighted choices."""

    choice_padding: int
    """Number of spaces to add before and after each choice label."""

    choice_separator: str
    """Text inserted between each choice."""


@dataclass
class _ConfirmStyles(_BaseStyles):
    show_border: bool = False
    error_mode: str = "below"
    prompt_style: str = "bold"
    choice_style: str = ""
    selection_style: str = "bold white on grey30"
    selected_prefix: str = "►"
    selected_suffix: str = "◄"
    unselected_prefix: str = " "
    unselected_suffix: str = " "
    choice_padding: int = 1
    choice_separator: str = ""


def _merge_confirm_styles(
    user_styles: ConfirmStyles | dict[str, Any] | None = None,
) -> _ConfirmStyles:
    """Merge user styles with defaults."""
    if user_styles:
        defaults_dict = asdict(_ConfirmStyles())
        user_dict = cast(dict[str, Any], user_styles)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        defaults_dict["choice_padding"] = max(0, int(defaults_dict["choice_padding"]))
        return _ConfirmStyles(**defaults_dict)
    return _ConfirmStyles()
