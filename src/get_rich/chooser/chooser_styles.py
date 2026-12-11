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

    inactive_selection_style: str
    """Style for the selected choice item while the chooser isn't active (unfocused in a Dialog, or printed after it finishes)."""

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

    show_selection_markers: bool | None
    """Show a marker beside each choice for whether it's chosen. None uses the control's default: off for Chooser, on for MultiChooser. A Dialog turns it on."""

    selected_marker: str | None
    """Marker beside a chosen item. None uses the control's default: ● for Chooser, ☒ for MultiChooser."""

    unselected_marker: str | None
    """Marker beside an item that isn't chosen. None uses the control's default: ○ for Chooser, ☐ for MultiChooser."""

@dataclass
class _ChooserStyles(_BaseStyles):
    error_mode: str = "overlay"
    selection_style: str = "bold white on grey30"
    inactive_selection_style: str = "bold"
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
    show_selection_markers: bool | None = None
    selected_marker: str | None = None
    unselected_marker: str | None = None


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
        # Follow a custom/theme footer_style for muted secondary accents unless overridden,
        # so light and dark themes keep readable contrast on scroll arrows, paths and shortcuts.
        if "footer_style" in user_dict:
            for accent_key in ("shortcut_prefix_style", "full_path_style", "scroll_indicator_style"):
                if accent_key not in user_dict:
                    defaults_dict[accent_key] = user_dict["footer_style"]
        defaults_dict["filter_input"] = _TextEditingStyles(
            **defaults_dict["filter_input"]
        )
        return _ChooserStyles(**defaults_dict)
    return _ChooserStyles()


class ThemeStyles(ChooserStyles, total=False):
    """A theme: chooser styles plus the parts only a Dialog has.

    Every control takes a theme and uses the keys that apply to it.
    """

    button_style: str
    """Style for a Dialog's buttons when they don't have focus."""

    focus_bracket_style: str
    """Style for the brackets that mark a Dialog's focused control."""


# Built-in themes. Colors are fixed (hex) rather than the terminal's own
# palette names, so a theme looks the same in every terminal. Every text color
# has at least 4.5:1 contrast with the background it sits on, and every border
# at least 3:1 (WCAG AA), in truecolor and in Rich's 256-color fallback;
# tests/test_themes.py checks this.

# Originals.
OCEAN_BLUE: ThemeStyles = {
    "body_style": "#ffffff on #0b2e5c",
    "selection_style": "bold #0b2e5c on #5fd7ff",
    "inactive_selection_style": "bold #5fd7ff",
    "header_style": "bold #5fd7ff",
    "footer_style": "#a8d8ff",
    "border_style": "#4a90d9",
    "button_style": "#ffffff on #1f5296",
    "focus_bracket_style": "bold #5fd7ff",
    "filter_input": {"input_style": "#5fd7ff"},
}

FOREST_GREEN: ThemeStyles = {
    "body_style": "#effff2 on #103b22",
    "selection_style": "bold #103b22 on #7ee08a",
    "inactive_selection_style": "bold #7ee08a",
    "header_style": "bold #7ee08a",
    "footer_style": "#b8e8c0",
    "border_style": "#5cc27a",
    "button_style": "#effff2 on #2e7346",
    "focus_bracket_style": "bold #7ee08a",
    "filter_input": {"input_style": "#7ee08a"},
}

SUNSET_ORANGE: ThemeStyles = {
    "body_style": "#fff3e0 on #5a2600",
    "selection_style": "bold #5a2600 on #ffcf4d",
    "inactive_selection_style": "bold #ffcf4d",
    "selection_caret": "◆",
    "header_style": "bold #ffcf4d",
    "footer_style": "#ffd9a8",
    "border_style": "#ff9a3c",
    "button_style": "#fff3e0 on #8a4200",
    "focus_bracket_style": "bold #ffcf4d",
    "filter_input": {"input_style": "#ffcf4d"},
}

PURPLE_HAZE: ThemeStyles = {
    "body_style": "#f3dcff on #3b1466",
    "selection_style": "bold #3b1466 on #d9b3ff",
    "inactive_selection_style": "bold #d9b3ff",
    "header_style": "bold #d9b3ff",
    "footer_style": "#e0c8ff",
    "border_style": "#b388ff",
    "button_style": "#ffffff on #6a35b0",
    "focus_bracket_style": "bold #d9b3ff",
    "filter_input": {"input_style": "#d9b3ff"},
}

CYBERPUNK: ThemeStyles = {
    "body_style": "#00f0ff on #121212",
    "selection_style": "bold #121212 on #ff4fd8",
    "inactive_selection_style": "bold #ff4fd8",
    "header_style": "bold #ff4fd8",
    "footer_style": "#00f0ff",
    "border_style": "#ff4fd8",
    "button_style": "#00f0ff on #303030",
    "focus_bracket_style": "bold #ff4fd8",
    "filter_input": {"input_style": "#ff4fd8", "caret_style": "blink #ffe600"},
}

MATRIX: ThemeStyles = {
    "body_style": "#00d84a on #000000",
    "selection_style": "bold #000000 on #7dff9a",
    "inactive_selection_style": "bold #7dff9a",
    "selection_caret": "►",
    "header_style": "bold #7dff9a",
    "footer_style": "#00d84a",
    "border_style": "#00d84a",
    "button_style": "#7dff9a on #0f3d1c",
    "focus_bracket_style": "bold #7dff9a",
    "filter_input": {"input_style": "#7dff9a", "caret_style": "blink #7dff9a"},
}

BUBBLEGUM: ThemeStyles = {
    "body_style": "#3d0b2e on #ffd6ec",
    "selection_style": "bold #ffffff on #b0175e",
    "inactive_selection_style": "bold #b0175e",
    "selection_caret": "★",
    "header_style": "bold #8c1150",
    "footer_style": "#6e1745",
    "border_style": "#b8306f",
    "button_style": "#3d0b2e on #f5a3cf",
    "focus_bracket_style": "bold #b0175e",
    "filter_input": {"input_style": "#b0175e"},
}

TERMINAL_CLASSIC: ThemeStyles = {
    "body_style": "#33ff33 on #000000",
    "selection_style": "reverse",
    "inactive_selection_style": "bold #ffffff",
    "selection_caret": ">",
    "header_style": "bold #ffffff",
    "footer_style": "#33ff33",
    "border_style": "#33ff33",
    "button_style": "#33ff33 on #1a4d1a",
    "focus_bracket_style": "bold #ffffff",
    "filter_input": {"input_style": "#33ff33"},
}

MIDNIGHT_BLUE: ThemeStyles = {
    "body_style": "#eef0ff on #191970",
    "selection_style": "bold #191970 on #eef0ff",
    "inactive_selection_style": "bold #eef0ff",
    "header_style": "bold #eef0ff",
    "footer_style": "#c6ccff",
    "border_style": "#9aa4ff",
    "button_style": "#eef0ff on #3a3aa8",
    "focus_bracket_style": "bold #eef0ff",
    "filter_input": {"input_style": "#eef0ff"},
}

CREAMSICLE: ThemeStyles = {
    "body_style": "#3a1c00 on #fff0dc",
    "selection_style": "bold #ffffff on #a83e00",
    "inactive_selection_style": "bold #a83e00",
    "selection_caret": "►",
    "header_style": "bold #a83e00",
    "footer_style": "#7a3d10",
    "border_style": "#c25e0a",
    "button_style": "#3a1c00 on #ffc98a",
    "focus_bracket_style": "bold #a83e00",
    "filter_input": {"input_style": "#a83e00"},
}

# Light, plain text on white.
PAPER: ThemeStyles = {
    "body_style": "#1a1a1a on #ffffff",
    "selection_style": "bold #ffffff on #0050a0",
    "inactive_selection_style": "bold #0050a0",
    "header_style": "bold #000000",
    "footer_style": "#555555",
    "border_style": "#767676",
    "button_style": "#1a1a1a on #d9d9d9",
    "focus_bracket_style": "bold #0050a0",
    "filter_input": {"input_style": "#0050a0"},
}

# Popular editor and terminal themes, from their published palettes. Where a
# palette color fell short of the contrast floor, the nearest passing color
# from the same palette (or a slightly deeper shade of it) is used instead.
DRACULA: ThemeStyles = {
    "body_style": "#f8f8f2 on #282a36",
    "selection_style": "bold #282a36 on #bd93f9",
    "inactive_selection_style": "bold #bd93f9",
    "header_style": "bold #ff79c6",
    "footer_style": "#8be9fd",
    "border_style": "#bd93f9",
    "button_style": "#f8f8f2 on #44475a",
    "focus_bracket_style": "bold #bd93f9",
    "filter_input": {"input_style": "#bd93f9"},
}

NORD: ThemeStyles = {
    "body_style": "#d8dee9 on #303540",
    "selection_style": "bold #303540 on #88c0d0",
    "inactive_selection_style": "bold #88c0d0",
    "header_style": "bold #88c0d0",
    "footer_style": "#a3b5cc",
    "border_style": "#81a1c1",
    "button_style": "#eceff4 on #4c566a",
    "focus_bracket_style": "bold #88c0d0",
    "filter_input": {"input_style": "#88c0d0"},
}

GRUVBOX_DARK: ThemeStyles = {
    "body_style": "#ebdbb2 on #282828",
    "selection_style": "bold #282828 on #fabd2f",
    "inactive_selection_style": "bold #fabd2f",
    "header_style": "bold #fe8019",
    "footer_style": "#a89984",
    "border_style": "#a89984",
    "button_style": "#ebdbb2 on #504945",
    "focus_bracket_style": "bold #fabd2f",
    "filter_input": {"input_style": "#8ec07c"},
}

GRUVBOX_LIGHT: ThemeStyles = {
    "body_style": "#3c3836 on #fbf1c7",
    "selection_style": "bold #fbf1c7 on #9d0006",
    "inactive_selection_style": "bold #9d0006",
    "header_style": "bold #af3a03",
    "footer_style": "#665c54",
    "border_style": "#928374",
    "button_style": "#3c3836 on #d5c4a1",
    "focus_bracket_style": "bold #9d0006",
    "filter_input": {"input_style": "#076678"},
}

SOLARIZED_DARK: ThemeStyles = {
    "body_style": "#93a1a1 on #002b36",
    "selection_style": "bold #002b36 on #b58900",
    "inactive_selection_style": "bold #b58900",
    "header_style": "bold #b58900",
    "footer_style": "#839496",
    "border_style": "#657b83",
    "button_style": "#fdf6e3 on #586e75",
    "focus_bracket_style": "bold #b58900",
    "filter_input": {"input_style": "#2aa198"},
}

SOLARIZED_LIGHT: ThemeStyles = {
    "body_style": "#586e75 on #fdf6e3",
    "selection_style": "bold #fdf6e3 on #073642",
    "inactive_selection_style": "bold #073642",
    "header_style": "bold #073642",
    "footer_style": "#586e75",
    "border_style": "#657b83",
    "button_style": "#fdf6e3 on #586e75",
    "focus_bracket_style": "bold #073642",
    "filter_input": {"input_style": "#073642"},
}

CATPPUCCIN_MOCHA: ThemeStyles = {
    "body_style": "#cdd6f4 on #1e1e2e",
    "selection_style": "bold #1e1e2e on #cba6f7",
    "inactive_selection_style": "bold #cba6f7",
    "header_style": "bold #f5c2e7",
    "footer_style": "#a6adc8",
    "border_style": "#b4befe",
    "button_style": "#cdd6f4 on #45475a",
    "focus_bracket_style": "bold #cba6f7",
    "filter_input": {"input_style": "#cba6f7"},
}

CATPPUCCIN_LATTE: ThemeStyles = {
    "body_style": "#4c4f69 on #eff1f5",
    "selection_style": "bold #ffffff on #7d2fe0",
    "inactive_selection_style": "bold #7d2fe0",
    "header_style": "bold #4c4f69",
    "footer_style": "#5c5f77",
    "border_style": "#7d2fe0",
    "button_style": "#292c3c on #ccd0da",
    "focus_bracket_style": "bold #7d2fe0",
    "filter_input": {"input_style": "#7d2fe0"},
}

TOKYO_NIGHT: ThemeStyles = {
    "body_style": "#c0caf5 on #1a1b26",
    "selection_style": "bold #1a1b26 on #7aa2f7",
    "inactive_selection_style": "bold #7aa2f7",
    "header_style": "bold #bb9af7",
    "footer_style": "#a9b1d6",
    "border_style": "#7aa2f7",
    "button_style": "#c0caf5 on #2f3549",
    "focus_bracket_style": "bold #7aa2f7",
    "filter_input": {"input_style": "#7aa2f7"},
}

MONOKAI: ThemeStyles = {
    "body_style": "#f8f8f2 on #272822",
    "selection_style": "bold #272822 on #a6e22e",
    "inactive_selection_style": "bold #a6e22e",
    "header_style": "bold #fd971f",
    "footer_style": "#e6db74",
    "border_style": "#66d9ef",
    "button_style": "#f8f8f2 on #49483e",
    "focus_bracket_style": "bold #a6e22e",
    "filter_input": {"input_style": "#a6e22e"},
}

ONE_DARK: ThemeStyles = {
    "body_style": "#abb2bf on #282c34",
    "selection_style": "bold #282c34 on #61afef",
    "inactive_selection_style": "bold #61afef",
    "header_style": "bold #c678dd",
    "footer_style": "#98c379",
    "border_style": "#61afef",
    "button_style": "#abb2bf on #3e4451",
    "focus_bracket_style": "bold #61afef",
    "filter_input": {"input_style": "#61afef"},
}

THEMES: dict[str, ThemeStyles] = {
    "OCEAN_BLUE": OCEAN_BLUE,
    "FOREST_GREEN": FOREST_GREEN,
    "SUNSET_ORANGE": SUNSET_ORANGE,
    "PURPLE_HAZE": PURPLE_HAZE,
    "CYBERPUNK": CYBERPUNK,
    "MATRIX": MATRIX,
    "BUBBLEGUM": BUBBLEGUM,
    "TERMINAL_CLASSIC": TERMINAL_CLASSIC,
    "MIDNIGHT_BLUE": MIDNIGHT_BLUE,
    "CREAMSICLE": CREAMSICLE,
    "PAPER": PAPER,
    "DRACULA": DRACULA,
    "NORD": NORD,
    "GRUVBOX_DARK": GRUVBOX_DARK,
    "GRUVBOX_LIGHT": GRUVBOX_LIGHT,
    "SOLARIZED_DARK": SOLARIZED_DARK,
    "SOLARIZED_LIGHT": SOLARIZED_LIGHT,
    "CATPPUCCIN_MOCHA": CATPPUCCIN_MOCHA,
    "CATPPUCCIN_LATTE": CATPPUCCIN_LATTE,
    "TOKYO_NIGHT": TOKYO_NIGHT,
    "MONOKAI": MONOKAI,
    "ONE_DARK": ONE_DARK,
}
