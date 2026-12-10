"""get-rich - Interactive terminal prompts built on Rich."""

from importlib.metadata import PackageNotFoundError, version

from .base_control import BaseControl
from .base_messages import BaseMessages
from .dialog.dialog_control import Dialog
from .dialog.dialog_messages import DialogMessages
from .dialog.dialog_styles import DialogStyles
from .confirm.confirm_control import Confirm
from .confirm.confirm_messages import ConfirmMessages
from .confirm.confirm_styles import ConfirmStyles
from .chooser.chooser_control import Chooser
from .chooser.file_chooser_control import FileChooser
from .input.input_control import Input
from .text_area.text_area_control import TextArea
from .text_area.text_area_styles import TextAreaStyles
from .input.input_messages import InputMessages
from .input.input_styles import InputStyles
from .chooser.multi_chooser_control import MultiChooser
from .chooser.shortcut_chooser_control import ShortcutChooser
from .key_reader import KeyReader, get_key_reader
from .validators import Email, MinLength, Number, Regex, Required
from .chooser.chooser_styles import (
    ChooserStyles,
    OCEAN_BLUE,
    FOREST_GREEN,
    SUNSET_ORANGE,
    PURPLE_HAZE,
    CYBERPUNK,
    MATRIX,
    BUBBLEGUM,
    TERMINAL_CLASSIC,
    MIDNIGHT_BLUE,
    CREAMSICLE,
)
from .chooser.chooser_messages import ChooserMessages

__all__ = [
    "BaseControl",
    "BaseMessages",
    "Dialog",
    "DialogMessages",
    "DialogStyles",
    "Confirm",
    "Chooser",
    "FileChooser",
    "Input",
    "TextArea",
    "MultiChooser",
    "ShortcutChooser",
    "ChooserStyles",
    "ChooserMessages",
    "ConfirmStyles",
    "ConfirmMessages",
    "InputStyles",
    "InputMessages",
    "TextAreaStyles",
    "get_key_reader",
    "KeyReader",
    # Validators
    "Required",
    "MinLength",
    "Regex",
    "Email",
    "Number",
    # Style presets
    "OCEAN_BLUE",
    "FOREST_GREEN",
    "SUNSET_ORANGE",
    "PURPLE_HAZE",
    "CYBERPUNK",
    "MATRIX",
    "BUBBLEGUM",
    "TERMINAL_CLASSIC",
    "MIDNIGHT_BLUE",
    "CREAMSICLE",
]

try:
    __version__ = version("get-rich")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0"
