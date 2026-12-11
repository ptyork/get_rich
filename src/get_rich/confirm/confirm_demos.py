"""Confirm demos: a question with its answers side by side."""

from __future__ import annotations

from rich import print

from .. import OCEAN_BLUE, Confirm, ConfirmMessages, ConfirmStyles

# ── Basics ───────────────────────────────────────────────────────────────────


def confirm_yes_no() -> None:
    """←→ to choose, Enter to answer. run() returns (answer, index)."""
    answer, index = Confirm(
        prompt="Proceed with deployment?", choices=["Yes", "No"]
    ).run()

    print("Cancelled" if answer is None else f"Answered #{index}: {answer}")


def confirm_defaulting_to_the_safe_answer() -> None:
    """default_index starts on a choice, so Enter alone picks the safe one."""
    answer, _ = Confirm(
        prompt="Overwrite the existing config file?",
        choices=["Overwrite", "Keep"],
        default_index=1,
    ).run()

    print("Cancelled" if answer is None else f"Answer: {answer}")


def confirm_with_three_answers() -> None:
    """Any number of answers fit on the line."""
    answer, _ = Confirm(
        prompt="Save changes before closing?", choices=["Save", "Discard", "Cancel"]
    ).run()

    print("Cancelled" if answer is None else f"Answer: {answer}")


def confirm_with_markup_choices() -> None:
    """Choices can use Rich markup; the answer comes back as plain text."""
    answer, _ = Confirm(
        prompt="Security mode:",
        choices=["[bright_green]Allow[/]", "[yellow]Review[/]", "[bright_red]Block[/]"],
        default_index=1,
    ).run()

    print("Cancelled" if answer is None else f"Mode: {answer}")


def confirm_left_on_screen() -> None:
    """transient=False leaves it on screen, with the answer as ( Yes )."""
    answer, _ = Confirm(
        prompt="Delete generated files?", choices=["Yes", "No"], transient=False
    ).run()

    print("Cancelled" if answer is None else f"Answer: {answer}")


# ── Hooks ────────────────────────────────────────────────────────────────────


def confirm_with_hooks() -> None:
    """before_run, on_change and after_run all receive the control."""
    changes = 0

    def count_change(control: Confirm) -> None:
        nonlocal changes
        changes += 1

    answer, _ = Confirm(
        prompt="Reset all local caches?",
        choices=["No", "Yes"],
        before_run=lambda control: print("[dim]Starting...[/]"),
        on_change=count_change,
        after_run=lambda control: print(f"[dim]Done after {changes} changes[/]"),
    ).run()

    print("Cancelled" if answer is None else f"Answer: {answer}")


def confirm_that_blocks_an_answer() -> None:
    """on_confirm can refuse an answer: return a string to explain why."""
    tests_pass = False

    def allowed(answer: str, index: int) -> bool | str:
        if answer == "Deploy" and not tests_pass:
            return "Tests are failing, so Deploy is blocked"
        return True

    answer, _ = Confirm(
        prompt="Deploy to production?", choices=["Deploy", "Wait"], on_confirm=allowed
    ).run()

    print("Cancelled" if answer is None else f"Answer: {answer}")


# ── Styling ──────────────────────────────────────────────────────────────────


def confirm_with_custom_spacing() -> None:
    """Padding and a separator between the choices, plus custom colors."""
    styles: ConfirmStyles = {
        "selection_style": "bold black on bright_white",
        "choice_style": "bright_white",
        "choice_padding": 2,
        "choice_separator": "|",
    }

    answer, _ = Confirm(
        prompt="Run the database migration now?",
        choices=["Run", "Skip", "Later"],
        styles=styles,
    ).run()

    print("Cancelled" if answer is None else f"Answer: {answer}")


def confirm_with_a_theme() -> None:
    """styles=OCEAN_BLUE: a built-in theme. Themes on the main menu shows them all."""
    answer, _ = Confirm(
        prompt="Continue?", choices=["Yes", "No"], styles=OCEAN_BLUE
    ).run()

    print("Cancelled" if answer is None else f"Answer: {answer}")


def confirm_with_custom_messages() -> None:
    """messages change the footer's wording, and can add hints."""
    messages: ConfirmMessages = {
        "nav_instructions": "←→ or Tab to move",
        "confirm_instructions": "Enter chooses",
        "cancel_instructions": "Esc aborts",
        "footer_separator": "  |  ",
    }

    answer, _ = Confirm(
        prompt="Apply changes to all environments?",
        choices=["Yes", "No"],
        cancellable=True,  # so Esc works, and its hint shows
        messages=messages,
    ).run()

    print("Cancelled" if answer is None else f"Answer: {answer}")


confirm_demos = {
    "Basics": [
        confirm_yes_no,
        confirm_defaulting_to_the_safe_answer,
        confirm_with_three_answers,
        confirm_with_markup_choices,
        confirm_left_on_screen,
    ],
    "Hooks": [
        confirm_with_hooks,
        confirm_that_blocks_an_answer,
    ],
    "Styling": [
        confirm_with_a_theme,
        confirm_with_custom_spacing,
        confirm_with_custom_messages,
    ],
}
