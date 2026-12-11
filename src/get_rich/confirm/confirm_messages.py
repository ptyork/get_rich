from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, cast

from ..base_messages import BaseMessages, _BaseMessages


class ConfirmMessages(BaseMessages, total=False):
    """Message strings that users can provide to override defaults."""

    nav_instructions: str
    """Navigation instructions shown in footer."""

    confirm_instructions: str
    """Confirmation instructions shown in footer."""

    choose_instructions: str
    """Hint for moving between the choices, shown in a Dialog's footer."""

    footer_separator: str
    """Separator between footer message parts."""


@dataclass
class _ConfirmMessages(_BaseMessages):
    nav_instructions: str = ""
    confirm_instructions: str = ""
    choose_instructions: str = "←→ Choose"
    footer_separator: str = " • "


def _merge_confirm_messages(
    user_messages: ConfirmMessages | dict[str, Any] | None = None,
) -> _ConfirmMessages:
    """Merge user messages with defaults."""
    if user_messages:
        defaults_dict = asdict(_ConfirmMessages())
        user_dict = cast(dict[str, Any], user_messages)
        for key in defaults_dict:
            if key in user_dict:
                defaults_dict[key] = user_dict[key]
        return _ConfirmMessages(**defaults_dict)
    return _ConfirmMessages()
