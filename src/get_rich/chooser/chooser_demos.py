"""Chooser demos: pick one item, several items, a file, or an item by its shortcut key."""

from __future__ import annotations

from rich import print

from .. import (
    OCEAN_BLUE,
    Chooser,
    ChooserMessages,
    ChooserStyles,
    FileChooser,
    MultiChooser,
    ShortcutChooser,
)

# ── Chooser ──────────────────────────────────────────────────────────────────


def basic_chooser() -> None:
    """↑↓ to move, Enter to pick, Esc to cancel. run() returns (value, index)."""
    fruits = [
        "apple",
        "banana",
        "cherry",
        "date",
        "elderberry",
        "fig",
        "grape",
        "honeydew",
    ]

    fruit, index = Chooser(choices=fruits, title_text="Pick a fruit").run()

    print("Cancelled" if fruit is None else f"Picked #{index}: {fruit}")


def chooser_starting_on_a_choice() -> None:
    """selected_value (or selected_index) sets where the highlight starts."""
    size, _ = Chooser(
        choices=["Small", "Medium", "Large", "Extra large"],
        selected_value="Medium",
        title_text="T-shirt size",
    ).run()

    print("Cancelled" if size is None else f"Size: {size}")


def chooser_with_a_long_list() -> None:
    """max_height caps the size; the list scrolls, with ▲ ▼ when there's more."""
    countries = [
        "Argentina", "Australia", "Austria", "Belgium", "Brazil", "Canada", "Chile",
        "China", "Denmark", "Egypt", "Finland", "France", "Germany", "Greece", "India",
        "Ireland", "Italy", "Japan", "Kenya", "Mexico", "Netherlands", "Norway",
        "Peru", "Poland", "Portugal", "Spain", "Sweden", "Switzerland", "Turkey",
    ]  # fmt: skip

    country, _ = Chooser(
        choices=countries,
        title_text="Country",
        header_text="Page Up/Down and Home/End work too",
        max_height=12,
    ).run()

    print("Cancelled" if country is None else f"Country: {country}")


def chooser_left_on_screen() -> None:
    """transient=False leaves it on screen with the answer marked. Esc leaves nothing behind."""
    fruit, _ = Chooser(
        choices=["apple", "banana", "cherry", "date"],
        title_text="Pick a fruit",
        transient=False,
    ).run()

    print("Cancelled" if fruit is None else f"Picked {fruit}")


def chooser_with_custom_keys() -> None:
    """keybindings replace the keys for any action: here W/S, Space and Q."""
    move, _ = Chooser(
        choices=["Forward", "Back", "Left", "Right", "Jump"],
        title_text="WASD",
        header_text="W/S move • Space or Enter picks • Q cancels",
        keybindings={
            "up": ["w", "W"],
            "down": ["s", "S"],
            "confirm": ["ENTER", "SPACE"],
            "cancel": ["ESC", "q", "Q"],
        },
    ).run()

    print("Cancelled" if move is None else f"Move: {move}")


def chooser_that_stops_at_the_ends() -> None:
    """wrap_navigation=False: ↑ on the first item doesn't jump to the last."""
    step, _ = Chooser(
        choices=["First", "Second", "Third", "Last"],
        title_text="No wrapping",
        wrap_navigation=False,
    ).run()

    print("Cancelled" if step is None else f"Step: {step}")


def chooser_with_hooks() -> None:
    """before_run, on_change and after_run all receive the control."""
    changes = 0

    def count_change(control: Chooser) -> None:
        nonlocal changes
        changes += 1

    color, _ = Chooser(
        choices=["Red", "Green", "Blue", "Yellow"],
        title_text="Hooks",
        header_text="Move around to trigger on_change",
        before_run=lambda control: print("[dim]Starting...[/]"),
        on_change=count_change,
        after_run=lambda control: print(f"[dim]Done after {changes} moves[/]"),
    ).run()

    print("Cancelled" if color is None else f"Color: {color}")


# ── Filtering ────────────────────────────────────────────────────────────────


def chooser_with_filtering() -> None:
    """enable_filtering=True: typing narrows the list; Backspace widens it."""
    letter, _ = Chooser(
        choices=[
            "alpha",
            "beta",
            "gamma",
            "delta",
            "epsilon",
            "zeta",
            "eta",
            "theta",
            "iota",
            "kappa",
        ],
        title_text="Greek letters",
        enable_filtering=True,
    ).run()

    print("Cancelled" if letter is None else f"Letter: {letter}")


def filtering_a_large_list() -> None:
    """Filtering 100 items, with a count of the matches."""
    items = [
        f"{group}-{n:03d}"
        for group in ["alpha", "beta", "gamma", "delta", "epsilon"]
        for n in range(1, 21)
    ]

    item, _ = Chooser(
        choices=items,
        title_text="100 items",
        header_text="Try typing: gam 1",
        enable_filtering=True,
        max_height=14,
    ).run()

    print("Cancelled" if item is None else f"Item: {item}")


# ── MultiChooser ─────────────────────────────────────────────────────────────


def basic_multi_chooser() -> None:
    """Space toggles an item, Enter accepts. run() returns (values, indices)."""
    fruits = [
        "apple",
        "banana",
        "cherry",
        "date",
        "elderberry",
        "fig",
        "grape",
        "honeydew",
    ]

    picked, indices = MultiChooser(choices=fruits, title_text="Pick some fruit").run()

    print("Cancelled" if picked is None else f"Picked {picked} (indices {indices})")


def multi_chooser_with_items_already_picked() -> None:
    """selected_values (or selected_indices) checks items to start with."""
    toppings, _ = MultiChooser(
        choices=["Cheese", "Tomato", "Basil", "Mushroom", "Olive", "Pepper"],
        selected_values=["Cheese", "Tomato"],
        title_text="Pizza toppings",
    ).run()

    print("Cancelled" if toppings is None else f"Toppings: {', '.join(toppings)}")


def multi_chooser_with_a_count_range() -> None:
    """min_selected and max_selected: Enter is refused outside the range."""
    streams, _ = MultiChooser(
        choices=["api", "cli", "ui", "docs", "tests", "ops"],
        title_text="Pick 2 to 4 workstreams",
        min_selected=2,
        max_selected=4,
    ).run()

    print("Cancelled" if streams is None else f"Workstreams: {', '.join(streams)}")


def multi_chooser_with_custom_markers() -> None:
    """selected_marker and unselected_marker replace the ☒ ☐ checkboxes."""
    styles: ChooserStyles = {
        "selected_marker": "[✓]",
        "unselected_marker": "[ ]",
        "selection_style": "bold bright_white on blue",
    }

    parts, _ = MultiChooser(
        choices=["Frontend", "Backend", "Database", "DevOps", "QA", "Documentation"],
        title_text="Project components",
        styles=styles,
    ).run()

    print("Cancelled" if parts is None else f"Components: {', '.join(parts)}")


# ── ShortcutChooser ──────────────────────────────────────────────────────────


def basic_shortcut_chooser() -> None:
    """Each item gets a number key; press it to jump there, then Enter."""
    action, _ = ShortcutChooser(
        choices=["New file", "Open file", "Save file", "Close file", "Quit"],
        title_text="File",
    ).run()

    print("Cancelled" if action is None else f"Action: {action}")


def shortcut_chooser_that_picks_on_one_key() -> None:
    """Your own shortcut keys, and no_confirm=True picks without Enter."""
    action, _ = ShortcutChooser(
        choices=[
            "[u]C[/u]opy",
            "Paste ([u]V[/u])",
            "Cut ([u]X[/u])",
            "Undo ([u]Z[/u])",
        ],
        shortcut_keys=["c", "v", "x", "z"],
        show_shortcuts=False,  # the underlines show them instead
        no_confirm=True,
        title_text="Edit",
    ).run()

    print("Cancelled" if action is None else f"Action: {action}")


# ── FileChooser ──────────────────────────────────────────────────────────────


def basic_file_chooser() -> None:
    """Browse folders with Enter, pick a file. run() returns a Path."""
    # min_width stops the box shrinking and growing as you change folders.
    path = FileChooser(initial_path=".", title_text="Pick a file", min_width=60).run()

    print("Cancelled" if path is None else f"Picked {path.resolve()}")


def file_chooser_with_glob_patterns() -> None:
    """glob shows only matching files; exclude_hidden hides dot files."""
    path = FileChooser(
        initial_path=".",
        glob=["*.py", "*.md"],
        exclude_hidden=True,
        title_text="Pick a Python or Markdown file",
        min_width=60,
    ).run()

    print("Cancelled" if path is None else f"Picked {path.resolve()}")


def file_chooser_for_folders() -> None:
    """choose_dirs=True picks a folder instead of a file."""
    path = FileChooser(
        initial_path=".",
        choose_dirs=True,
        exclude_hidden=True,
        title_text="Pick a folder",
        min_width=60,
    ).run()

    print("Cancelled" if path is None else f"Picked {path.resolve()}")


# ── Layout ───────────────────────────────────────────────────────────────────


def chooser_header_locations() -> None:
    """header_location puts the header text inside or outside the border, on any side."""
    while True:
        location, _ = Chooser(
            choices=[
                "inside_top",
                "outside_top",
                "inside_left",
                "outside_left",
                "inside_right",
                "outside_right",
            ],
            title_text="Pick a header_location",
            header_text="Esc when you're done",
        ).run()
        if location is None:
            return

        Chooser(
            choices=["Option 1", "Option 2", "Option 3"],
            title_text=f'header_location="{location}"',
            header_text="The header text",
            styles={"header_location": location},
        ).run()


def chooser_that_must_be_answered() -> None:
    """cancellable=False: Esc does nothing, so run() always returns a choice."""
    size, _ = Chooser(
        choices=["Small", "Medium", "Large"],
        title_text="Pick a size",
        cancellable=False,
    ).run()

    print(f"Size: {size}")


def chooser_within_width_limits() -> None:
    """min_width and max_width bound a chooser that is as wide as its content."""
    option, _ = Chooser(
        choices=["Short", "A choice far too long to show in full at this width"],
        title_text="Widths",
        header_text="min_width=40, max_width=50",
        min_width=40,
        max_width=50,
    ).run()

    print("Cancelled" if option is None else f"Option: {option}")


def chooser_that_fills_the_terminal() -> None:
    """height=0 and width=0 fill the terminal. Nothing is ever taller than it."""
    option, _ = Chooser(
        choices=[f"Option {number}" for number in range(1, 200)],
        title_text="Full screen",
        height=0,
        width=0,
    ).run()

    print("Cancelled" if option is None else f"Option: {option}")


def borderless_full_width_chooser() -> None:
    """width=0 fills the terminal; show_border=False drops the frame."""
    option, _ = Chooser(
        choices=["Option A", "Option B", "Option C", "Option D"],
        title_text="Borderless and full width",
        header_text="No border, and as wide as the terminal",
        width=0,
        styles={"show_border": False},
    ).run()

    print("Cancelled" if option is None else f"Option: {option}")


# ── Styling ──────────────────────────────────────────────────────────────────


def chooser_with_custom_styles_and_messages() -> None:
    """Colors, the caret and the footer wording can all be changed."""
    styles: ChooserStyles = {
        "body_style": "white on dark_blue",
        "border_style": "yellow on dark_blue",
        "selection_style": "bold bright_white on blue",
        "selection_caret": "➜",
        "footer_style": "yellow",
    }
    messages: ChooserMessages = {
        "nav_instructions": "↑↓ Move",
        "confirm_instructions": "Enter Pick",
    }

    option, _ = Chooser(
        choices=["Option 1", "Option 2", "Option 3"],
        title_text="Custom styles",
        styles=styles,
        messages=messages,
    ).run()

    print("Cancelled" if option is None else f"Option: {option}")


def chooser_with_a_theme() -> None:
    """styles=OCEAN_BLUE: a built-in theme. Themes on the main menu shows them all."""
    option, _ = Chooser(
        choices=["Shark", "Whale", "Octopus", "Jellyfish"],
        title_text="Ocean blue",
        styles=OCEAN_BLUE,
    ).run()

    print("Cancelled" if option is None else f"Picked: {option}")


chooser_demos = {
    "Chooser": [
        basic_chooser,
        chooser_starting_on_a_choice,
        chooser_with_a_long_list,
        chooser_left_on_screen,
        chooser_with_custom_keys,
        chooser_that_stops_at_the_ends,
        chooser_that_must_be_answered,
        chooser_with_hooks,
        chooser_with_a_theme,
        chooser_with_custom_styles_and_messages,
    ],
    "Filtering": [
        chooser_with_filtering,
        filtering_a_large_list,
    ],
    "MultiChooser": [
        basic_multi_chooser,
        multi_chooser_with_items_already_picked,
        multi_chooser_with_a_count_range,
        multi_chooser_with_custom_markers,
    ],
    "ShortcutChooser": [
        basic_shortcut_chooser,
        shortcut_chooser_that_picks_on_one_key,
    ],
    "FileChooser": [
        basic_file_chooser,
        file_chooser_with_glob_patterns,
        file_chooser_for_folders,
    ],
    "Layout": [
        chooser_header_locations,
        chooser_within_width_limits,
        chooser_that_fills_the_terminal,
        borderless_full_width_chooser,
    ],
}
