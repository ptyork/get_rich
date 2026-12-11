from __future__ import annotations

import inspect
from collections.abc import Callable, Sequence
from typing import Any

from rich.errors import MarkupError
from rich.text import Text

ValidatorResult = bool | str | None
ValidatorCallback = Callable[..., ValidatorResult]


def safe_from_markup(text: str, *, style: str = "") -> Text:
    """Parse Rich markup, falling back to plain Text if brackets are invalid."""
    try:
        return Text.from_markup(text, style=style)
    except MarkupError:
        return Text(text, style=style)


def normalize_validators(
    validators: ValidatorCallback | Sequence[ValidatorCallback] | None,
) -> list[ValidatorCallback]:
    if validators is None:
        return []
    if callable(validators):
        return [validators]
    return [validator for validator in validators if callable(validator)]


def invoke_with_supported_args(callback: Callable[..., Any], *args: Any) -> Any:
    """Call callback with as many positional args as it accepts."""
    signature = inspect.signature(callback)
    params = [
        param
        for param in signature.parameters.values()
        if param.kind in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )
    ]
    has_varargs = any(
        param.kind == inspect.Parameter.VAR_POSITIONAL
        for param in signature.parameters.values()
    )

    if has_varargs:
        return callback(*args)

    return callback(*args[: len(params)])


def run_validators(
    *,
    validators: Sequence[ValidatorCallback],
    value: str,
    control: Any,
    default_message: str,
) -> str | None:
    for validator in validators:
        try:
            outcome = invoke_with_supported_args(validator, value, control)
        except ValueError as exc:
            return str(exc)

        if isinstance(outcome, str):
            if outcome:
                return outcome
            continue

        if outcome is False:
            return default_message

    return None
