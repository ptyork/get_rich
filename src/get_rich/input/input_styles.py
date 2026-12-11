from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import TYPE_CHECKING, Any, cast

from ..base_styles import BaseStyles, _BaseStyles
from ..text_styles import TextEditingStyles, _TextEditingStyles

if TYPE_CHECKING:
    from ..chooser.chooser_styles import ChooserStyles


class InputStyles(TextEditingStyles, BaseStyles, total=False):
    """Style configuration for Input.

    All fields are optional - users only specify what they want to customize.
    """

    prompt_style: str
    """Style for prompt text."""

    prompt_char: str
    """Prompt marker/suffix rendered after the prompt text."""

    prompt_char_style: str
    """Style for prompt character/suffix text."""


@dataclass
class _InputStyles(_TextEditingStyles, _BaseStyles):
    show_border: bool = False
    error_mode: str = "below"
    prompt_style: str = "bold"
    prompt_char: str = "> "
    prompt_char_style: str = "bold"


def _merge_input_styles(
    user_styles: InputStyles | ChooserStyles | dict[str, Any] | None = None,
) -> _InputStyles:
    """Merge user styles with defaults."""
    if user_styles:
        defaults_dict = asdict(_InputStyles())
        user_dict = cast(dict[str, Any], user_styles)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        return _InputStyles(**defaults_dict)
    return _InputStyles()
