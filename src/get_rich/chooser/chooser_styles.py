from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Any, cast

from ..base_styles import BaseStyles, _BaseStyles
from ..text_styles import TextEditingStyles, _TextEditingStyles


class ChooserStyles(BaseStyles, total=False):
    """Style configuration that users can provide to override defaults.

    All fields are optional - users only specify what they want to customize.
    """

    # Text styling
    selection_style: str
    """Style for the selected choice item."""

    selection_caret: str
    """The character(s) displayed before the selected choice."""

    # Table options
    option_padding: tuple[int, int] | tuple[int, int, int, int]
    """Padding for table cells. Can be (vertical, horizontal) or (top, right, bottom, left)."""

    scroll_indicator_style: str
    """Style for the scroll indicator arrows."""

    scroll_indicator_up: str
    """Character(s) for the scroll up indicator."""

    scroll_indicator_down: str
    """Character(s) for the scroll down indicator."""

    filter_input: TextEditingStyles
    """Shared text-editing styles for the filter input line."""

    shortcut_prefix_style: str
    """Style for shortcut number prefixes (ShortcutChooser in auto mode only)."""

    full_path_style: str
    """Style for displaying full file paths in choices when applicable (FileChooser only)."""

    checkbox_checked: str
    """Character(s) shown for a checked item (MultiChooser only)."""

    checkbox_unchecked: str
    """Character(s) shown for an unchecked item (MultiChooser only)."""

@dataclass
class _ChooserStyles(_BaseStyles):
    error_mode: str = "overlay"
    selection_style: str = "bold white on grey30"
    selection_caret: str = "▶"
    option_padding: tuple[int, int] | tuple[int, int, int, int] = (0, 0)
    filter_input: _TextEditingStyles = field(
        default_factory=lambda: _TextEditingStyles(input_style="cyan")
    )
    scroll_indicator_style: str = "grey50"
    scroll_indicator_up: str = "··· ▲ ···"
    scroll_indicator_down: str = "··· ▼ ···"
    shortcut_prefix_style: str = "grey70"
    full_path_style: str = "grey70"
    checkbox_checked: str = "☒"
    checkbox_unchecked: str = "☐"


def _merge_styles(
    user_styles: ChooserStyles | dict[str, Any] | None = None,
) -> _ChooserStyles:
    """Merge user styles with defaults."""
    if user_styles:
        defaults_dict = asdict(_ChooserStyles())
        user_dict = cast(dict[str, Any], user_styles)
        # Only update with keys that are in defaults
        for key in defaults_dict:
            if key in user_dict:
                if key == "filter_input" and isinstance(user_dict[key], dict):
                    merged_filter_input = dict(defaults_dict[key])
                    merged_filter_input.update(user_dict[key])
                    defaults_dict[key] = merged_filter_input
                else:
                    defaults_dict[key] = user_dict[key]
        defaults_dict["filter_input"] = _TextEditingStyles(
            **defaults_dict["filter_input"]
        )
        return _ChooserStyles(**defaults_dict)
    return _ChooserStyles()


# Preset style themes for easy customization
OCEAN_BLUE: ChooserStyles = {
    "body_style": "white on blue3",
    "selection_style": "bold black on bright_cyan",
    "header_style": "bold bright_cyan",
    "footer_style": "bright_blue",
    "border_style": "blue",
    "filter_input": {"input_style": "bright_cyan"},
}

FOREST_GREEN: ChooserStyles = {
    "body_style": "white on dark_green",
    "selection_style": "bold black on bright_green",
    "header_style": "bold bright_green",
    "footer_style": "bright_green",
    "border_style": "green",
    "filter_input": {"input_style": "bright_green"},
}

SUNSET_ORANGE: ChooserStyles = {
    "body_style": "bright_white on orange4",
    "selection_style": "bold black on bright_yellow",
    "selection_caret": "☀",
    "header_style": "bold bright_yellow",
    "footer_style": "bright_yellow",
    "border_style": "bright_yellow",
    "filter_input": {"input_style": "bright_yellow"},
}

PURPLE_HAZE: ChooserStyles = {
    "body_style": "plum1 on purple4",
    "selection_style": "bold black on plum2",
    "header_style": "bold plum3",
    "footer_style": "plum3",
    "border_style": "plum3",
    "filter_input": {"input_style": "plum3"},
}

CYBERPUNK: ChooserStyles = {
    "body_style": "bright_cyan on grey11",
    "selection_style": "bold black on bright_magenta",
    "header_style": "bold bright_magenta",
    "footer_style": "bright_cyan",
    "border_style": "bright_magenta",
    "filter_input": {
        "input_style": "bold bright_magenta",
        "caret_style": "blink bright_yellow",
    },
}

MATRIX: ChooserStyles = {
    "body_style": "green on black",
    "selection_style": "bold black on bright_green",
    "selection_caret": "►",
    "header_style": "bold bright_green",
    "footer_style": "green",
    "border_style": "bright_green",
    "filter_input": {
        "input_style": "bold bright_green",
        "caret_style": "blink bright_green",
    },
}

BUBBLEGUM: ChooserStyles = {
    "body_style": "black on bright_magenta",
    "selection_style": "bold bright_magenta on bright_white",
    "selection_caret": "★",
    "header_style": "bold bright_white",
    "footer_style": "bright_white",
    "border_style": "bright_white",
    "filter_input": {"input_style": "bold bright_white"},
}

TERMINAL_CLASSIC: ChooserStyles = {
    "body_style": "bright_green on black",
    "selection_style": "reverse",
    "selection_caret": ">",
    "header_style": "bold bright_white",
    "footer_style": "bright_green",
    "border_style": "bright_green",
    "filter_input": {"input_style": "bright_green"},
}

MIDNIGHT_BLUE: ChooserStyles = {
    "body_style": "bright_white on blue3",
    "selection_style": "bold blue3 on bright_white",
    "header_style": "bold bright_white",
    "footer_style": "light_steel_blue1",
    "border_style": "light_steel_blue1",
    "filter_input": {"input_style": "bold light_steel_blue"},
}

CREAMSICLE: ChooserStyles = {
    "body_style": "black on bright_yellow",
    "selection_style": "bold bright_yellow on red",
    "selection_caret": "►",
    "header_style": "bold red",
    "footer_style": "yellow",
    "border_style": "red",
    "filter_input": {"input_style": "bold red"},
}
