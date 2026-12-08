"""Repository root discovery (from the package location, never the cwd) and layout constants."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

STATE_PATHS = ["sessions", "assessments", "progress", "exercises", "knowledge", "resources", "curriculum"]
VIEW_FILES = ["dashboard.md", "skill-matrix.md", "learning-history.md", "weaknesses.md", "review-queue.md"]


def root(override=None) -> Path:
    """The repository root: an explicit override (tests), else ACADEMY_REPO, else the package's own location.

    It is never derived from the current folder, so the CLI behaves the same from an exercise folder.
    """
    import os
    if override:
        return Path(override).resolve()
    env = os.environ.get("ACADEMY_REPO")
    return Path(env).resolve() if env else ROOT
