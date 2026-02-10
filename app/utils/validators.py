import json
import re
import uuid as uuid_lib
from datetime import datetime

import pandas as pd

from app.models.enums import BOOLEAN_ALL_VALUES

# UUID patterns
UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE
)
UUID_NO_HYPHENS_PATTERN = re.compile(r"^[0-9a-f]{32}$", re.IGNORECASE)


def is_null(value) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    if isinstance(value, str) and value.strip().lower() in ("", "null", "none", "na", "n/a", "nan"):
        return True
    return False


def is_boolean(value) -> bool:
    if is_null(value):
        return False
    return str(value).strip().lower() in BOOLEAN_ALL_VALUES


def is_integer(value) -> bool:
    if is_null(value):
        return False
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return value == int(value) and not pd.isna(value)
    s = str(value).strip().replace(",", "")
    if not s:
        return False
    try:
        float_val = float(s)
        return float_val == int(float_val) and not pd.isna(float_val)
    except (ValueError, OverflowError):
        return False


def is_float(value) -> bool:
    if is_null(value):
        return False
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return not pd.isna(value)
    s = str(value).strip().replace(",", "")
    if not s:
        return False
    try:
        float(s)
        return True
    except (ValueError, OverflowError):
        return False


def is_uuid(value) -> bool:
    if is_null(value):
        return False
    s = str(value).strip()
    if UUID_PATTERN.match(s) or UUID_NO_HYPHENS_PATTERN.match(s):
        return True
    return False


def is_json(value) -> bool:
    if is_null(value):
        return False
    if not isinstance(value, str):
        return False
    s = value.strip()
    if not (s.startswith("{") or s.startswith("[")):
        return False
    try:
        json.loads(s)
        return True
    except (json.JSONDecodeError, ValueError):
        return False


def parse_integer(value) -> int:
    """Parse a value to integer. Raises ValueError on failure."""
    if isinstance(value, bool):
        raise ValueError("Boolean is not integer")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if pd.isna(value):
            raise ValueError("NaN")
        if value != int(value):
            raise ValueError(f"Float {value} is not a whole number")
        return int(value)
    s = str(value).strip().replace(",", "")
    f = float(s)
    if f != int(f):
        raise ValueError(f"'{value}' is not a whole number")
    return int(f)


def parse_float(value) -> float:
    """Parse a value to float. Raises ValueError on failure."""
    if isinstance(value, bool):
        raise ValueError("Boolean is not float")
    if isinstance(value, (int, float)):
        if pd.isna(value):
            raise ValueError("NaN")
        return float(value)
    s = str(value).strip().replace(",", "")
    return float(s)


def parse_boolean(value) -> bool:
    """Parse a value to boolean. Raises ValueError on failure."""
    s = str(value).strip().lower()
    if s in ("true", "yes", "y", "1", "t", "on"):
        return True
    if s in ("false", "no", "n", "0", "f", "off"):
        return False
    raise ValueError(f"Cannot convert '{value}' to boolean")


def parse_uuid(value) -> str:
    """Normalize a UUID string. Raises ValueError on failure."""
    s = str(value).strip()
    # Try adding hyphens if 32-char hex
    if UUID_NO_HYPHENS_PATTERN.match(s):
        s = f"{s[:8]}-{s[8:12]}-{s[12:16]}-{s[16:20]}-{s[20:]}"
    # Validate
    try:
        uuid_lib.UUID(s)
        return s.lower()
    except ValueError:
        raise ValueError(f"Cannot convert '{value}' to UUID")
