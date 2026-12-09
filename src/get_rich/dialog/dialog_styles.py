from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, cast

from ..base_styles import BaseStyles, _BaseStyles


class DialogStyles(BaseStyles, total=False):
    """Style configuration for Dialog."""

    active_control_background: str
    """Background color applied to the currently focused child control."""

    show_control_separator: bool
    """Whether to render a separator line between child controls."""

    control_separator_style: str
    """Style used for separator lines between child controls."""

    control_separator_char: str
    """Character used to draw separator lines between child controls."""


@dataclass
class _DialogStyles(_BaseStyles):
    active_control_background: str = "on grey23"
    show_control_separator: bool = False
    control_separator_style: str = "grey35"
    control_separator_char: str = "─"


def _merge_dialog_styles(
    user_styles: DialogStyles | dict[str, Any] | None = None,
) -> _DialogStyles:
    """Merge user styles with dialog defaults."""
    if user_styles:
        defaults_dict = asdict(_DialogStyles())
        user_dict = cast(dict[str, Any], user_styles)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        return _DialogStyles(**defaults_dict)
    return _DialogStyles()
