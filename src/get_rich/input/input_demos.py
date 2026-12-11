"""Input demos: one line of text, with validation, hooks and styles."""

from __future__ import annotations

from rich import print

from .. import (
    OCEAN_BLUE,
    Chooser,
    Email,
    Input,
    InputMessages,
    InputStyles,
    MinLength,
    Number,
    Required,
)

# ── Basics ───────────────────────────────────────────────────────────────────


def basic_input() -> None:
    """The simplest prompt: type, then Enter to accept or Esc to cancel."""
    name = Input(prompt="Name").run()

    print("Cancelled" if name is None else f"Hello, {name}!")


def input_with_default_value() -> None:
    """Start with text already filled in."""
    slug = Input(prompt="Project slug", default_value="get-rich").run()

    print("Cancelled" if slug is None else f"Slug: {slug}")


def input_with_prompt_char() -> None:
    """Change the text between the prompt and the answer (default: "> ")."""
    query = Input(prompt="Search", styles={"prompt_char": " ❯ "}).run()

    print("Cancelled" if query is None else f"Searching for {query!r}")


def password_input() -> None:
    """Mask the text as it's typed. The real value is still returned."""
    password = Input(prompt="Password", mask_text=True).run()

    print(
        "Cancelled"
        if password is None
        else f"Got a password of {len(password)} characters"
    )


def input_scrolls_text_wider_than_its_width() -> None:
    """A fixed width; longer text scrolls sideways as the cursor moves."""
    path = Input(
        prompt="Path",
        default_value="/very/long/path/to/a/deeply/nested/project/location",
        width=36,
    ).run()

    print("Cancelled" if path is None else f"Path: {path}")


def input_with_max_length() -> None:
    """Stop accepting characters at a limit."""
    code = Input(prompt="Code (max 6)", max_length=6).run()

    print("Cancelled" if code is None else f"Code: {code}")


def input_left_on_screen() -> None:
    """transient=False leaves the answered prompt on screen."""
    host = Input(prompt="Host", default_value="localhost", transient=False).run()

    print("Cancelled" if host is None else f"Connecting to {host}...")


def input_that_can_be_cancelled() -> None:
    """cancellable=True lets Esc cancel, and run() returns None. Without it, Esc does nothing."""
    name = Input(prompt="Name", cancellable=True).run()

    print("Cancelled" if name is None else f"Hello, {name}")


def input_caret_modes() -> None:
    """The caret can be a block, an underline or a double underline."""
    while True:
        mode, _ = Chooser(
            choices=["block", "underline", "double_underline"],
            title_text="Pick a caret_mode",
            header_text="Esc when you're done",
        ).run()
        if mode is None:
            return

        Input(
            prompt="Command",
            default_value="deploy --dry-run",
            title_text=f'caret_mode="{mode}"',
            styles={"caret_mode": mode, "caret_style": "bold bright_yellow"},
        ).run()


# ── Validation ───────────────────────────────────────────────────────────────


def input_with_prebuilt_validators() -> None:
    """Required, Email, MinLength and Number cover the common checks."""
    email = Input(prompt="Email", validators=[Required(), Email()]).run()
    if email is None:
        print("Cancelled")
        return

    password = Input(
        prompt="Password",
        mask_text=True,
        validators=[Required(), MinLength(8)],
    ).run()
    if password is None:
        print("Cancelled")
        return

    # Empty passes every validator except Required, so this one is optional.
    age = Input(
        prompt="Age (optional)",
        validators=Number(minimum=13, maximum=120, integer=True),
    ).run()

    print(
        f"Email: {email}, password: {len(password)} characters, age: {age or 'not given'}"
    )


def input_with_a_validator_function() -> None:
    """A validator returns None if the value is fine, or the error to show."""

    def no_spaces(value: str) -> str | None:
        return "No spaces, please" if " " in value else None

    username = Input(prompt="Username", validators=[Required(), no_spaces]).run()

    print("Cancelled" if username is None else f"Username: {username}")


def input_validator_that_reads_the_control() -> None:
    """A validator can take the control too, to use its prompt or other state."""

    def must_be_uppercase(value: str, control: Input) -> str | None:
        if value != value.upper():
            return f"{control.prompt_text.plain} must be uppercase"
        return None

    code = Input(prompt="Team code", validators=must_be_uppercase).run()

    print("Cancelled" if code is None else f"Team: {code}")


def input_auto_submit_pin() -> None:
    """should_confirm submits by itself: here, on the fourth digit."""

    def digits_only(value: str) -> str | None:
        return None if value.isdigit() else "Digits only"

    pin = Input(
        prompt="PIN",
        header_text="No Enter needed",
        mask_text=True,
        max_length=4,
        validators=digits_only,
        should_confirm=lambda control: len(control.value) == 4,
    ).run()

    print("Cancelled" if pin is None else "PIN accepted")


# ── Hooks ────────────────────────────────────────────────────────────────────


def input_with_hooks() -> None:
    """before_run, on_change and after_run all receive the control."""
    changes = 0

    def count_change(control: Input) -> None:
        nonlocal changes
        changes += 1

    notes = Input(
        prompt="Notes",
        before_run=lambda control: print("[dim]Starting...[/]"),
        on_change=count_change,
        after_run=lambda control: print(f"[dim]Done after {changes} changes[/]"),
    ).run()

    print("Cancelled" if notes is None else f"Notes: {notes}")


def input_on_key_forces_uppercase() -> None:
    """on_key sees every key first and can replace it (or swallow it with None)."""

    def uppercase(key: str, control: Input) -> str | None:
        if key == " ":
            return None  # no spaces in a licence key
        return key.upper() if len(key) == 1 else key

    key = Input(prompt="Licence key", on_key=uppercase).run()

    print("Cancelled" if key is None else f"Licence key: {key}")


def input_on_confirm_rejects_with_a_message() -> None:
    """on_confirm runs after the validators; returning a string rejects with it."""
    taken = {"admin", "root", "paul"}

    def available(value: str) -> bool | str:
        return value not in taken or f"{value!r} is taken"

    username = Input(
        prompt="Username",
        header_text="Try admin, root or paul",
        on_confirm=available,
    ).run()

    print("Cancelled" if username is None else f"Registered {username}")


# ── Multiline ────────────────────────────────────────────────────────────────


def multiline_input_chat_style() -> None:
    """A few lines typed inline, like a chat box: Ctrl+J adds a line, Enter sends.

    For longer text in a fixed-size box, use TextArea instead.
    """
    message = Input(prompt="Message", multiline=True, width=70).run()

    if message is None:
        print("Cancelled")
    else:
        print("Sent:")
        print(message)


# ── Styling ──────────────────────────────────────────────────────────────────


def input_with_custom_styles_and_messages() -> None:
    """Every color and every footer message can be changed."""
    styles: InputStyles = {
        "prompt_style": "bold bright_cyan",
        "prompt_char": " ❯ ",
        "prompt_char_style": "bright_white",
        "input_style": "bright_white",
        "caret_style": "bold bright_white on dark_blue",
        "footer_style": "grey70",
    }
    messages: InputMessages = {
        "nav_instructions": "←→ Move",
        "confirm_instructions": "Enter Accept",
        "cancel_instructions": "Esc Back",
    }

    endpoint = Input(
        prompt="Endpoint",
        default_value="https://api.example.com",
        title_text="Custom Styles",
        cancellable=True,  # so Esc works, and its hint shows
        styles=styles,
        messages=messages,
    ).run()

    print("Cancelled" if endpoint is None else f"Endpoint: {endpoint}")


def input_with_a_theme() -> None:
    """styles=OCEAN_BLUE: a built-in theme. Themes on the main menu shows them all."""
    name = Input(prompt="Name", title_text="Ocean blue", styles=OCEAN_BLUE).run()

    print("Cancelled" if name is None else f"Hello, {name}")


def input_styled_as_a_warning() -> None:
    """A loud, bordered prompt for a dangerous action."""
    styles: InputStyles = {
        "show_border": True,
        "border_style": "bold bright_red",
        "body_style": "bright_white on color(52)",
        "header_style": "bold bright_white",
        "prompt_style": "bold bright_yellow",
        "caret_style": "bright_yellow on red",
        "error_style": "bright_white on dark_red",
        "footer_style": "bright_yellow",
    }

    answer = Input(
        prompt="Database to drop",
        title_text="! Danger !",
        header_text='Type "production" to confirm. This cannot be undone.',
        validators=lambda value: None if value == "production" else "Type production",
        styles=styles,
        width=70,
    ).run()

    print("Cancelled" if answer is None else f"Dropping {answer}... (not really)")


input_demos = {
    "Basics": [
        basic_input,
        input_with_default_value,
        input_with_prompt_char,
        password_input,
        input_scrolls_text_wider_than_its_width,
        input_with_max_length,
        input_left_on_screen,
        input_that_can_be_cancelled,
        input_caret_modes,
    ],
    "Validation": [
        input_with_prebuilt_validators,
        input_with_a_validator_function,
        input_validator_that_reads_the_control,
        input_auto_submit_pin,
    ],
    "Hooks": [
        input_with_hooks,
        input_on_key_forces_uppercase,
        input_on_confirm_rejects_with_a_message,
    ],
    "Multiline": [
        multiline_input_chat_style,
    ],
    "Styling": [
        input_with_a_theme,
        input_with_custom_styles_and_messages,
        input_styled_as_a_warning,
    ],
}
