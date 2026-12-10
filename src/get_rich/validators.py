"""Ready-made validators for `Input` and `TextArea`.

Each validator is called with the control's value and returns `None` when the
value is acceptable, or a message to show when it isn't. Pass one or a list:

    Input(prompt="Age", validators=[Required(), Number(minimum=0, integer=True)])

Every validator except `Required` accepts an empty value, so a field can be
optional. Put `Required()` first to insist on a value.

Each takes a `message` to show instead of the default. `MinLength` and
`Number` messages can include their settings: `MinLength(8, message="{length}+
chars")` shows "8+ chars".
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass


@dataclass
class Required:
    """Reject a value that is empty or only whitespace.

    Attributes:
        message: Shown when the value is empty.
    """

    message: str = "Required"

    def __call__(self, value: str) -> str | None:
        return None if value.strip() else self.message


@dataclass
class MinLength:
    """Reject a non-empty value shorter than `length` characters.

    Attributes:
        length: The fewest characters allowed.
        message: Shown when the value is too short. `{length}` is replaced.
    """

    length: int
    message: str = "Enter at least {length} characters"

    def __call__(self, value: str) -> str | None:
        if not value or len(value) >= self.length:
            return None
        return self.message.format(length=self.length)


@dataclass
class Regex:
    """Reject a non-empty value that doesn't match `pattern` in full.

    Attributes:
        pattern: A regular expression, as a string or compiled. The whole
            value must match, as with `re.fullmatch`.
        message: Shown when the value doesn't match.
    """

    pattern: str | re.Pattern[str]
    message: str = "Invalid format"

    def __call__(self, value: str) -> str | None:
        if not value or re.fullmatch(self.pattern, value):
            return None
        return self.message


@dataclass(kw_only=True)
class Email(Regex):
    """Reject a non-empty value that doesn't look like an email address.

    The check is deliberately loose (something@something.something), since
    only sending a message proves an address works.

    Attributes:
        message: Shown when the value isn't an email address.
    """

    pattern: str | re.Pattern[str] = r"[^@\s]+@[^@\s]+\.[^@\s]+"
    message: str = "Enter a valid email address"


@dataclass
class Number:
    """Reject a non-empty value that isn't a number in the allowed range.

    Attributes:
        minimum: The smallest value allowed, if any.
        maximum: The largest value allowed, if any.
        integer: Only allow whole numbers, such as `42` (not `42.0`).
        message: Shown when the value isn't a number. Defaults to "Enter a
            number", or "Enter a whole number" when `integer` is set.
        range_message: Shown when the number is out of range. `{minimum}` and
            `{maximum}` are replaced. Defaults to a message naming whichever
            limits are set.
    """

    minimum: float | None = None
    maximum: float | None = None
    integer: bool = False
    message: str | None = None
    range_message: str | None = None

    def __call__(self, value: str) -> str | None:
        if not value:
            return None
        default = "Enter a whole number" if self.integer else "Enter a number"
        try:
            number = int(value) if self.integer else float(value)
        except ValueError:
            return self.message or default
        if not math.isfinite(number):
            return self.message or default
        too_low = self.minimum is not None and number < self.minimum
        too_high = self.maximum is not None and number > self.maximum
        if not (too_low or too_high):
            return None
        if self.range_message:
            failure = self.range_message
        elif self.maximum is None:
            failure = "Enter a number of at least {minimum}"
        elif self.minimum is None:
            failure = "Enter a number of at most {maximum}"
        else:
            failure = "Enter a number from {minimum} to {maximum}"
        return failure.format(minimum=self.minimum, maximum=self.maximum)
