"""Message configuration for Dialog controls."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, cast

from ..base_messages import BaseMessages, _BaseMessages


class DialogMessages(BaseMessages, total=False):
    """Message strings that users can provide to override Dialog defaults."""

    nav_instructions: str
    """Navigation instructions for footer."""

    button_choose_instructions: str
    """Footer hint for moving between the buttons."""

    button_confirm_instructions: str
    """Footer hint for Enter while the buttons have focus."""

    footer_separator: str
    """Separator between footer parts."""

    field_error: str
    """How a control's error is listed in `summary` error mode; takes {name} and {error}."""


@dataclass
class _DialogMessages(_BaseMessages):
    nav_instructions: str = "Tab/Shift+Tab Switch Field"
    button_choose_instructions: str = "←→ Choose"
    button_confirm_instructions: str = "Enter Select"
    cancel_instructions: str = "Esc {button}"
    footer_separator: str = " • "
    field_error: str = "{name}: {error}"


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
