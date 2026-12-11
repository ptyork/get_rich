import re
from io import StringIO

import pytest
from rich.console import Console

from get_rich import Input, TextArea
from get_rich.validators import Email, MinLength, Number, Regex, Required


class FakeReader:
    def __init__(self, keys):
        self._keys = list(keys)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read_key(self):
        if not self._keys:
            raise AssertionError("Reader exhausted before control exited")
        return self._keys.pop(0)


def fake_console() -> Console:
    return Console(file=StringIO(), force_terminal=True, color_system=None, width=80)


@pytest.mark.parametrize("value", ["", "   ", "\n\t"])
def test_required_rejects_blank(value):
    assert Required()(value) == "Required"
    assert Required("Name needed")(value) == "Name needed"


def test_required_accepts_text():
    assert Required()(" a ") is None


def test_min_length():
    check = MinLength(3)
    assert check("abc") is None
    assert check("ab") == "Enter at least 3 characters"
    assert check("") is None  # optional unless Required
    assert MinLength(8, message="{length}+ chars")("x") == "8+ chars"


def test_regex_must_match_whole_value():
    check = Regex(r"[A-Z]{3}", message="Three capitals")
    assert check("ABC") is None
    assert check("ABCD") == "Three capitals"
    assert check("xABC") == "Three capitals"
    assert check("") is None
    assert Regex(re.compile(r"\d+"))("12") is None


@pytest.mark.parametrize("value", ["ada@example.com", "a.b+c@mail.example.org"])
def test_email_accepts_addresses(value):
    assert Email()(value) is None


@pytest.mark.parametrize("value", ["ada", "ada@example", "a da@example.com", "@example.com"])
def test_email_rejects_non_addresses(value):
    assert Email()(value) == "Enter a valid email address"


def test_email_is_keyword_only():
    assert Email(message="Bad")("nope") == "Bad"
    with pytest.raises(TypeError):
        Email("Bad")  # would otherwise silently replace the pattern
    assert Email()("") is None


def test_number_parses():
    check = Number()
    assert check("3.5") is None
    assert check("-2") is None
    assert check("1e3") is None
    assert check("abc") == "Enter a number"
    assert check("nan") == "Enter a number"
    assert check("inf") == "Enter a number"
    assert check("") is None


def test_number_integer():
    check = Number(integer=True)
    assert check("42") is None
    assert check("42.0") == "Enter a whole number"
    assert Number(integer=True, message="Whole numbers only")("x") == "Whole numbers only"


def test_number_range_messages_name_the_limits_that_are_set():
    assert Number(minimum=0)("-1") == "Enter a number of at least 0"
    assert Number(maximum=10)("11") == "Enter a number of at most 10"
    assert Number(minimum=1, maximum=5)("9") == "Enter a number from 1 to 5"
    assert Number(minimum=1, maximum=5)("1") is None
    assert Number(minimum=1, maximum=5)("5") is None
    assert Number(minimum=1, range_message="Too small: min {minimum}")("0") == "Too small: min 1"


def test_validators_have_readable_repr():
    assert repr(MinLength(8)) == "MinLength(length=8, message='Enter at least {length} characters')"


def test_input_shows_first_failing_validator_then_accepts():
    console = fake_console()
    control = Input(
        prompt="Age",
        validators=[Required(), Number(minimum=18, integer=True)],
        console=console,
    )

    # Empty -> Required; "12" -> range; then "18" is accepted. The key after an
    # error both clears the message and edits as usual.
    keys = ["ENTER", "1", "2", "ENTER", "BACKSPACE", "BACKSPACE", "1", "8", "ENTER"]
    assert control.run(reader=FakeReader(keys)) == "18"

    output = console.file.getvalue()
    assert "Required" in output
    assert "Enter a number of at least 18" in output


def test_text_area_required_rejects_whitespace_lines():
    control = TextArea(validators=Required(), console=fake_console())

    # The first key after the error only dismisses its overlay.
    keys = [" ", "CTRL_J", "ENTER", "x", "BACKSPACE", "BACKSPACE", "h", "i", "ENTER"]
    assert control.run(reader=FakeReader(keys)) == "hi"
