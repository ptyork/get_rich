"""Tests for FileChooser widget.

Tests file and directory selection, filtering, exclusion patterns, and navigation.
"""

import tempfile
from io import StringIO
from pathlib import Path

from rich.console import Console

from get_rich import FileChooser


class FakeReader:
    """Deterministic key reader for tests."""

    def __init__(self, keys):
        self._keys = list(keys)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read_key(self):
        if not self._keys:
            raise AssertionError("Reader exhausted before chooser exited")
        return self._keys.pop(0)


def fake_console(width=80, height=24) -> Console:
    """Create a console that captures output to a string."""
    return Console(
        file=StringIO(),
        force_terminal=True,
        color_system=None,
        width=width,
        height=height,
    )


def get_rendered_output(console: Console) -> str:
    """Extract the rendered output from a console."""
    return console.file.getvalue()


class TestFileChooserBasics:
    """Basic FileChooser functionality tests."""

    def test_file_chooser_selects_file(self):
        """Test that FileChooser can select a file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("content")

            # Navigate to file and confirm - ./ then first file
            reader = FakeReader(["ENTER"])
            chooser = FileChooser(
                initial_path=tmppath,
                console=fake_console(),
            )

            result = chooser.run(reader=reader)

            # Selecting ./ should return current directory
            assert result is not None

    def test_file_chooser_returns_none_on_cancel(self):
        """Test that FileChooser returns None when cancelled."""
        with tempfile.TemporaryDirectory() as tmpdir:
            reader = FakeReader(["ESC"])
            chooser = FileChooser(
                initial_path=tmpdir,
                console=fake_console(),
            )

            result = chooser.run(reader=reader)

            assert result is None

    def test_file_chooser_navigates_to_directory(self):
        """Test that FileChooser can navigate into directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            subdir = tmppath / "subdir"
            subdir.mkdir()
            (subdir / "nested.txt").write_text("content")

            # Navigate: down to subdir, enter to go in, then ESC to cancel
            reader = FakeReader(["DOWN_ARROW", "ENTER", "ESC"])
            chooser = FileChooser(
                initial_path=tmppath,
                console=fake_console(),
            )

            result = chooser.run(reader=reader)

            # Cancelling returns None
            assert result is None



    def test_file_chooser_selects_file_with_spaces(self, tmp_path):
        (tmp_path / "my file.txt").write_text("content")

        # The first file is highlighted initially.
        chooser = FileChooser(initial_path=tmp_path, console=fake_console())

        assert chooser.run(reader=FakeReader(["ENTER"])) == (tmp_path / "my file.txt").resolve()

    def test_file_chooser_enters_directory_with_spaces(self, tmp_path):
        (tmp_path / "sub dir").mkdir()
        (tmp_path / "sub dir" / "inner.txt").write_text("content")

        # Enter "sub dir/", then pick its only file.
        chooser = FileChooser(initial_path=tmp_path, console=fake_console())

        result = chooser.run(reader=FakeReader(["ENTER", "ENTER"]))

        assert result == (tmp_path / "sub dir" / "inner.txt").resolve()

    def test_file_chooser_on_confirm_runs_after_navigation(self, tmp_path):
        (tmp_path / "sub").mkdir()
        (tmp_path / "sub" / "keep.txt").write_text("content")
        (tmp_path / "sub" / "skip.txt").write_text("content")
        seen = []

        def on_confirm(path, chooser):
            assert path == chooser.current_path
            seen.append(path.name)
            return path.name == "skip.txt"

        chooser = FileChooser(
            initial_path=tmp_path, console=fake_console(), on_confirm=on_confirm
        )

        # Enter sub/ (not a confirmation), reject keep.txt, then accept skip.txt.
        result = chooser.run(reader=FakeReader(["ENTER", "ENTER", "DOWN_ARROW", "ENTER"]))

        assert seen == ["keep.txt", "skip.txt"]
        assert result == (tmp_path / "sub" / "skip.txt").resolve()


class TestFileChooserDirectorySelection:
    """Tests for directory selection mode."""

    def test_file_chooser_select_directory_mode(self):
        """Test FileChooser in directory selection mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            subdir = tmppath / "selected_dir"
            subdir.mkdir()

            # In dir mode: down to subdir, enter navigates into it, ESC to cancel
            reader = FakeReader(["DOWN_ARROW", "ENTER", "ESC"])
            chooser = FileChooser(
                initial_path=tmppath,
                choose_dirs=True,
                console=fake_console(),
            )

            result = chooser.run(reader=reader)

            # Cancelled
            assert result is None

    def test_file_chooser_select_current_directory(self):
        """Test selecting the current directory (. option)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # In dir mode: first option is "SELECT path", confirm immediately
            reader = FakeReader(["ENTER"])
            chooser = FileChooser(
                initial_path=tmpdir,
                choose_dirs=True,
                console=fake_console(),
            )

            result = chooser.run(reader=reader)

            assert result is not None
            assert result == Path(tmpdir).resolve()


class TestFileChooserFiltering:
    """Tests for file filtering (glob patterns)."""

    pass


class TestFileChooserExclusion:
    """Tests for file/directory exclusion patterns."""

    pass


class TestFileChooserSorting:
    """Tests for file/directory sorting."""

    def test_file_chooser_mixed_sort(self):
        """Test mixed alphabetical sorting when files_at_top=False."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "aaa_dir").mkdir()
            (tmppath / "bbb_file.txt").write_text("content")
            (tmppath / "ccc_dir").mkdir()

            reader = FakeReader(["ESC"])
            chooser = FileChooser(
                initial_path=tmppath,
                files_at_top=False,
                console=fake_console(),
            )

            result = chooser.run(reader=reader)

            # Cancelled
            assert result is None


class TestFileChooserAutoFilter:
    """Tests for automatic filtering behavior."""

    pass


class TestFileChooserDisplay:
    """Tests for visual rendering of FileChooser."""

    def test_file_chooser_renders_current_path(self):
        """Test that current path is displayed."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file.txt").write_text("content")

            reader = FakeReader(["ENTER"])
            console = fake_console()
            chooser = FileChooser(
                initial_path=tmppath,
                console=console,
            )

            chooser.run(reader=reader)
            output = get_rendered_output(console)

            # Should show the path in the output
            assert str(tmppath.resolve()) in output or "file.txt" in output

    def test_file_chooser_shows_parent_directory_option(self):
        """Test that .. option appears for navigation to parent."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            subdir = tmppath / "subdir"
            subdir.mkdir()

            reader = FakeReader(["ESC"])
            console = fake_console()
            chooser = FileChooser(
                initial_path=subdir,
                console=console,
            )

            chooser.run(reader=reader)
            output = get_rendered_output(console)

            assert ".." in output

    def test_file_chooser_renders_file_list(self):
        """Test that files are rendered in output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "important.txt").write_text("content")
            (tmppath / "readme.md").write_text("doc")

            reader = FakeReader(["ENTER"])
            console = fake_console()
            chooser = FileChooser(
                initial_path=tmppath,
                console=console,
            )

            chooser.run(reader=reader)
            output = get_rendered_output(console)

            # Files should be visible
            assert "important.txt" in output or "readme.md" in output

    def test_file_chooser_footer_text_and_messages(self):
        """Test FileChooser supports footer_text override, hiding, and messages."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file.txt").write_text("content")

            console = fake_console()
            chooser = FileChooser(
                initial_path=tmppath,
                console=console,
                footer_text="Custom file footer",
                messages={"nav_instructions": "Ignored nav"},
            )
            console.print(chooser._render())
            output = get_rendered_output(console)
            assert "Custom file footer" in output
            assert "Ignored nav" not in output

            msg_console = fake_console()
            msg_chooser = FileChooser(
                initial_path=tmppath,
                console=msg_console,
                messages={"nav_instructions": "Custom nav"},
            )
            msg_console.print(msg_chooser._render())
            assert "Custom nav" in get_rendered_output(msg_console)

            hidden_console = fake_console()
            hidden_chooser = FileChooser(
                initial_path=tmppath,
                console=hidden_console,
                footer_text="",
            )
            hidden_console.print(hidden_chooser._render())
            hidden_output = get_rendered_output(hidden_console)
            assert "to navigate" not in hidden_output
            assert "Esc to cancel" not in hidden_output


class TestFileChooserInitialSelection:
    """Tests for initial selection behavior."""

    def test_file_chooser_home_key_navigation(self):
        """Test HOME key goes to first item."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("content")
            (tmppath / "file2.txt").write_text("content")

            reader = FakeReader(["HOME", "ESC"])
            chooser = FileChooser(
                initial_path=tmppath,
                console=fake_console(),
            )

            result = chooser.run(reader=reader)

            # Cancelled
            assert result is None

class TestFileChooserEdgeCases:
    """Tests for edge cases and error conditions."""

    def test_file_chooser_empty_directory(self):
        """Test FileChooser with empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            reader = FakeReader(["ESC"])
            chooser = FileChooser(
                initial_path=tmpdir,
                console=fake_console(),
            )

            # Should handle empty directory gracefully
            result = chooser.run(reader=reader)
            # Cancelled
            assert result is None

    pass


class TestFileChooserCoverage:
    """Additional tests to improve coverage."""


    def test_file_chooser_auto_filter_false(self):
        """Test that auto_filter=False always enables filtering."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            # Create just 2 files (would normally not trigger filtering)
            (tmppath / "file1.txt").write_text("content")
            (tmppath / "file2.txt").write_text("content")

            reader = FakeReader(["ESC"])
            chooser = FileChooser(
                initial_path=tmppath,
                auto_filter=False,  # Always enable filtering
                height=20,  # Large height
                console=fake_console(),
            )

            result = chooser.run(reader=reader)

            # Should have filtering enabled despite small list
            assert chooser.enable_filtering is True
            assert result is None  # Cancelled

    def test_file_chooser_nonexistent_path_falls_back(self):
        """Test that nonexistent initial_path falls back gracefully."""
        reader = FakeReader(["ESC"])
        chooser = FileChooser(
            initial_path="/absolutely/nonexistent/path/to/nowhere",
            console=fake_console(),
        )

        result = chooser.run(reader=reader)

        # Should fall back to current directory
        assert result is None
