"""TextArea control demo functions for interactive manual testing."""

from __future__ import annotations

from rich import print

from .. import TextArea


def text_area_default() -> None:
    control = TextArea(
        title_text="TextArea (Default Keys)",
        header_text="Enter confirms. Ctrl+J/Ctrl+Enter for newline.",
        height=9,
        width=60,
    )
    value = control.run()
    if value is not None:
        print("Saved text:")
        print(value)
    else:
        print("Cancelled")


def text_area_enter_newline_demo() -> None:
    value = TextArea(
        title_text="TextArea (Enter Confirms)",
        header_text="Enter for newline. Ctrl+D to confirm.",
        height=9,
        width=60,
        keybindings={
            "newline": ["ENTER"],
            "confirm": ["CTRL_D"],
        },
    ).run()

    if value is not None:
        print("Saved text:")
        print(value)
    else:
        print("Cancelled")


def text_area_with_validation() -> None:
    control = TextArea(
        title_text="TextArea Validation",
        header_text="Write at least 20 characters.",
        height=9,
        width=60,
        validators=[lambda value: "Please enter at least 20 characters" if len(value.strip()) < 20 else None],
    )
    value = control.run()
    if value is not None:
        print("Accepted text:")
        print(value)
    else:
        print("Cancelled")


def text_area_no_wrap_demo() -> None:
    long_line = """
This is a deliberately long line of text that will demonstrate horizontal scrolling."
Each line scrolls independently."
Short lines have no horizontal scroll.
But extra long lines like this one right here will scroll left and right as they exceed the available horizontal space.""".strip()
    value = TextArea(
        title_text="No Wrap Mode",
        header_text="[bold bright_blue]left/right/home/end to navigate[/]",
        height=8,
        width=50,
        wrap=False,
        default_value=long_line,
    ).run()

    if value is not None:
        print(f"Saved ({len(value)} chars)")
    else:
        print("Cancelled")


text_area_demos = {
    "TextArea Demos": [
        text_area_default,
        text_area_enter_newline_demo,
        text_area_with_validation,
        text_area_no_wrap_demo,
    ],
}
