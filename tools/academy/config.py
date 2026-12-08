"""Load academy.yaml."""
from __future__ import annotations

from pathlib import Path

import yaml

from .errors import ParseError
from .repo import root

REQUIRED_SECTIONS = ["scoring", "scheduling", "ranking", "catalog", "gates", "verdicts", "cadence"]


def load(repo=None) -> dict:
    path = root(repo) / "academy.yaml"
    try:
        cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ParseError(path, "file not found") from None
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        raise ParseError(path, f"invalid YAML: {getattr(e, 'problem', e)}", mark.line + 1 if mark else None) from None
    if not isinstance(cfg, dict):
        raise ParseError(path, "must be a mapping")
    for s in REQUIRED_SECTIONS:
        if s not in cfg:
            raise ParseError(path, f"missing section '{s}'")
    cfg["scoring"]["k"] = {int(k): v for k, v in cfg["scoring"]["k"].items()}
    cfg["_path"] = str(path)
    return cfg
