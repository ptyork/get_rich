from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any, cast

from ..base_styles import BaseStyles, _BaseStyles

if TYPE_CHECKING:
    from ..chooser.chooser_styles import ChooserStyles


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

    inactive_selection_style: str
    """Style for the highlighted choice while the control isn't active (unfocused in a Dialog, or printed after it finishes)."""

    selected_prefix: str
    """Optional text inserted before the highlighted choice."""

    selected_suffix: str
    """Optional text inserted after the highlighted choice."""

    inactive_selected_prefix: str
    """Text before the chosen choice while the control isn't active. The arrows only mark the cursor, so by default the answer is shown as ( Yes )."""

    inactive_selected_suffix: str
    """Text after the chosen choice while the control isn't active."""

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
    inactive_selection_style: str = "bold"
    selected_prefix: str = "►"
    selected_suffix: str = "◄"
    inactive_selected_prefix: str = "("
    inactive_selected_suffix: str = ")"
    unselected_prefix: str = " "
    unselected_suffix: str = " "
    choice_padding: int = 1
    choice_separator: str = ""


def _merge_confirm_styles(
    user_styles: ConfirmStyles | ChooserStyles | dict[str, Any] | None = None,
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
