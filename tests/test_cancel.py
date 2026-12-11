"""Esc cancels only cancellable controls; Ctrl+C always interrupts."""

from io import StringIO

import pytest
from rich.console import Console

from get_rich import Chooser, Confirm, Dialog, FileChooser, Input, MultiChooser, ShortcutChooser, TextArea


class FakeReader:
    def __init__(self, keys: list[str]) -> None:
        self._keys = list(keys)

    def __enter__(self) -> "FakeReader":
        return self

    def __exit__(self, *_: object) -> bool:
        return False

    def read_key(self) -> str:
        if not self._keys:
            raise AssertionError("Reader exhausted before the control exited")
        return self._keys.pop(0)


def console() -> Console:
    return Console(file=StringIO(), width=80, height=30, color_system=None)


def footer(control) -> str:
    control._prepare()
    control.console.print(control._render())
    return control.console.file.getvalue()


def test_choosers_can_be_cancelled_and_questions_cant_by_default():
    for cls in (Chooser, MultiChooser, ShortcutChooser):
        assert cls(choices=["A"], console=console()).cancellable, cls.__name__
    assert FileChooser(console=console()).cancellable
    assert not Input(console=console()).cancellable
    assert not TextArea(console=console()).cancellable
    assert not Confirm(choices=["Yes", "No"], console=console()).cancellable


def test_esc_cancels_a_chooser_even_when_it_stays_on_screen():
    out = console()
    chooser = Chooser(choices=["Red", "Green"], transient=False, console=out)

    assert chooser.run(reader=FakeReader(["DOWN_ARROW", "ESC"])) == (None, None)
    assert out.file.getvalue() == ""  # a cancelled control leaves nothing behind


def test_esc_is_ignored_by_a_confirm_so_it_always_answers():
    confirm = Confirm(choices=["Yes", "No"], console=console())
    assert confirm.run(reader=FakeReader(["ESC", "ENTER"])) == ("Yes", 0)


def test_cancellable_overrides_the_default_both_ways():
    assert Input(cancellable=True, console=console()).run(reader=FakeReader(["ESC"])) is None
    chooser = Chooser(choices=["Red"], cancellable=False, console=console())
    assert chooser.run(reader=FakeReader(["ESC", "ENTER"])) == ("Red", 0)


@pytest.mark.parametrize(
    "make",
    [
        lambda: Input(console=console()),
        lambda: Chooser(choices=["A"], console=console()),
        lambda: Confirm(choices=["Yes", "No"], console=console()),
    ],
)
def test_ctrl_c_raises_keyboard_interrupt(make):
    with pytest.raises(KeyboardInterrupt):
        make().run(reader=FakeReader(["CTRL_C"]))


def test_ctrl_c_raises_keyboard_interrupt_in_a_dialog():
    dialog = Dialog(console=console())
    dialog.add_control("name", "Name", Input(console=console()))
    with pytest.raises(KeyboardInterrupt):
        dialog.run(reader=FakeReader(["CTRL_C"]))


def test_the_footer_offers_esc_only_while_it_cancels():
    assert "Esc Cancel" in footer(Chooser(choices=["A"], console=console()))
    assert "Esc Cancel" not in footer(Chooser(choices=["A"], cancellable=False, console=console()))
    assert "Esc Cancel" not in footer(Input(prompt="Name", console=console()))
    assert "Esc Cancel" in footer(Input(prompt="Name", cancellable=True, console=console()))
    assert "Esc Back" in footer(
        Chooser(choices=["A"], messages={"cancel_instructions": "Esc Back"}, console=console())
    )


def test_esc_clears_a_filter_before_it_cancels():
    chooser = Chooser(choices=["Apple", "Banana"], enable_filtering=True, console=console())
    # "b" filters to Banana; Esc only clears the filter (the highlight stays put).
    assert chooser.run(reader=FakeReader(["b", "ESC", "ENTER"])) == ("Banana", 1)
    assert chooser.filter_text == ""

    chooser = Chooser(choices=["Apple", "Banana"], enable_filtering=True, console=console())
    assert chooser.run(reader=FakeReader(["b", "ESC", "ESC"])) == (None, None)
