"""TextArea demos: several lines of text in a fixed-size box that scrolls."""

from __future__ import annotations

from rich import print

from .. import OCEAN_BLUE, MinLength, TextArea


def text_area_basic() -> None:
    """Enter accepts; Ctrl+J adds a line. The box scrolls as the text grows."""
    text = TextArea(title_text="Notes", height=8).run()

    if text is None:
        print("Cancelled")
    else:
        print("Saved:")
        print(text)


def text_area_where_enter_adds_lines() -> None:
    """Swap the keys for free-form writing: Enter adds a line, Ctrl+D accepts."""
    text = TextArea(
        title_text="Free-form",
        header_text="Enter adds a line • Ctrl+D accepts",
        height=8,
        keybindings={"newline": ["ENTER"], "confirm": ["CTRL_D"]},
    ).run()

    if text is None:
        print("Cancelled")
    else:
        print("Saved:")
        print(text)


def text_area_scrolls_long_text() -> None:
    """Text longer than the box scrolls, with a scroll bar and Page Up/Down."""
    chapter = "\n".join(
        f"Line {n}: the quick brown fox jumps over the lazy dog." for n in range(1, 41)
    )

    text = TextArea(
        title_text="40 lines in an 8-line box",
        default_value=chapter,
        height=8,
    ).run()

    print("Cancelled" if text is None else f"Saved {len(text.splitlines())} lines")


def text_area_without_word_wrap() -> None:
    """wrap=False: long lines scroll sideways instead of wrapping."""
    text = TextArea(
        title_text="No wrap",
        default_value=(
            "Short lines don't scroll.\n"
            "This line is much longer than the box, so it scrolls left and right as the cursor moves along it.\n"
            "Home and End jump to either end of a line."
        ),
        wrap=False,
        height=6,
        width=50,
    ).run()

    print("Cancelled" if text is None else f"Saved {len(text)} characters")


def text_area_with_limits() -> None:
    """max_lines and max_length (line breaks included) stop the text growing."""
    text = TextArea(
        title_text="Tweet-sized",
        header_text="At most 3 lines and 140 characters",
        max_lines=3,
        max_length=140,
        height=6,  # includes the border and header, leaving 3 lines
    ).run()

    print("Cancelled" if text is None else f"{len(text)}/140 characters")


def text_area_with_validation() -> None:
    """Validators run when you accept; the error shows over the box."""
    text = TextArea(
        title_text="Feedback",
        header_text="Write at least 20 characters",
        validators=MinLength(20, message="Please write at least {length} characters"),
        height=6,
    ).run()

    if text is None:
        print("Cancelled")
    else:
        print("Thanks for the feedback:")
        print(text)


def text_area_with_a_theme() -> None:
    """styles=OCEAN_BLUE: a built-in theme. Themes on the main menu shows them all."""
    text = TextArea(title_text="Ocean blue", height=6, styles=OCEAN_BLUE).run()

    print("Cancelled" if text is None else text)


def text_area_without_a_border() -> None:
    """No border, so the text area sits inline with the rest of the output."""
    print("[bold]Commit message[/] (Enter commits, Ctrl+J adds a line)")
    text = TextArea(height=4, styles={"show_border": False}).run()

    print(
        "Cancelled"
        if text is None
        else f"Committed: {text.splitlines()[0] if text else '(empty)'}"
    )


text_area_demos = {
    "TextArea": [
        text_area_basic,
        text_area_where_enter_adds_lines,
        text_area_scrolls_long_text,
        text_area_without_word_wrap,
        text_area_with_limits,
        text_area_with_validation,
        text_area_without_a_border,
        text_area_with_a_theme,
    ],
}
