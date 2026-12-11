"""A control that isn't active (unfocused in a Dialog, or finished) uses its inactive styles."""

from io import StringIO

from rich.console import Console
from rich.style import Style

from get_rich import Chooser, Confirm, Dialog, Input, MultiChooser, ShortcutChooser, TextArea


class FakeReader:
    def __init__(self, keys):
        self.keys = list(keys)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read_key(self):
        return self.keys.pop(0)


def color_console() -> Console:
    return Console(file=StringIO(), force_terminal=True, color_system="truecolor", width=60)


def style_of(control, text: str) -> Style:
    lines = control.console.render_lines(control._render())
    segment = next(seg for line in lines for seg in line if text in seg.text)
    return segment.style or Style()


def test_chooser_highlight_loses_its_background_when_inactive():
    chooser = Chooser(choices=["Red", "Green"], console=color_console())
    chooser._prepare()

    assert style_of(chooser, "Red").bgcolor is not None
    chooser.is_active = False
    inactive = style_of(chooser, "Red")
    assert inactive.bgcolor is None and inactive.bold


def test_multi_and_shortcut_choosers_use_the_inactive_highlight():
    for chooser in (
        MultiChooser(choices=["Red", "Green"], console=color_console()),
        ShortcutChooser(choices=["Red", "Green"], console=color_console()),
    ):
        chooser._prepare()
        chooser.is_active = False
        assert style_of(chooser, "Red").bgcolor is None


def test_confirm_highlight_loses_its_background_when_inactive():
    confirm = Confirm(choices=["Yes", "No"], console=color_console())

    assert style_of(confirm, "Yes").bgcolor is not None
    confirm.is_active = False
    assert style_of(confirm, "Yes").bgcolor is None


def test_custom_inactive_selection_style():
    chooser = Chooser(
        choices=["Red"], styles={"inactive_selection_style": "italic red"}, console=color_console()
    )
    chooser._prepare()
    chooser.is_active = False

    style = style_of(chooser, "Red")
    assert style.italic and style.color is not None and style.color.name == "red"


def test_finished_chooser_prints_with_the_inactive_highlight():
    console = color_console()
    chooser = Chooser(choices=["Red", "Green"], transient=False, console=console)

    assert chooser.run(reader=FakeReader(["DOWN_ARROW", "ENTER"])) == ("Green", 1)
    printed = console.file.getvalue()
    assert "\x1b[1m▶ Green" in printed  # bold, with no background


def test_text_area_drops_its_background_when_inactive():
    area = TextArea(default_value="Hello", console=color_console())

    assert style_of(area, "Hello").bgcolor is not None
    area.is_active = False
    assert style_of(area, "Hello").bgcolor is None


def test_input_keeps_its_style_when_inactive_unless_set():
    plain = Input(default_value="Ada", styles={"input_style": "yellow"}, console=color_console())
    plain.is_active = False
    assert style_of(plain, "Ada").color.name == "yellow"  # None: same as active

    dimmed = Input(
        default_value="Ada",
        styles={"input_style": "yellow", "inactive_input_style": "grey50"},
        console=color_console(),
    )
    assert style_of(dimmed, "Ada").color.name == "yellow"
    dimmed.is_active = False
    assert style_of(dimmed, "Ada").color.name == "grey50"


def test_dialog_passes_its_inactive_highlight_to_controls_that_kept_the_default():
    console = color_console()
    dialog = Dialog(console=console, styles={"inactive_selection_style": "underline"})
    default = Chooser(choices=["A"], console=console)
    own = Chooser(choices=["B"], styles={"inactive_selection_style": "italic"}, console=console)
    dialog.add_control("default", "Default", default)
    dialog.add_control("own", "Own", own)

    assert default.styles.inactive_selection_style == "underline"
    assert own.styles.inactive_selection_style == "italic"


def test_inactive_multi_chooser_shows_no_caret_or_highlight():
    chooser = MultiChooser(choices=["Red", "Green"], selected_indices=[1], console=color_console())
    chooser._prepare()

    def rows() -> list[str]:
        lines = chooser.console.render_lines(chooser._render())
        return ["".join(seg.text for seg in line) for line in lines]

    assert any("▶" in row for row in rows())
    chooser.is_active = False
    assert not any("▶" in row for row in rows())
    assert style_of(chooser, "Red").bold is not True  # the cursor row looks like any other
    assert any(f"{MultiChooser.SELECTED_MARKER} Green" in row for row in rows())


def rendered_rows(control) -> list[str]:
    lines = control.console.render_lines(control._render())
    return ["".join(seg.text for seg in line) for line in lines]


def test_chooser_markers_are_off_by_default_and_radio_buttons_when_on():
    plain = Chooser(choices=["Red", "Green"], console=color_console())
    plain._prepare()
    assert any("▶ Red" in row for row in rendered_rows(plain))

    marked = Chooser(
        choices=["Red", "Green"], styles={"show_selection_markers": True}, console=color_console()
    )
    marked._prepare()
    rows = rendered_rows(marked)
    assert any("▶ ● Red" in row for row in rows)
    assert any("  ○ Green" in row for row in rows)

    marked.is_active = False  # the marker shows the answer, so the caret goes
    rows = rendered_rows(marked)
    assert any("  ● Red" in row for row in rows)
    assert not any("▶" in row for row in rows)


def test_chooser_without_markers_keeps_its_caret_when_inactive():
    chooser = Chooser(choices=["Red", "Green"], console=color_console())
    chooser._prepare()
    chooser.is_active = False

    assert any("▶ Red" in row for row in rendered_rows(chooser))


def test_dialog_turns_markers_on_unless_the_chooser_set_them():
    console = color_console()
    dialog = Dialog(console=console)
    default = Chooser(choices=["A"], console=console)
    off = Chooser(choices=["B"], styles={"show_selection_markers": False}, console=console)
    dialog.add_control("default", "Default", default)
    dialog.add_control("off", "Off", off)

    assert default.styles.show_selection_markers is True
    assert off.styles.show_selection_markers is False


def test_inactive_confirm_shows_its_answer_in_parentheses():
    confirm = Confirm(choices=["Yes", "No"], console=color_console())
    assert any("► Yes ◄" in row for row in rendered_rows(confirm))

    confirm.is_active = False
    rows = rendered_rows(confirm)
    assert any("( Yes )  No" in row for row in rows)
    assert not any("►" in row for row in rows)


def highlight_and_inner_width(chooser) -> tuple[int, int]:
    chooser._prepare()
    lines = chooser.console.render_lines(chooser._render())
    row = next(line for line in lines if any("▶" in seg.text for seg in line))
    highlighted = sum(
        seg.cell_length for seg in row if seg.style is not None and seg.style.bgcolor is not None
    )
    text = "".join(seg.text for seg in row)
    if text.startswith("│"):
        inner = len(text.rstrip()) - 4  # the border and its padding
    else:
        inner = len(text.rstrip("\n"))  # borderless: trailing spaces are highlight
    return highlighted, inner


def test_chooser_highlight_fills_the_control_width():
    for cls in (Chooser, MultiChooser, ShortcutChooser):
        chooser = cls(choices=["Red", "Green"], width=30, console=color_console())
        assert highlight_and_inner_width(chooser) == (26, 26), cls.__name__


def test_chooser_highlight_reaches_a_wider_title_header_or_footer():
    wide = Console(file=StringIO(), force_terminal=True, color_system="truecolor", width=100)
    cases = {
        "footer": Chooser(choices=["A"], console=color_console()),
        "title": Chooser(choices=["A"], title_text="Select a demo category:", console=color_console()),
        "header": Chooser(choices=["A"], header_text="A header wider than the footer line", console=color_console()),
        "multi": MultiChooser(choices=["A"], console=color_console()),
        "full width": Chooser(choices=["A"], width=0, console=wide),
        "borderless": Chooser(
            choices=["A"], width=0, styles={"show_border": False}, header_text="Header", console=wide
        ),
    }
    for name, chooser in cases.items():
        highlighted, inner = highlight_and_inner_width(chooser)
        assert highlighted == inner, name
        assert highlighted > 5, name
