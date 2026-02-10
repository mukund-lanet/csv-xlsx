from collections import defaultdict
from datetime import datetime
from typing import Optional

import pandas as pd

from app.utils.validators import is_null

# Supported date/datetime formats ordered by specificity
DATETIME_FORMATS = [
    # ISO 8601 with timezone
    "%Y-%m-%dT%H:%M:%S.%f%z",
    "%Y-%m-%dT%H:%M:%S%z",
    # ISO 8601
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M",
    # YMD with time
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    # DMY with time
    "%d/%m/%Y %H:%M:%S",
    "%d-%m-%Y %H:%M:%S",
    "%d.%m.%Y %H:%M:%S",
    # MDY with time
    "%m/%d/%Y %H:%M:%S",
    "%m-%d-%Y %H:%M:%S",
]

DATE_ONLY_FORMATS = [
    # YMD
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%Y.%m.%d",
    # DMY
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d.%m.%Y",
    "%d %b %Y",
    "%d %B %Y",
    # MDY
    "%m/%d/%Y",
    "%m-%d-%Y",
    "%m.%d.%Y",
    "%b %d, %Y",
    "%B %d, %Y",
]

ALL_DATE_FORMATS = DATETIME_FORMATS + DATE_ONLY_FORMATS


def try_parse_date(value: str, fmt: str) -> Optional[datetime]:
    """Try parsing a single value with a specific format."""
    try:
        return datetime.strptime(value.strip(), fmt)
    except (ValueError, AttributeError):
        return None


def is_date_value(value) -> bool:
    """Check if a value can be parsed as a date in any known format."""
    if is_null(value):
        return False
    s = str(value).strip()
    if not s:
        return False
    # Quick rejection: pure numbers (integers/floats) are not dates
    try:
        float(s.replace(",", ""))
        return False
    except ValueError:
        pass
    for fmt in ALL_DATE_FORMATS:
        if try_parse_date(s, fmt) is not None:
            return True
    return False


def detect_date_format(values: list) -> tuple[Optional[str], float, bool]:
    """
    Detect the most common date format in a list of values.

    Returns:
        (format_string, confidence_score, has_time_component)
    """
    non_null = [str(v).strip() for v in values if not is_null(v)]
    if not non_null:
        return None, 0.0, False

    format_scores: dict[str, int] = defaultdict(int)

    for value in non_null:
        # Skip pure numbers
        try:
            float(value.replace(",", ""))
            continue
        except ValueError:
            pass

        for fmt in ALL_DATE_FORMATS:
            if try_parse_date(value, fmt) is not None:
                format_scores[fmt] += 1
                break  # Use first matching format per value

    if not format_scores:
        return None, 0.0, False

    best_format = max(format_scores, key=format_scores.get)
    confidence = format_scores[best_format] / len(non_null)
    has_time = best_format in DATETIME_FORMATS

    return best_format, confidence, has_time


def parse_date_with_format(value, fmt: str) -> Optional[datetime]:
    """Parse a value using a specific detected format."""
    if is_null(value):
        return None
    return try_parse_date(str(value).strip(), fmt)


def parse_date_any_format(value) -> Optional[datetime]:
    """Try parsing a value with all known formats."""
    if is_null(value):
        return None
    s = str(value).strip()
    for fmt in ALL_DATE_FORMATS:
        result = try_parse_date(s, fmt)
        if result is not None:
            return result
    return None
