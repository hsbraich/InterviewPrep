"""Load and write Markdown files with YAML front matter."""
from __future__ import annotations

from pathlib import Path

import yaml

from .errors import ParseError


def split(text: str, path="<string>"):
    """Return (front_matter_dict, body, front_matter_lines). Raises ParseError."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise ParseError(path, "missing front matter (file must start with '---')", 1)
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        raise ParseError(path, "front matter is not closed with '---'", 1)
    raw = "".join(lines[1:end])
    try:
        data = yaml.safe_load(raw) or {}
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        line = (mark.line + 2) if mark else None  # +1 for 1-based, +1 for the opening '---'
        problem = getattr(e, "problem", str(e))
        raise ParseError(path, f"invalid YAML: {problem}", line) from None
    if not isinstance(data, dict):
        raise ParseError(path, "front matter must be a mapping", 2)
    return data, "".join(lines[end + 1:]), end + 1


def load(path):
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ParseError(p, "file not found") from None
    data, body, _ = split(text, p)
    return data, body


def dump(data: dict, body: str = "") -> str:
    fm = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, default_flow_style=False)
    return f"---\n{fm}---\n{body}"


def write(path, data: dict, body: str = ""):
    Path(path).write_text(dump(data, body), encoding="utf-8", newline="\n")
