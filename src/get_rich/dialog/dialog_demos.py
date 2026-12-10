"""Dialog control demo functions for interactive manual testing."""

from __future__ import annotations

from rich import print

from .. import Chooser, Confirm, Dialog, Input, MinLength, Required, TextArea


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

def dialog_cross_field_check() -> None:
    header = "Passwords must match"

    def passwords_match(values: dict[str, str], dialog: Dialog) -> bool:
        if values["password"] != values["again"]:
            dialog.header_text = "[bold red]Passwords don't match[/]"
            return False
        return True

    dialog = Dialog(
        title_text="Create Account",
        header_text=header,
        on_confirm=passwords_match,
        on_change=lambda d: setattr(d, "header_text", header),
    )
    dialog.add_control("user", Input(prompt="User", validators=Required()))
    dialog.add_control(
        "password",
        Input(prompt="Password", mask_text=True, validators=[Required(), MinLength(8)]),
    )
    dialog.add_control("again", Input(prompt="Again", mask_text=True))

    result = dialog.run()
    print("Cancelled" if result is None else f"Created account for {result['user']}")


dialog_demos = {
    "Dialog Basics": [
        dialog_basic_one_of_each_control,
        dialog_basic_one_of_each_control_with_separator,
    ],
    "Dialog Hooks": [
        dialog_cross_field_check,
    ],
}
