from __future__ import annotations

from dataclasses import dataclass
from os import sep, stat
from pathlib import Path
import sys
from typing import Any, Callable, Iterable, Mapping, Sequence

from rich.console import Console
from rich.text import Text

from .chooser_control import Chooser
from .chooser_messages import ChooserMessages
from .chooser_styles import ChooserStyles

IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"

if IS_WINDOWS:
    import ctypes


@dataclass(frozen=True)
class _FileEntry:
    """Structured metadata for one displayed FileChooser row."""

    label: Text
    path: Path
    is_directory: bool
    is_select_current: bool = False


def _is_hidden(p: Path) -> bool:
    """Check if a file or directory is hidden."""
    if p.name.startswith("."):
        return True
    # Windows-specific hidden attribute check
    if IS_WINDOWS:
        try:
            attrs = stat(p).st_file_attributes  # type: ignore[attr-defined]
            FILE_ATTRIBUTE_HIDDEN = 0x2
            if attrs & FILE_ATTRIBUTE_HIDDEN:
                return True
        except (OSError, AttributeError):
            pass
    # macOS-specific BSD UF_HIDDEN flag check (e.g. ~/Library, chflags hidden)
    elif IS_MACOS:
        try:
            flags = int(getattr(stat(p), "st_flags", 0))
            UF_HIDDEN = 0x8000
            if flags & UF_HIDDEN:
                return True
        except OSError:
            pass
    return False


def _get_volumes_win32() -> dict[str, str] | None:
    if IS_WINDOWS:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        kernel32.GetLogicalDrives.argtypes = []
        kernel32.GetLogicalDrives.restype = ctypes.c_uint32
        kernel32.SetErrorMode.argtypes = [ctypes.c_uint]
        kernel32.SetErrorMode.restype = ctypes.c_uint
        kernel32.GetVolumeInformationW.argtypes = [
            ctypes.c_wchar_p,
            ctypes.c_wchar_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_wchar_p,
            ctypes.c_uint32,
        ]
        kernel32.GetVolumeInformationW.restype = ctypes.c_int

        SEM_FAILCRITICALERRORS = 0x0001
        prev_mode = kernel32.SetErrorMode(SEM_FAILCRITICALERRORS)
        try:
            drive_mask = kernel32.GetLogicalDrives()
            volumes: dict[str, str] = {}
            for i in range(26):
                if not drive_mask & (1 << i):
                    continue
                drive = f"{chr(ord('A') + i)}:\\"
                label = ctypes.create_unicode_buffer(261)
                if kernel32.GetVolumeInformationW(
                    drive, label, len(label), None, None, None, None, 0
                ):
                    volumes[drive] = label.value or "Local Disk"
                else:
                    volumes[drive] = "Local Disk"
            return volumes
        finally:
            kernel32.SetErrorMode(prev_mode)
    return None


def _safe_is_dir(p: Path) -> bool:
    try:
        return p.is_dir()
    except OSError:
        return False


def _safe_is_file(p: Path) -> bool:
    try:
        return p.is_file()
    except OSError:
        return False


class FileChooser(Chooser[Path | None]):
    """A file, or with `choose_dirs=True` a folder, picked by browsing.

    Enter opens a folder and `../` goes up. `glob` limits the files shown.
    When a folder has more entries than fit, typing filters them. `run()`
    returns a `Path`, or None if cancelled with Esc.

    Example:
        >>> report = FileChooser(initial_path="reports", glob=["*.pdf", "*.xlsx"]).run()
    """

    ################################################################@##########
    # INIT: __init__
    ################################################################@##########
    def __init__(
        self,
        *,
        initial_path: Path | str = ".",
        choose_dirs: bool = False,
        files_at_top: bool = True,
        exclude_hidden: bool = False,
        exclude_dunder: bool = False,
        glob: str | Iterable[str] = "*",
        auto_filter: bool = True,
        # choices is managed internally by FileChooser
        # enable_filtering is managed internally by FileChooser
        selected_index: int | None = None,
        selected_value: str | None = None,
        wrap_navigation: bool = True,
        messages: ChooserMessages | dict[str, Any] | None = None,
        console: Console | None = None,
        title_text: str | Text | None = None,
        header_text: str | Text | None = None,
        footer_text: str | Text | None = None,
        height: int | None = None,
        max_height: int | None = None,
        width: int | None = None,
        min_width: int | None = None,
        max_width: int | None = None,
        transient: bool = True,
        cancellable: bool | None = None,
        keybindings: Mapping[str, Sequence[str]] | None = None,
        styles: ChooserStyles | dict[str, Any] | None = None,
        before_run: Callable[["FileChooser"], None] | None = None,
        after_run: Callable[["FileChooser"], None] | None = None,
        on_change: Callable[["FileChooser"], None] | None = None,
        on_key: Callable[[str, "FileChooser"], str | None] | None = None,
        on_confirm: Callable[..., bool | str] | None = None,
        should_confirm: Callable[["FileChooser"], bool] | None = None,
    ) -> None:
        """
        Initialize a FileChooser.

        Args:
            initial_path (Path | str ):
                The initial directory path to display (default: current dir).
            choose_dirs (bool):
                If True, allows selection of directories instead of files
                (default: False).
            files_at_top (bool):
                If True, lists files grouped together before directories.
                Otherwise all files and directories are sorted together
                alphabetically. The special `.` and `..` dirs will always
                appear at the top regardless of this setting (default: True).
            exclude_hidden (bool):
                If True, excludes hidden files and directories (default: False).
            exclude_dunder (bool):
                If True, excludes dunder files and directories (default: False).
            glob (str | Iterable[str]):
                A glob pattern or list of patterns to filter files. Does not
                apply to directories. (default: "*").
            auto_filter (bool):
                If True, typing filters the list only when the folder has
                more entries than fit; otherwise filtering is always on
                (default: True).
        """
        self.current_path: Path = Path(initial_path)
        self.choose_dirs: bool = choose_dirs
        self.files_at_top: bool = files_at_top
        self.exclude_hidden: bool = exclude_hidden
        self.exclude_dunder: bool = exclude_dunder
        self.glob: tuple[str, ...] = (glob,) if isinstance(glob, str) else tuple(glob)
        self.auto_filter: bool = auto_filter
        self._choice_entries: list[_FileEntry] = []
        self._initial_selected_index: int | None = selected_index
        self._initial_selected_value: str | None = selected_value

        super().__init__(
            choices=[],
            title_text=title_text,
            header_text=header_text,
            footer_text=footer_text,
            height=height,
            max_height=max_height,
            width=width,
            min_width=min_width,
            max_width=max_width,
            selected_index=None,
            selected_value=None,
            keybindings=keybindings,
            wrap_navigation=wrap_navigation,
            styles=styles,
            messages=messages,
            enable_filtering=True,
            console=console,
            transient=transient,
            cancellable=cancellable,
            before_run=before_run,
            after_run=after_run,
            on_change=on_change,
            on_key=on_key,
            on_confirm=on_confirm,
            should_confirm=should_confirm,
        )
        self.result = None

    ################################################################@##########
    # INTERNAL: _highlighted_entry
    ################################################################@##########
    def _highlighted_entry(self) -> _FileEntry | None:
        choice = self.highlighted_choice
        if choice is None or not (0 <= choice.index < len(self._choice_entries)):
            return None
        return self._choice_entries[choice.index]

    ################################################################@##########
    # PROPERTY: value
    ################################################################@##########
    @property
    def value(self) -> Path | None:
        """Return the currently highlighted file/directory Path, or None."""
        entry = self._highlighted_entry()
        if entry is None:
            return None
        if not self.choose_dirs and entry.is_directory:
            return None
        try:
            return entry.path.resolve()
        except OSError:
            return entry.path

    ################################################################@##########
    # OVERRIDE: _prepare_choices
    ################################################################@##########
    def _prepare_choices(self) -> None:
        """Build the file/directory list and prepare for display."""
        # Determine current directory and selected file
        highlighted_file = ""
        try:
            path = self.current_path.resolve()
        except OSError:
            path = Path(".").resolve()
        if not path.exists():
            path = Path(".").resolve()
        elif _safe_is_file(path):
            highlighted_file = path.name
            path = path.parent.resolve()
        self.current_path = path

        dir_entries: list[_FileEntry] = []
        try:
            for dir_ in path.iterdir():
                if not _safe_is_dir(dir_):
                    continue
                if self.exclude_hidden and _is_hidden(dir_):
                    continue
                if self.exclude_dunder and dir_.name.startswith("__"):
                    continue
                dir_entries.append(
                    _FileEntry(
                        label=Text(f"{dir_.name}{sep}"),
                        path=dir_,
                        is_directory=True,
                    )
                )
        except OSError as exc:
            self._error_message = f"Cannot read directory: {exc.strerror or exc}"

        file_map: dict[str, Path] = {}
        if not self.choose_dirs:
            for pattern in self.glob:
                try:
                    for file in path.glob(pattern):
                        if not _safe_is_file(file):
                            continue
                        if self.exclude_hidden and _is_hidden(file):
                            continue
                        if self.exclude_dunder and file.name.startswith("__"):
                            continue
                        file_map[file.name] = file
                except OSError:
                    continue

        dir_entries.sort(key=lambda e: e.label.plain.casefold())
        file_entries = [
            _FileEntry(label=Text(name), path=file_map[name], is_directory=False)
            for name in sorted(file_map, key=str.casefold)
        ]

        entries: list[_FileEntry] = []
        if self.choose_dirs:
            path_str = str(path)
            display_dir = path_str if path_str.endswith(sep) else f"{path_str}{sep}"
            entries.append(
                _FileEntry(
                    label=Text(f"SELECT {display_dir}"),
                    path=path,
                    is_directory=True,
                    is_select_current=True,
                )
            )
        else:
            entries.append(
                _FileEntry(
                    label=Text.assemble(
                        f".{sep}    ",
                        (f"({path})", self.styles.full_path_style),
                    ),
                    path=path,
                    is_directory=True,
                )
            )

        if path.parent and path.parent != path:
            entries.append(
                _FileEntry(
                    label=Text.assemble(
                        f"..{sep}   ",
                        (f"({path.parent})", self.styles.full_path_style),
                    ),
                    path=path.parent,
                    is_directory=True,
                )
            )
        elif IS_WINDOWS and path == Path(path.anchor):
            # On Windows, at root of drive, show other drives
            volumes = _get_volumes_win32()
            if volumes:
                for drive, vol in volumes.items():
                    drive_path = Path(drive)
                    if drive_path != path:
                        entries.append(
                            _FileEntry(
                                label=Text.assemble(
                                    f"{drive}   ",
                                    (f"({vol})", self.styles.full_path_style),
                                ),
                                path=drive_path,
                                is_directory=True,
                            )
                        )

        special_count = len(entries)
        if self.choose_dirs:
            content_entries = dir_entries
            selected_index = 0  # SELECT row
        else:
            content_entries = file_entries + dir_entries
            if not self.files_at_top:
                content_entries.sort(key=lambda e: e.label.plain.casefold())
            selected_index = 0
            if content_entries:
                selected_index = special_count  # first non-special entry
                if highlighted_file:
                    for offset, item in enumerate(content_entries):
                        if not item.is_directory and item.path.name == highlighted_file:
                            selected_index = special_count + offset
                            break

        entries.extend(content_entries)
        self._choice_entries = entries
        self.all_choices = [
            Chooser.Choice(i, entry.label) for i, entry in enumerate(entries)
        ]

        # Apply any caller-requested initial selection once.
        if self._initial_selected_index is not None:
            if 0 <= self._initial_selected_index < len(self.all_choices):
                selected_index = self._initial_selected_index
            self._initial_selected_index = None
            self._initial_selected_value = None
        elif self._initial_selected_value:
            target = self._initial_selected_value.lower()
            for i, choice in enumerate(self.all_choices):
                if choice.value.plain.lower() == target:
                    selected_index = i
                    break
            self._initial_selected_value = None

        if selected_index < len(self.all_choices):
            self.highlighted_choice = self.all_choices[selected_index]

        # Dynamically enable/disable filtering based on list size
        if self.auto_filter:
            available_height = self._last_body_height
            if available_height == -1:
                header = self._get_header_renderable() if self._show_label else None
                footer = self._get_footer_renderable() if self._show_footer else None
                _, body_space = self._frame_resolve_body_space(
                    header=header, footer=footer
                )
                available_height = body_space.height
            visible_count = self._visible_count(
                self.all_choices, 0, available_body_height=available_height
            )
            self.enable_filtering = len(self.all_choices) > visible_count
        else:
            self.enable_filtering = True

        # Call parent to apply text filtering and build filtered_choices
        super()._prepare_choices()

    ################################################################@##########
    # OVERRIDE: _validate
    ################################################################@##########
    def _validate(self) -> str | None:
        entry = self._highlighted_entry()
        if entry is None:
            return "Please select an item"
        if not self.choose_dirs and entry.is_directory:
            return "Please select a file"
        return None

    ################################################################@##########
    # OVERRIDE: _confirm
    ################################################################@##########
    def _confirm(self) -> bool:
        """Enter a chosen directory, or accept the chosen path."""
        entry = self._highlighted_entry()
        if entry is None:
            return False

        if self.choose_dirs:
            if not entry.is_select_current:
                self.current_path = entry.path.resolve()
                self.filter_text = ""
                return False
        else:
            if entry.is_directory:
                self.current_path = entry.path.resolve()
                self.filter_text = ""
                return False

        target = entry.path.resolve()
        self.current_path = target
        if not self._run_on_confirm(target):
            return False
        self._error_message = None
        self.result = target
        return True

    ################################################################@##########
    # INTERNAL: _confirm_for_dialog
    ################################################################@##########
    def _confirm_for_dialog(self) -> bool:
        """Validate and confirm for Dialog.validate() without navigating into folders."""
        error = self._validate()
        if error:
            self._error_message = error
            return False
        entry = self._highlighted_entry()
        if entry is None:
            return False
        target = entry.path.resolve()
        self.current_path = target
        if not self._run_on_confirm(target):
            return False
        self._error_message = None
        self.result = target
        return True

    ################################################################@##########
    # OVERRIDE: _cancel
    ################################################################@##########
    def _cancel(self) -> None:
        self.result = None
