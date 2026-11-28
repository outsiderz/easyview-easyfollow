"""Pure helpers for safely interpreting cloud data."""

from datetime import datetime, timezone
import math
from typing import Any


def finite_number(value: Any) -> float | None:
    """Return a finite number, never invent a value for absent data."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def glucose_value(status: dict) -> float | None:
    """Read a positive glucose value in the API's native unit."""
    value = finite_number(status.get("glucose"))
    return value if value is not None and value > 0 else None


def reading_time(value: Any) -> datetime | None:
    """Convert a valid Unix timestamp; malformed values remain unknown."""
    timestamp = finite_number(value)
    if timestamp is None or timestamp <= 0:
        return None
    try:
        return datetime.fromtimestamp(timestamp, timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def patient_status(entries: list[dict], username: str) -> dict | None:
    """Resolve a patient by identity, not by position in a response."""
    for entry in entries:
        if entry["username"] == username:
            return entry["sensor_status"]
    return None
