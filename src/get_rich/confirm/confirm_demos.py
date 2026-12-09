"""Confirm control demo functions for interactive manual testing."""

from __future__ import annotations

from rich import print

from .. import Confirm, ConfirmMessages, ConfirmStyles


def confirm_yes_no() -> None:
    control = Confirm(
        prompt="Proceed with deployment?",
        choices=["Yes", "No"],
    )
    value, index = control.run()
    if value is not None:
        print(f"Selected #{index}: {value}")
    else:
        print("Cancelled")


def confirm_ok_cancel() -> None:
    control = Confirm(
        prompt="Overwrite existing config file?",
        choices=["OK", "Cancel"],
        default_index=1,
    )
    value, index = control.run()
    if value is not None:
        print(f"Selected #{index}: {value}")
    else:
        print("Cancelled")


def confirm_yes_no_cancel() -> None:
    control = Confirm(
        prompt="Save changes before closing?",
        choices=["Yes", "No", "Cancel"],
        default_index=0,
    )
    value, index = control.run()
    if value is not None:
        print(f"Selected #{index}: {value}")
    else:
        print("Cancelled")


def confirm_with_markup_choices() -> None:
    control = Confirm(
        prompt="Security mode:",
        choices=[
            "[bright_green]Allow[/]",
            "[yellow]Review[/]",
            "[bright_red]Block[/]",
        ],
        default_index=1,
    )
    value, index = control.run()
    if value is not None:
        print(f"Selected #{index}: {value}")
    else:
        print("Cancelled")


def confirm_with_custom_spacing() -> None:
    custom_styles: ConfirmStyles = {
        "selection_style": "bold black on bright_white",
        "choice_style": "bright_white",
        "choice_padding": 2,
        "choice_separator": "|",
    }
    control = Confirm(
        prompt="Run database migration now?",
        choices=["Run", "Skip", "Later"],
        styles=custom_styles,
    )
    value, index = control.run()
    if value is not None:
        print(f"Selected #{index}: {value}")
    else:
        print("Cancelled")


def confirm_with_custom_messages() -> None:
    custom_messages: ConfirmMessages = {
        "nav_instructions": "←/→ or Tab to move",
        "confirm_instructions": "Enter chooses",
        "cancel_instructions": "Esc aborts",
        "footer_separator": "  |  ",
    }
    control = Confirm(
        prompt="Apply changes to all environments?",
        choices=["Yes", "No"],
        messages=custom_messages,
    )
    value, index = control.run()
    if value is not None:
        print(f"Selected #{index}: {value}")
    else:
        print("Cancelled")


def confirm_with_hooks() -> None:
    events = {"changes": 0}

    def before(control: Confirm) -> None:
        print("[dim]Confirm starting...[/]")

    def on_change(control: Confirm) -> None:
        events["changes"] += 1

    def after(control: Confirm) -> None:
        print(f"[dim]Confirm finished. Changes: {events['changes']}[/]")

    control = Confirm(
        prompt="Reset all local caches?",
        choices=["No", "Yes"],
        before_run=before,
        on_change=on_change,
        after_run=after,
    )
    value, index = control.run()
    if value is not None:
        print(f"Selected #{index}: {value}")
    else:
        print("Cancelled")


def confirm_not_transient() -> None:
    control = Confirm(
        prompt="Delete generated artifacts?",
        choices=["No", "Yes"],
        transient=False,
        styles={"show_border": True, "border_style": "bright_blue"},
    )
    value, index = control.run()
    if value is not None:
        print(f"Selected #{index}: {value}")
    else:
        print("Cancelled")


confirm_demos = {
    "Confirm Basics": [
        confirm_yes_no,
        confirm_ok_cancel,
        confirm_yes_no_cancel,
        confirm_with_markup_choices,
    ],
    "Confirm Styling": [
        confirm_with_custom_spacing,
        confirm_with_custom_messages,
        confirm_not_transient,
    ],
    "Confirm Callbacks": [
        confirm_with_hooks,
    ],
}
