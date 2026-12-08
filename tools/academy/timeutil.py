"""Clock injection: --now / --today flags or ACADEMY_NOW / ACADEMY_TODAY environment variables."""
from __future__ import annotations

import os
from datetime import date, datetime

FMT = "%Y-%m-%dT%H:%M"


def parse_now(s):
    s = str(s)
    for fmt in (FMT, "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    raise ValueError(f"cannot parse time {s!r}; use YYYY-MM-DDTHH:MM")


def now(override=None) -> datetime:
    v = override or os.environ.get("ACADEMY_NOW")
    return parse_now(v) if v else datetime.now().replace(second=0, microsecond=0)


def now_str(override=None) -> str:
    return now(override).strftime(FMT)


def today(override=None) -> date:
    v = override or os.environ.get("ACADEMY_TODAY")
    if v:
        return datetime.strptime(str(v), "%Y-%m-%d").date()
    n = os.environ.get("ACADEMY_NOW")
    return parse_now(n).date() if n else date.today()
