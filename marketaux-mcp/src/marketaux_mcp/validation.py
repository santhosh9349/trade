"""Input normalisation and validation for tool parameters."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime

MAX_RESULT_WINDOW = 20_000

_DATE_FORMATS = {
    4: "%Y",
    7: "%Y-%m",
    10: "%Y-%m-%d",
    13: "%Y-%m-%dT%H",
    16: "%Y-%m-%dT%H:%M",
    19: "%Y-%m-%dT%H:%M:%S",
}
_DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2}(T\d{2}(:\d{2}(:\d{2})?)?)?)?)?$")


def csv_param(
    value: str | list[str] | None,
    transform: Callable[[str], str] | None = None,
) -> str | None:
    """Normalise a comma-separated string or list into a de-duplicated comma string."""
    if value is None:
        return None
    items = value.split(",") if isinstance(value, str) else list(value)
    result: list[str] = []
    for item in items:
        text = str(item).strip()
        if not text:
            continue
        if transform:
            text = transform(text)
        if text not in result:
            result.append(text)
    return ",".join(result) or None


def date_param(name: str, value: str | None, *, day_only: bool = False) -> str | None:
    """Validate a Marketaux date (`Y`, `Y-m`, `Y-m-d`, `Y-m-dTH`, `Y-m-dTH:i`, `Y-m-dTH:i:s`)."""
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    allowed = "Y-m-d" if day_only else "Y, Y-m, Y-m-d, Y-m-dTH, Y-m-dTH:i or Y-m-dTH:i:s"
    fmt = _DATE_FORMATS.get(len(text))
    if not _DATE_RE.match(text) or fmt is None or (day_only and len(text) != 10):
        raise ValueError(f"{name} must be in the format {allowed} (UTC), got {value!r}.")
    try:
        datetime.strptime(text, fmt)
    except ValueError:
        raise ValueError(f"{name} is not a valid calendar date/time: {value!r}.") from None
    return text


def range_param(
    name: str, value: float | None, low: float = -1.0, high: float = 1.0
) -> float | None:
    if value is None:
        return None
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}, got {value}.")
    return value


def check_bounds(
    lower_name: str, lower: float | None, upper_name: str, upper: float | None
) -> None:
    if lower is not None and upper is not None and lower > upper:
        raise ValueError(f"{lower_name} ({lower}) cannot be greater than {upper_name} ({upper}).")


def check_dates(after: str | None, before: str | None) -> None:
    if after and before and after > before:
        raise ValueError(f"published_after ({after}) is later than published_before ({before}).")


def page_params(
    limit: int | None, page: int | None, *, window: int | None = MAX_RESULT_WINDOW
) -> None:
    if limit is not None and limit < 1:
        raise ValueError(f"limit must be at least 1, got {limit}.")
    if page is not None and page < 1:
        raise ValueError(f"page must be at least 1, got {page}.")
    if window and limit is not None and page is not None and limit * page > window:
        raise ValueError(
            f"limit * page cannot exceed {window:,} (got {limit} * {page}); "
            "narrow the query instead of paginating that deep."
        )


def upper(text: str) -> str:
    return text.upper()


def lower(text: str) -> str:
    return text.lower()
