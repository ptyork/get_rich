from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, TypedDict, cast


class BaseMessages(TypedDict, total=False):
    """Common message strings shared across controls."""

    error_title: str
    """Title used for overlay error panels."""

    error_subtitle: str
    """Subtitle used for overlay error panels."""

    cancel_instructions: str
    """Footer hint for Esc, shown only while Esc cancels (see `cancellable`). In a Dialog it takes {button}, the label of the button Esc presses."""


@dataclass
class _BaseMessages:
    error_title: str = "Error"
    error_subtitle: str = "Press Any Key To Continue"
    cancel_instructions: str = "Esc Cancel"


def _merge_base_messages(
    user_messages: BaseMessages | dict[str, Any] | None = None,
) -> _BaseMessages:
    """Merge user message overrides with BaseControl defaults."""
    if user_messages:
        defaults_dict = asdict(_BaseMessages())
        user_dict = cast(dict[str, Any], user_messages)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        return _BaseMessages(**defaults_dict)
    return _BaseMessages()