import os
import sys
from pathlib import Path

import pytest
import rich.console

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

# Rich treats TERM=dumb as non-interactive and hardcodes 80x25, which disables
# Live rendering and ignores explicit Console(width=...) in unit tests.
if os.environ.get("TERM", "").lower() in ("", "dumb", "unknown"):
    os.environ["TERM"] = "xterm-256color"


@pytest.fixture(autouse=True)
def _modern_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    # Rich decides legacy_windows from the real stdout, which is redirected
    # under pytest on Windows, so every test Console would get the ASCII
    # markers and brackets. Tests that want them set legacy_windows=True.
    monkeypatch.setattr(rich.console, "detect_legacy_windows", lambda: False)
