from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, cast

from ..base_messages import BaseMessages, _BaseMessages


class InputMessages(BaseMessages, total=False):
    """Message strings that users can provide to override defaults."""

    edit_instructions: str
    """Editing instructions for footer."""

    nav_instructions: str
    """Cursor movement instructions for footer."""

    confirm_instructions: str
    """Confirmation instructions for footer."""

    newline_instructions: str
    """Hint for adding a line (TextArea, or Input with multiline), shown in a Dialog's footer."""

    footer_separator: str
    """Separator between footer parts."""

    validation_failed: str
    """Default validation failure message for validators that return False."""


@dataclass
class _InputMessages(_BaseMessages):
    edit_instructions: str = ""
    nav_instructions: str = ""
    confirm_instructions: str = ""
    newline_instructions: str = "Ctrl+J New Line"
    footer_separator: str = " • "
    validation_failed: str = "Invalid input"


def _merge_input_messages(
    user_messages: InputMessages | dict[str, Any] | None = None,
) -> _InputMessages:
    """Merge user messages with defaults."""
    if user_messages:
        defaults_dict = asdict(_InputMessages())
        user_dict = cast(dict[str, Any], user_messages)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        return _InputMessages(**defaults_dict)
    return _InputMessages()
