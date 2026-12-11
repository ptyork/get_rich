"""Dialog demos: several controls in one form, with labels, buttons and errors."""

from __future__ import annotations

from typing import Any

from rich import print

from .. import (
    NOTE_DANGER,
    NOTE_INFO,
    OCEAN_BLUE,
    Button,
    Chooser,
    Confirm,
    Dialog,
    Input,
    MinLength,
    MultiChooser,
    Note,
    Required,
    TextArea,
)

# ── Layout ───────────────────────────────────────────────────────────────────


def dialog_with_one_of_each_control() -> None:
    """Tab moves between fields, Enter moves on, Save returns every value by name."""
    dialog = Dialog(title_text="New profile")
    dialog.add_control(
        "name", "Name", Input(default_value="Ada", validators=Required())
    )
    dialog.add_control("bio", "Biography", TextArea(height=3))
    dialog.add_control(
        "role", "Role", Chooser(choices=["Engineer", "Designer", "Product"])
    )
    dialog.add_control(
        "skills", "Skills", MultiChooser(choices=["Python", "Rust", "SQL", "Design"])
    )
    dialog.add_control("notify", "Email updates", Confirm(choices=["Yes", "No"]))
    # A label of None: the control spans the full width with its own header.
    dialog.add_control(
        "notes", None, TextArea(header_text="Notes (no label, full width)", height=3)
    )

    values = dialog.run()

    if values is None:
        print("Cancelled")
    else:
        for name, value in values.items():
            print(f"{name}: {value!r}")


def dialog_with_labels_above() -> None:
    """label_position="above" puts each label on its own line."""
    dialog = Dialog(title_text="Labels above", styles={"label_position": "above"})
    dialog.add_control("name", "Name", Input(default_value="Ada"))
    dialog.add_control("bio", "Biography", TextArea(height=3))
    dialog.add_control(
        "role", "Role", Chooser(choices=["Engineer", "Designer", "Product"])
    )

    values = dialog.run()

    print("Cancelled" if values is None else values)


def dialog_with_separators() -> None:
    """control_separator draws a line of that text between the controls."""
    dialog = Dialog(title_text="Separators", styles={"control_separator": "─"})
    dialog.add_control("name", "Name", Input(default_value="Ada"))
    dialog.add_control(
        "role", "Role", Chooser(choices=["Engineer", "Designer", "Product"])
    )
    dialog.add_control("notify", "Email updates", Confirm(choices=["Yes", "No"]))

    values = dialog.run()

    print("Cancelled" if values is None else values)


# ── Buttons and errors ───────────────────────────────────────────────────────


def dialog_that_checks_fields_against_each_other() -> None:
    """A custom Save: check each field, then compare two of them."""

    def create(dialog: Dialog) -> dict[str, Any] | bool:
        if not dialog.validate():  # every field's validators; shows the errors
            return False
        if dialog.value["password"] != dialog.value["again"]:
            dialog.add_error("Passwords don't match", field="again")
            return False
        return dialog.value  # what run() returns

    dialog = Dialog(
        title_text="Create account",
        header_text="Press Create with the fields empty to see every error",
        buttons=[Button("Create", create), Button("Cancel")],
    )
    dialog.add_control("user", "User", Input(validators=Required()))
    dialog.add_control(
        "password",
        "Password",
        Input(mask_text=True, validators=[Required(), MinLength(8)]),
    )
    dialog.add_control("again", "Again", Input(mask_text=True))

    values = dialog.run()

    print("Cancelled" if values is None else f"Created an account for {values['user']}")


def dialog_with_errors_listed_together() -> None:
    """error_mode="summary" lists every error above the buttons."""

    def create(dialog: Dialog) -> dict[str, Any] | bool:
        if not dialog.validate():
            return False
        if dialog.value["password"] != dialog.value["again"]:
            dialog.add_error("Passwords don't match")  # no field: above the buttons
            return False
        return dialog.value

    dialog = Dialog(
        title_text="Create account",
        header_text="Press Create with the fields empty",
        buttons=[Button("Create", create), Button("Cancel")],
        styles={"error_mode": "summary"},
    )
    dialog.add_control("user", "User", Input(validators=Required()))
    dialog.add_control(
        "password",
        "Password",
        Input(mask_text=True, validators=[Required(), MinLength(8)]),
    )
    dialog.add_control("again", "Again", Input(mask_text=True))

    values = dialog.run()

    print("Cancelled" if values is None else f"Created an account for {values['user']}")


def dialog_with_custom_buttons() -> None:
    """Any buttons you like. run() returns what the pressed button returns."""

    def save_draft(dialog: Dialog) -> dict[str, Any]:
        return {**dialog.value, "draft": True}  # no checks: drafts can be incomplete

    dialog = Dialog(
        title_text="New post",
        buttons=[
            Button("Publish", Dialog.save),  # check every field, return the values
            Button("Save draft", save_draft),
            Button("Discard"),  # no on_press: closes, and run() returns None
        ],
    )
    dialog.add_control("title", "Title", Input(validators=Required()))
    dialog.add_control("body", "Body", TextArea(height=4, validators=MinLength(10)))

    post = dialog.run()

    print(f"{dialog.pressed or 'Esc'}: {post}")


def dialog_with_live_updates() -> None:
    """on_change runs after every edit; here it keeps a count in the header."""

    def show_count(dialog: Dialog) -> None:
        dialog.header_text = f"{len(dialog.value['message'])}/200 characters"

    dialog = Dialog(
        title_text="Message", header_text="0/200 characters", on_change=show_count
    )
    dialog.add_control("to", "To", Input(default_value="team@example.com"))
    dialog.add_control("message", "Message", TextArea(height=5, max_length=200))

    values = dialog.run()

    print("Cancelled" if values is None else f"Sent to {values['to']}")


def dialog_with_notes() -> None:
    """Notes add text Tab skips. Set note.text to change it as the user types."""
    strength = Note("Use at least 12 characters.", styles=NOTE_INFO)

    def rate_password(dialog: Dialog) -> None:
        length = len(dialog.value["password"])
        strength.text = "Strong." if length >= 12 else f"{12 - length} more characters."

    dialog = Dialog(title_text="Delete Project", on_change=rate_password)
    dialog.add_control(
        "warning",
        None,
        Note(
            "This removes every file, issue and setting, for everyone.",
            title_text="Danger",
            styles=NOTE_DANGER,
        ),
    )
    dialog.add_control("project", "Project", Input(default_value="website"))
    dialog.add_control("password", "Password", Input(mask_text=True))
    dialog.add_control("strength", "", strength)  # "" lines it up with the fields

    values = dialog.run()

    print("Cancelled" if values is None else f"Deleting {values['project']}")


# ── Styling ──────────────────────────────────────────────────────────────────


def dialog_with_a_theme() -> None:
    """A built-in theme colors the frame, the buttons and every control inside."""
    dialog = Dialog(title_text="Ocean blue", styles=OCEAN_BLUE)
    dialog.add_control("name", "Name", Input(default_value="Ada"))
    dialog.add_control(
        "role", "Role", Chooser(choices=["Engineer", "Designer", "Product"])
    )
    dialog.add_control("notify", "Email updates", Confirm(choices=["Yes", "No"]))

    values = dialog.run()

    print("Cancelled" if values is None else values)


def dialog_with_custom_colors() -> None:
    """Dialog styles for the frame, labels, focus and highlights."""
    dialog = Dialog(
        title_text="Custom colors",
        styles={
            "body_style": "bright_white on grey11",
            "border_style": "magenta",
            "footer_style": "grey50",
            "label_style": "magenta",
            "active_label_style": "bold bright_magenta",
            "focus_bracket_style": "bold bright_magenta",
            "selection_style": "bold black on magenta",
            "inactive_selection_style": "bold magenta",
            "button_style": "bright_white on grey27",
            "active_control_background": "on grey19",
            "control_separator": "─",
            "control_separator_style": "grey30",
        },
    )
    # A control's own styles still win for the parts they cover.
    dialog.add_control(
        "name",
        "Name",
        Input(default_value="Ada", styles={"input_style": "bold bright_yellow"}),
    )
    dialog.add_control(
        "role", "Role", Chooser(choices=["Engineer", "Designer", "Product"])
    )
    dialog.add_control("notify", "Email updates", Confirm(choices=["Yes", "No"]))

    values = dialog.run()

    print("Cancelled" if values is None else values)


dialog_demos = {
    "Layout": [
        dialog_with_one_of_each_control,
        dialog_with_labels_above,
        dialog_with_separators,
    ],
    "Buttons And Errors": [
        dialog_that_checks_fields_against_each_other,
        dialog_with_errors_listed_together,
        dialog_with_custom_buttons,
        dialog_with_live_updates,
        dialog_with_notes,
    ],
    "Styling": [
        dialog_with_a_theme,
        dialog_with_custom_colors,
    ],
}
