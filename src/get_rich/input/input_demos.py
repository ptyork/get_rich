"""Input control demo functions for interactive manual testing."""

from __future__ import annotations

from rich import print

from .. import Chooser, Email, Input, InputMessages, InputStyles, MinLength, Number, Required


def basic_input() -> None:
    control = Input(prompt="Name")
    value = control.run()
    if value is not None:
        print(f"You entered: {value}")
    else:
        print("Cancelled")


def basic_input_not_transient() -> None:
    control = Input(prompt="Name", transient=False)
    value = control.run()
    if value is not None:
        print(f"You entered: {value}")
    else:
        print("Cancelled")


def input_with_default_value() -> None:
    control = Input(
        prompt="Project slug",
        default_value="get-rich",
    )
    value = control.run()
    if value is not None:
        print(f"Final value: {value}")
    else:
        print("Cancelled")


def input_with_prompt_char() -> None:
    control = Input(
        prompt="Search query",
        styles={"prompt_char": " > "},
    )
    value = control.run()
    if value is not None:
        print(f"Search: {value}")
    else:
        print("Cancelled")


def input_with_block_caret() -> None:
    control = Input(
        prompt="Command",
        default_value="deploy --dry-run",
        styles={
            "caret_mode": "block",
            "caret_style": "bold bright_white on blue",
            "input_style": "bright_white",
        },
    )
    value = control.run()
    if value is not None:
        print(f"Command: {value}")
    else:
        print("Cancelled")


def input_with_underline_caret() -> None:
    control = Input(
        prompt="Command",
        default_value="deploy --dry-run",
        styles={
            "caret_mode": "double_underline",
            "caret_style": "bold bright_yellow",
            "input_style": "bright_white",
        },
    )
    value = control.run()
    if value is not None:
        print(f"Command: {value}")
    else:
        print("Cancelled")


def input_with_constrained_width_scroll() -> None:
    control = Input(
        prompt="Path",
        default_value="/very/long/path/to/a/deeply/nested/project/location",
        width=36,
    )
    value = control.run()
    if value is not None:
        print(f"Path: {value}")
    else:
        print("Cancelled")


def input_with_constrained_width_and_max_length() -> None:
    control = Input(
        prompt="Slug",
        default_value="my-project",
        width=28,
        max_length=20,
    )
    value = control.run()
    if value is not None:
        print(f"Slug ({len(value)} chars): {value}")
    else:
        print("Cancelled")


def input_with_mask_text() -> None:
    control = Input(
        prompt="Password",
        mask_text=True,
        width=36,
    )
    value = control.run()
    if value is not None:
        print(f"Password length: {len(value)}")
    else:
        print("Cancelled")


def input_with_mask_text_and_default_value() -> None:
    control = Input(
        prompt="API Key",
        default_value="sk-demo-1234567890",
        mask_text=True,
        width=42,
    )
    value = control.run()
    if value is not None:
        print(f"API Key length: {len(value)}")
    else:
        print("Cancelled")


def input_multiline_chat_style() -> None:
    control = Input(
        prompt="Message",
        title_text="Multiline Input (Chat Style)",
        header_text="Ctrl+J inserts newline, Enter confirms",
        multiline=True,
        keybindings={
            "newline": ["CTRL_J"],
            "confirm": ["ENTER"],
        },
        width=74,
    )
    value = control.run()
    if value is not None:
        print("Saved message:")
        print(value)
    else:
        print("Cancelled")


def input_multiline_free_form() -> None:
    control = Input(
        prompt="Message",
        title_text="Multiline Input (Free-Form)",
        header_text="Enter inserts newline, Ctrl+D confirms",
        multiline=True,
        keybindings={
            "newline": ["ENTER"],
            "confirm": ["CTRL_D"],
        },
        width=74,
    )
    value = control.run()
    if value is not None:
        print("Saved message:")
        print(value)
    else:
        print("Cancelled")


def input_multiline_toggle_chat_vs_free_form() -> None:
    mode, mode_index = Chooser(
        choices=[
            "Chat style (Ctrl+J newline, Enter confirm)",
            "Free-form (Enter newline, Ctrl+D confirm)",
        ],
        title_text="Multiline Mode Toggle",
        header_text="Pick a keybinding mode for this run",
    ).run()

    if mode is None or mode_index is None:
        print("Cancelled")
        return

    is_free_form = mode_index == 1
    keybindings = {
        "newline": ["ENTER"],
        "confirm": ["CTRL_D"],
    } if is_free_form else {
        "newline": ["CTRL_J"],
        "confirm": ["ENTER"],
    }

    header = (
        "Enter inserts newline, Ctrl+D confirms"
        if is_free_form
        else "Ctrl+J inserts newline, Enter confirms"
    )

    control = Input(
        prompt="Body",
        title_text="Toggle Demo",
        header_text=header,
        multiline=True,
        keybindings=keybindings,
        width=74,
    )
    value = control.run()
    if value is not None:
        print(f"Mode: {mode}")
        print("Saved text:")
        print(value)
    else:
        print("Cancelled")


def input_multiline_bordered_layout() -> None:
    control = Input(
        prompt="Notes",
        title_text="Multiline Footer Layout Check",
        header_text="Bordered multiline input with auto-sized height",
        multiline=True,
        width=74,
        styles={
            "show_border": True,
            "border_style": "bright_cyan",
            "header_style": "bold bright_white",
            "footer_style": "bright_cyan",
        },
    )
    value = control.run()
    if value is not None:
        print("Saved notes:")
        print(value)
    else:
        print("Cancelled")


def input_with_lambda_validator() -> None:
    control = Input(
        prompt="Email",
        title_text="Lambda Validator",
        header_text="Must include @",
        validators=(lambda value: "Email must include @" if "@" not in value else None),
        width=70,
    )
    value = control.run()
    if value is not None:
        print(f"Email: {value}")
    else:
        print("Cancelled")


def input_with_validator_collection() -> None:
    def not_empty(value: str) -> bool:
        return bool(value.strip())

    def min_length(value: str) -> str | None:
        if len(value) < 8:
            return "Must be at least 8 characters"
        return None

    control = Input(
        prompt="Password",
        title_text="Validator Collection",
        header_text="Requires non-empty value and 8+ chars",
        validators=[not_empty, min_length],
        width=70,
    )
    value = control.run()
    if value is not None:
        print(f"Accepted password: {value}")
        print(f"Accepted password length: {len(value)}")
    else:
        print("Cancelled")


def input_with_prebuilt_validators() -> None:
    email = Input(
        prompt="Email",
        title_text="Prebuilt Validators",
        header_text="Required, and must look like an email address",
        validators=[Required(), Email()],
        width=70,
    ).run()
    if email is None:
        print("Cancelled")
        return

    password = Input(
        prompt="Password",
        mask_text=True,
        validators=[Required(), MinLength(8)],
        width=70,
    ).run()
    if password is None:
        print("Cancelled")
        return

    age = Input(
        prompt="Age (optional)",
        validators=Number(minimum=13, maximum=120, integer=True),
        width=70,
    ).run()
    print(f"Email: {email}, password length: {len(password)}, age: {age or 'not given'}")


def input_pin_auto_submit() -> None:
    def digits_only(value: str) -> str | None:
        return None if value.isdigit() else "Digits only"

    def four_digits(control: Input) -> bool:
        return len(control.value) == 4

    pin = Input(
        prompt="PIN",
        title_text="Auto-submit PIN",
        header_text="Submits on the fourth digit; no Enter needed",
        mask_text=True,
        max_length=4,
        validators=digits_only,
        should_confirm=four_digits,
        width=50,
    ).run()
    print("Cancelled" if pin is None else f"PIN accepted ({len(pin)} digits)")


def input_with_control_validator() -> None:
    def must_be_uppercase(value: str, control: Input) -> str | None:
        if value and value != value.upper():
            return f"{control.prompt_text.plain} must be uppercase"
        return None

    control = Input(
        prompt="Team code",
        title_text="Validator With Control Context",
        header_text="Value must be uppercase",
        validators=[must_be_uppercase],
        width=70,
    )
    value = control.run()
    if value is not None:
        print(f"Code: {value}")
    else:
        print("Cancelled")


def input_with_validation_not_transient() -> None:
    def has_dot(value: str) -> str | None:
        if "." not in value:
            return "Value must contain a dot (.)"
        return None

    control = Input(
        prompt="Host",
        default_value="localhost",
        title_text="Validation + Non-Transient",
        header_text="Try Enter first, then add a dot to satisfy validation",
        validators=[has_dot],
        transient=False,
        width=70,
    )
    value = control.run()
    print(f'\nYou entered "{value}"')


def input_with_custom_styles_and_messages() -> None:
    styles: InputStyles = {
        "border_style": "bright_blue",
        "prompt_style": "bold bright_cyan",
        "prompt_char_style": "bright_white",
        "input_style": "bright_white",
        "caret_style": "blink2 bold bright_white on dark_blue",
        "caret_mode": "block",
        "footer_style": "grey70",
        "prompt_char": "> ",
    }
    messages: InputMessages = {
        "edit_instructions": "Type text",
        "nav_instructions": "Left/Right Move Cursor",
        "confirm_instructions": "Enter Accept",
        "cancel_instructions": "Esc Cancel",
    }
    control = Input(
        prompt="Endpoint",
        default_value="https://api.example.com",
        title_text="Custom Input Style",
        styles=styles,
        messages=messages,
        width=80,
    )
    value = control.run()
    if value is not None:
        print(f"Endpoint: {value}")
    else:
        print("Cancelled")


def input_with_bordered_ocean_style() -> None:
    styles: InputStyles = {
        "show_border": True,
        "border_style": "bright_cyan",
        "body_style": "cyan",
        "header_style": "bold bright_white",
        "prompt_style": "bold bright_cyan",
        "prompt_char_style": "bright_white",
        "input_style": "bright_white",
        "caret_style": "blink bright_white on blue",
        "caret_mode": "block",
        "footer_style": "bright_cyan",
    }
    messages: InputMessages = {
        "edit_instructions": "Type",
        "nav_instructions": "Left/Right",
        "confirm_instructions": "Enter Accept",
    }
    control = Input(
        prompt="Service URL",
        default_value="https://api.example.com/v1",
        title_text="Ocean Border",
        header_text="Bordered input with cool cyan styling",
        styles=styles,
        messages=messages,
        width=72,
    )
    value = control.run()
    if value is not None:
        print(f"Service URL: {value}")
    else:
        print("Cancelled")


def input_with_bordered_warning_style() -> None:
    styles: InputStyles = {
        "show_border": True,
        "border_style": "bold bright_red",
        "body_style": "bright_white on color(52)",
        "header_style": "bold bright_white",
        "prompt_style": "bold bright_yellow",
        "prompt_char_style": "bright_white",
        "input_style": "bright_white",
        "caret_style": "blink bright_yellow on red",
        "caret_mode": "block",
        "error_style": "bright_white on dark_red",
        "footer_style": "bright_yellow",
    }
    messages: InputMessages = {
        "edit_instructions": "Type carefully",
        "confirm_instructions": "Enter Confirm",
        "cancel_instructions": "Esc Abort",
    }
    control = Input(
        prompt="DROP database?",
        default_value="no",
        title_text="Warning Prompt",
        header_text="Demonstrates high-contrast bordered danger style",
        styles=styles,
        messages=messages,
        width=72,
    )
    value = control.run()
    if value is not None:
        print(f"Answer: {value}")
    else:
        print("Cancelled")


def input_with_bordered_retro_terminal_style() -> None:
    styles: InputStyles = {
        "show_border": True,
        "border_style": "bright_green",
        "body_style": "green on black",
        "header_style": "bold bright_green",
        "prompt_style": "bright_green",
        "prompt_char_style": "bright_green",
        "prompt_char": " $ ",
        "input_style": "bright_green",
        "caret_style": "blink bright_black on bright_green",
        "caret_mode": "block",
        "footer_style": "green",
    }
    control = Input(
        prompt="command",
        default_value="tail -f /var/log/system.log",
        title_text="Retro Terminal",
        header_text="Bordered green-on-black shell look",
        styles=styles,
        width=76,
    )
    value = control.run()
    if value is not None:
        print(f"Command: {value}")
    else:
        print("Cancelled")


def input_with_hooks() -> None:
    events = {"changes": 0}

    def before(control: Input) -> None:
        print("[dim]Input starting...[/]")

    def on_change(control: Input) -> None:
        events["changes"] += 1

    def after(control: Input) -> None:
        print(f"[dim]Input finished. Changes: {events['changes']}[/]")

    control = Input(
        prompt="Notes",
        title_text="Input Hooks",
        before_run=before,
        on_change=on_change,
        after_run=after,
        width=70,
    )
    value = control.run()
    if value is not None:
        print(f"Notes: {value}")
    else:
        print("Cancelled")


def input_with_transient_false() -> None:
    control = Input(
        prompt="Final command",
        title_text="Persistent Render",
        header_text="Transient is disabled, control remains visible",
        transient=False,
        width=70,
    )
    value = control.run()
    if value is not None:
        print(f"Command: {value}")
    else:
        print("Cancelled")


input_demos = {
    "Input Basics": [
        basic_input,
        basic_input_not_transient,
        input_with_default_value,
        input_with_prompt_char,
        input_with_constrained_width_scroll,
        input_with_constrained_width_and_max_length,
        input_with_mask_text,
        input_with_mask_text_and_default_value,
        input_with_block_caret,
        input_with_underline_caret,
    ],
    "Input Multiline": [
        input_multiline_chat_style,
        input_multiline_free_form,
        input_multiline_toggle_chat_vs_free_form,
        input_multiline_bordered_layout,
    ],
    "Input Validation": [
        input_with_lambda_validator,
        input_with_validator_collection,
        input_with_prebuilt_validators,
        input_pin_auto_submit,
        input_with_control_validator,
        input_with_validation_not_transient,
    ],
    "Input Styling": [
        input_with_custom_styles_and_messages,
        input_with_bordered_ocean_style,
        input_with_bordered_warning_style,
        input_with_bordered_retro_terminal_style,
    ],
    "Input Callbacks": [
        input_with_hooks,
        input_with_transient_false,
    ],
}
