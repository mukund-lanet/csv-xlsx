from datetime import datetime
from typing import Any, Optional

from app.models.enums import PostgresType
from app.utils.date_parser import parse_date_any_format, parse_date_with_format
from app.utils.validators import (
    is_null,
    parse_boolean,
    parse_float,
    parse_integer,
    parse_uuid,
)


def convert_to_integer(value: Any) -> int:
    """Attempt to convert value to integer."""
    if isinstance(value, str):
        value = value.strip().replace(",", "")
    return parse_integer(value)


def convert_to_float(value: Any) -> float:
    """Attempt to convert value to float."""
    if isinstance(value, str):
        value = value.strip().replace(",", "")
    return parse_float(value)


def convert_to_boolean(value: Any) -> bool:
    """Attempt to convert value to boolean."""
    return parse_boolean(value)


def convert_to_uuid(value: Any) -> str:
    """Attempt to convert value to UUID string."""
    return parse_uuid(value)


def convert_to_date(value: Any, detected_format: Optional[str] = None) -> str:
    """Attempt to convert value to ISO date string."""
    if detected_format:
        result = parse_date_with_format(value, detected_format)
        if result:
            return result.strftime("%Y-%m-%d")
    result = parse_date_any_format(value)
    if result:
        return result.strftime("%Y-%m-%d")
    raise ValueError(f"Cannot convert '{value}' to date")


def convert_to_timestamp(value: Any, detected_format: Optional[str] = None) -> str:
    """Attempt to convert value to ISO timestamp string."""
    if detected_format:
        result = parse_date_with_format(value, detected_format)
        if result:
            return result.isoformat()
    result = parse_date_any_format(value)
    if result:
        return result.isoformat()
    raise ValueError(f"Cannot convert '{value}' to timestamp")


def convert_to_text(value: Any) -> str:
    """Convert any value to text (always succeeds)."""
    if is_null(value):
        return None
    return str(value)


# Registry of converters per PostgresType
CONVERTERS = {
    PostgresType.SMALLINT: convert_to_integer,
    PostgresType.INTEGER: convert_to_integer,
    PostgresType.BIGINT: convert_to_integer,
    PostgresType.REAL: convert_to_float,
    PostgresType.DOUBLE_PRECISION: convert_to_float,
    PostgresType.NUMERIC: convert_to_float,
    PostgresType.BOOLEAN: convert_to_boolean,
    PostgresType.UUID: convert_to_uuid,
    PostgresType.DATE: convert_to_date,
    PostgresType.TIMESTAMP: convert_to_timestamp,
    PostgresType.TIMESTAMPTZ: convert_to_timestamp,
    PostgresType.VARCHAR: convert_to_text,
    PostgresType.TEXT: convert_to_text,
    PostgresType.JSONB: convert_to_text,  # JSON stays as string
}


def try_convert(
    value: Any,
    target_type: PostgresType,
    detected_format: Optional[str] = None,
) -> tuple[Any, bool]:
    """
    Attempt to convert a value to the target PostgreSQL type.

    Returns:
        (converted_value, success)
    """
    if is_null(value):
        return None, True

    converter = CONVERTERS.get(target_type, convert_to_text)

    try:
        # Date/timestamp converters need the format argument
        if target_type in (PostgresType.DATE, PostgresType.TIMESTAMP, PostgresType.TIMESTAMPTZ):
            converted = converter(value, detected_format)
        else:
            converted = converter(value)
        return converted, True
    except (ValueError, TypeError, OverflowError):
        return value, False
