from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import TYPE_CHECKING, Any, cast

from ..base_styles import BaseStyles, _BaseStyles
from ..text_styles import TextEditingStyles, _TextEditingStyles

if TYPE_CHECKING:
    from ..chooser.chooser_styles import ChooserStyles


class TextAreaStyles(TextEditingStyles, BaseStyles, total=False):
    """Style configuration for TextArea.

    All fields are optional - users only specify what they want to customize.
    """


@dataclass
class _TextAreaStyles(_TextEditingStyles, _BaseStyles):
    """Internal TextArea style configuration with defaults.

    Attributes:
        show_border: Whether to display the text area border.
        error_mode: How to display validation errors ("overlay" or other modes).
        input_style: Style string for the text input area.
        inactive_input_style: The text area without its background while inactive.
    """

    show_border: bool = True
    error_mode: str = "overlay"
    input_style: str = "bright_white on grey30"
    inactive_input_style: str | None = ""


def _merge_text_area_styles(
    user_styles: TextAreaStyles | ChooserStyles | dict[str, Any] | None = None,
) -> _TextAreaStyles:
    """Merge user styles with TextArea defaults."""
    if user_styles:
        defaults_dict = asdict(_TextAreaStyles())
        user_dict = cast(dict[str, Any], user_styles)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        return _TextAreaStyles(**defaults_dict)
    return _TextAreaStyles()
