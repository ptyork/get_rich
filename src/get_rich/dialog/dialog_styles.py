from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, cast

from ..base_styles import BaseStyles, _BaseStyles
from ..chooser.chooser_styles import ChooserStyles


class DialogStyles(BaseStyles, total=False):
    """Style configuration for Dialog.

    `body_style` sets the dialog's background and text color, which every
    control inside inherits unless it sets its own. The chooser presets
    (such as `OCEAN_BLUE`) work as dialog styles too.
    """

    selection_style: str
    """Highlight for the focused Save/Cancel button, and for the highlighted item of any chooser or Confirm inside that hasn't set its own."""

    inactive_selection_style: str
    """Style for the answer of any chooser or Confirm inside, while it doesn't have focus."""

    button_style: str
    """Style for Save/Cancel when they don't have focus. Give it a background so they read as buttons."""

    active_control_background: str
    """Background color applied to the currently focused child control."""

    show_focus_brackets: bool
    """Whether to mark the focused control with brackets in the margins: [ ] beside one line, or tall brackets (⎡⎢⎣ ⎤⎥⎦) around several lines."""

    focus_bracket_style: str
    """Style for the focus brackets."""

    control_separator: str
    """String repeated to draw a line between controls, such as "-" or "─"; the line stops one column short of the border on each side. Empty (the default) draws no lines."""

    control_separator_style: str
    """Style for the separator lines."""

    control_max_height: int | None
    """Most rows a control may take in the dialog when it sets no height or max_height of its own, so one long list can't take over the screen; longer lists and text scroll. None removes the limit."""

    label_position: str
    """Where control labels go: "left" (a column, so controls line up) or "above". Left falls back to above when the dialog is too narrow."""

    label_style: str
    """Style for control labels."""

    active_label_style: str
    """Style added to the focused control's label."""


@dataclass
class _DialogStyles(_BaseStyles):
    selection_style: str = "bold white on grey30"
    inactive_selection_style: str = "bold"
    button_style: str = "white on grey30"
    active_control_background: str = ""
    show_focus_brackets: bool = True
    focus_bracket_style: str = "bold"
    control_separator: str = ""
    control_separator_style: str = "grey35"
    control_max_height: int | None = 8
    error_mode: str = "inline"
    label_position: str = "left"
    label_style: str = ""
    active_label_style: str = "bold"


def _merge_dialog_styles(
    user_styles: DialogStyles | ChooserStyles | dict[str, Any] | None = None,
) -> _DialogStyles:
    """Merge user styles with dialog defaults."""
    if user_styles:
        defaults_dict = asdict(_DialogStyles())
        user_dict = cast(dict[str, Any], user_styles)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        if "border_style" in user_dict and "control_separator_style" not in user_dict:
            defaults_dict["control_separator_style"] = user_dict["border_style"]
        return _DialogStyles(**defaults_dict)
    return _DialogStyles()
