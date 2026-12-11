"""Every built-in theme must be readable: WCAG AA contrast for its text and borders.

Checked twice: in truecolor, and after Rich's downgrade to 256 colors (what
terminals without truecolor, such as older macOS Terminal, will show).
"""

import pytest
from rich.color import Color, ColorSystem
from rich.style import Style
from rich.terminal_theme import DEFAULT_TERMINAL_THEME

from get_rich import THEMES

TEXT_MINIMUM = 4.5  # WCAG AA for normal text
BORDER_MINIMUM = 3.0  # WCAG AA for non-text interface parts
BUTTON_MINIMUM = 1.3  # enough for a button's block to stand out from the dialog


def contrast(foreground: Color, background: Color, color_system: ColorSystem) -> float:
    def luminance(color: Color) -> float:
        triplet = color.downgrade(color_system).get_truecolor(DEFAULT_TERMINAL_THEME)
        channels = []
        for value in (triplet.red, triplet.green, triplet.blue):
            value /= 255
            channels.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)
        red, green, blue = channels
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


@pytest.mark.parametrize("color_system", [ColorSystem.TRUECOLOR, ColorSystem.EIGHT_BIT])
@pytest.mark.parametrize("name", list(THEMES))
def test_theme_text_and_borders_have_enough_contrast(name: str, color_system: ColorSystem) -> None:
    theme = THEMES[name]
    body = Style.parse(theme["body_style"])
    assert body.color is not None and body.bgcolor is not None, "a theme sets its own colors"
    text, background = body.color, body.bgcolor

    selection = theme["selection_style"]
    if "reverse" in selection:
        selection_pair = (background, text)
    else:
        style = Style.parse(selection)
        selection_pair = (style.color or text, style.bgcolor or background)

    checks = {
        "body text": (text, background, TEXT_MINIMUM),
        "selection": (*selection_pair, TEXT_MINIMUM),
        "border": (Style.parse(theme["border_style"]).color, background, BORDER_MINIMUM),
    }
    for key in ("inactive_selection_style", "header_style", "footer_style"):
        style = Style.parse(theme[key])
        checks[key] = (style.color or text, style.bgcolor or background, TEXT_MINIMUM)
    filter_style = theme.get("filter_input", {}).get("input_style")
    if filter_style:
        style = Style.parse(filter_style)
        checks["filter text"] = (style.color or text, style.bgcolor or background, TEXT_MINIMUM)
    button = Style.parse(theme["button_style"])
    checks["button label"] = (button.color, button.bgcolor, TEXT_MINIMUM)
    checks["button block"] = (button.bgcolor, background, BUTTON_MINIMUM)
    checks["focus brackets"] = (Style.parse(theme["focus_bracket_style"]).color, background, BORDER_MINIMUM)
    caret_style = theme.get("filter_input", {}).get("caret_style")
    if caret_style:  # a block in this color, so it must stand out like a border
        checks["filter caret"] = (Style.parse(caret_style).color, background, BORDER_MINIMUM)

    failures = {
        part: round(ratio, 2)
        for part, (foreground, back, minimum) in checks.items()
        if foreground is not None and (ratio := contrast(foreground, back, color_system)) < minimum
    }
    assert not failures, f"{name}: contrast too low {failures}"


@pytest.mark.parametrize("name", list(THEMES))
def test_theme_uses_fixed_colors_not_the_terminal_palette(name: str) -> None:
    # Palette names like "blue" or "bright_magenta" change with the terminal's
    # color scheme, so their contrast can't be promised.
    theme = THEMES[name]
    styles = [theme[key] for key in theme if key.endswith("_style")]
    styles += [theme.get("filter_input", {}).get(key, "") for key in ("input_style", "caret_style")]
    for style_text in styles:
        style = Style.parse(style_text)
        for color in (style.color, style.bgcolor):
            assert color is None or color.triplet is not None, f"{name}: {style_text!r} uses a palette color"


@pytest.mark.parametrize("color_system", [ColorSystem.TRUECOLOR, ColorSystem.EIGHT_BIT])
@pytest.mark.parametrize("name", list(THEMES))
def test_merged_theme_secondary_accents_have_enough_contrast(
    name: str, color_system: ColorSystem
) -> None:
    from get_rich.chooser.chooser_styles import _merge_styles
    from get_rich.dialog.dialog_styles import _merge_dialog_styles

    theme = THEMES[name]
    body = Style.parse(theme["body_style"])
    assert body.color is not None and body.bgcolor is not None
    text, background = body.color, body.bgcolor

    chooser_styles = _merge_styles(theme)
    for key in ("shortcut_prefix_style", "full_path_style", "scroll_indicator_style"):
        style = Style.parse(getattr(chooser_styles, key))
        fg = style.color or text
        bg = style.bgcolor or background
        assert contrast(fg, bg, color_system) >= TEXT_MINIMUM, f"{name}: {key} contrast too low"

    dialog_styles = _merge_dialog_styles(theme)
    sep_style = Style.parse(dialog_styles.control_separator_style)
    sep_fg = sep_style.color or text
    sep_bg = sep_style.bgcolor or background
    assert contrast(sep_fg, sep_bg, color_system) >= BORDER_MINIMUM, (
        f"{name}: control_separator_style contrast too low"
    )
