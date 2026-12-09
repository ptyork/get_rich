"""Message configuration for Dialog controls."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, cast

from ..base_messages import BaseMessages, _BaseMessages


class DialogMessages(BaseMessages, total=False):
    """Message strings that users can provide to override Dialog defaults."""

    nav_instructions: str
    """Navigation instructions for footer."""

    confirm_instructions: str
    """Confirmation instructions for footer."""

    cancel_instructions: str
    """Cancellation instructions for footer."""

    footer_separator: str
    """Separator between footer parts."""


@dataclass
class _DialogMessages(_BaseMessages):
    nav_instructions: str = "Tab/Shift+Tab Navigate"
    confirm_instructions: str = "Enter Confirm"
    cancel_instructions: str = "Esc Cancel"
    footer_separator: str = " • "


def _merge_dialog_messages(
    user_messages: DialogMessages | dict[str, Any] | None = None,
) -> _DialogMessages:
    """Merge user messages with Dialog defaults."""
    if user_messages:
        defaults_dict = asdict(_DialogMessages())
        user_dict = cast(dict[str, Any], user_messages)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        return _DialogMessages(**defaults_dict)
    return _DialogMessages()
