"""Note demos: plain text for warnings, hints and status lines."""

from __future__ import annotations

from .. import NOTE_DANGER, NOTE_INFO, NOTE_SUCCESS, NOTE_WARNING, Note


def note_presets() -> None:
    """Four built-in looks. Each has its own glyph, so it reads without color."""
    Note("Deleting a project can't be undone.", styles=NOTE_DANGER).run()
    Note("Backups use 2 GB of your 5 GB quota.", styles=NOTE_WARNING).run()
    Note("The last backup finished an hour ago.", styles=NOTE_SUCCESS).run()
    Note("Changes apply after a restart.", styles=NOTE_INFO).run()


def note_with_a_title() -> None:
    """With a title, the glyph goes on both sides of it."""
    Note(
        "Deleting a project can't be undone. Its files, issues and settings"
        " are removed for everyone, and nobody can get them back.",
        title_text="Danger",
        width=50,
        styles={**NOTE_DANGER, "show_border": True},
    ).run()


def note_with_custom_styles() -> None:
    """Any glyph, colors and padding: a preset is just a style dict."""
    Note(
        "Try [bold]Ctrl+J[/bold] to add a line in a TextArea.",
        title_text="Tip",
        styles={
            "glyph": "★",
            "glyph_style": "bold #ffd23f",
            "glyph_position": "text",
            "border_style": "#ffd23f",
            "show_border": True,
            "padding": 1,
        },
    ).run()


note_demos = {
    "Note": [
        note_presets,
        note_with_a_title,
        note_with_custom_styles,
    ],
}
