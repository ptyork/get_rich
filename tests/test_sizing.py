"""Heights are capped at the terminal; min_width and max_width bound a natural width."""

from io import StringIO

from rich.console import Console
from rich.text import Text

from get_rich import Chooser, Dialog, Input, TextArea


def terminal(height: int = 20, width: int = 80) -> Console:
    return Console(file=StringIO(), width=width, height=height, color_system=None)


def rendered_lines(control) -> list[str]:
    control._prepare()
    console = control.console
    console.print(control._render())
    return console.file.getvalue().splitlines()


def many(count: int) -> list[str]:
    return [f"Choice {number}" for number in range(count)]


def test_a_long_list_is_never_taller_than_the_terminal():
    assert len(rendered_lines(Chooser(choices=many(100), console=terminal(20)))) == 20


def test_a_short_list_is_only_as_tall_as_its_content():
    assert len(rendered_lines(Chooser(choices=many(3), console=terminal(20)))) == 6


def test_height_zero_fills_the_terminal():
    assert len(rendered_lines(Chooser(choices=many(3), height=0, console=terminal(20)))) == 20


def test_height_and_max_height_are_capped_at_the_terminal():
    assert len(rendered_lines(Chooser(choices=many(100), height=50, console=terminal(20)))) == 20
    assert len(rendered_lines(Chooser(choices=many(100), max_height=50, console=terminal(20)))) == 20


def test_every_header_line_counts_against_max_height():
    header = Text("\n".join(f"Header line {number}" for number in range(4)))
    chooser = Chooser(choices=many(100), header_text=header, max_height=15, console=terminal(40))
    assert len(rendered_lines(chooser)) == 15


def test_text_area_without_a_height_grows_with_its_text_up_to_the_terminal():
    assert len(rendered_lines(TextArea(default_value="a\nb", console=terminal(20)))) == 4
    long_text = "\n".join(str(number) for number in range(100))
    assert len(rendered_lines(TextArea(default_value=long_text, console=terminal(20)))) == 20


def test_min_width_widens_a_narrow_control():
    lines = rendered_lines(Input(prompt="Name", min_width=30, console=terminal()))
    assert len(lines[0]) == 30


def test_max_width_narrows_a_wide_control():
    chooser = Chooser(choices=["x" * 60], max_width=30, console=terminal())
    assert {len(line) for line in rendered_lines(chooser)} == {30}


def test_a_natural_width_within_the_limits_is_unchanged():
    plain = rendered_lines(Chooser(choices=["Red", "Green"], console=terminal()))
    limited = rendered_lines(Chooser(choices=["Red", "Green"], min_width=5, max_width=70, console=terminal()))
    assert limited == plain


def test_a_dialog_caps_its_controls_unless_they_set_a_height():
    console = terminal(50)
    capped = Chooser(choices=many(40), console=console)
    own = Chooser(choices=many(40), max_height=12, console=console)
    dialog = Dialog(console=console)
    dialog.add_control("capped", "Capped", capped)
    dialog.add_control("own", "Own", own)
    assert capped.max_height == 8
    assert own.max_height == 12

    unlimited = Chooser(choices=many(40), console=console)
    Dialog(console=console, styles={"control_max_height": None}).add_control("all", "All", unlimited)
    assert unlimited.max_height is None
