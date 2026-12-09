"""Dialog control demo functions for interactive manual testing."""

from __future__ import annotations

from rich import print

from .. import Chooser, Confirm, Dialog, Input, TextArea


def dialog_basic_one_of_each_control() -> None:
    dialog = Dialog(
        title_text="Basic Dialog",
        header_text="Tab/Shift+Tab navigate fields, then Save or Cancel",
    )

    dialog.add_control(
        "name",
        Input(
            prompt="Name",
            default_value="Ada",
            styles={"prompt_char": ": "},
        ),
    )
    dialog.add_control(
        "bio",
        TextArea(
            header_text="Biography:",
            default_value="Short bio...",
            width=60,
            height=6,
        ),
    )
    dialog.add_control(
        "role",
        Chooser(
            header_text="Role:",
            footer_text="",
            choices=["Engineer", "Designer", "Product"],
            selected_index=0,
        ),
    )
    dialog.add_control(
        "notify",
        Confirm(
            prompt="Email updates?",
            choices=["Yes", "No"],
            default_index=0,
        ),
    )

    result = dialog.run()
    if result is None:
        print("Cancelled")
    else:
        print("Saved values:")
        for key, value in result.items():
            print(f"- {key}: {value}")


def dialog_basic_one_of_each_control_with_separator() -> None:
    dialog = Dialog(
        title_text="Basic Dialog",
        header_text="[center]Tab/Shift+Tab navigate fields, then Save or Cancel[/]",
        styles={
            "show_control_separator": True,
        }
    )

    dialog.add_control(
        "name",
        Input(
            prompt="Name",
            default_value="Ada",
            styles={"prompt_char": ": "},
        ),
    )
    dialog.add_control(
        "bio",
        TextArea(
            header_text="Biography:",
            default_value="Short bio...",
            width=60,
            height=6,
        ),
    )
    dialog.add_control(
        "role",
        Chooser(
            header_text="Role:",
            footer_text="",
            choices=["Engineer", "Designer", "Product"],
            selected_index=0,
        ),
    )
    dialog.add_control(
        "notify",
        Confirm(
            prompt="Email updates?",
            choices=["Yes", "No"],
            default_index=0,
        ),
    )

    result = dialog.run()
    if result is None:
        print("Cancelled")
    else:
        print("Saved values:")
        for key, value in result.items():
            print(f"- {key}: {value}")

dialog_demos = {
    "Dialog Basics": [
        dialog_basic_one_of_each_control,
        dialog_basic_one_of_each_control_with_separator,
    ],
}
