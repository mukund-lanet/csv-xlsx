from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np
import pandas as pd

from app.config import settings
from app.models.enums import PostgresType, TYPE_DETECTION_PRIORITY
from app.utils.date_parser import detect_date_format, is_date_value
from app.utils.validators import (
    is_boolean,
    is_float,
    is_integer,
    is_json,
    is_null,
    is_uuid,
    parse_integer,
)


@dataclass
class ColumnTypeResult:
    """Result of type detection for a single column."""
    name: str
    postgres_type: PostgresType
    nullable: bool
    detected_format: Optional[str] = None
    varchar_length: Optional[int] = None
    metadata: dict = field(default_factory=dict)


# Map PostgresType to its validator function
TYPE_VALIDATORS = {
    PostgresType.UUID: is_uuid,
    PostgresType.BOOLEAN: is_boolean,
    PostgresType.JSONB: is_json,
    PostgresType.DATE: is_date_value,
    PostgresType.TIMESTAMP: is_date_value,
    PostgresType.TIMESTAMPTZ: is_date_value,
    PostgresType.SMALLINT: is_integer,
    PostgresType.INTEGER: is_integer,
    PostgresType.BIGINT: is_integer,
    PostgresType.REAL: is_float,
    PostgresType.DOUBLE_PRECISION: is_float,
    PostgresType.TEXT: lambda v: True,
}


def _compute_type_score(values: list, pg_type: PostgresType) -> float:
    """
    Compute fraction of non-null values matching a type.
    OPTIMIZED: Uses vectorized operations where possible.
    """
    if not values:
        return 0.0

    validator = TYPE_VALIDATORS.get(pg_type, lambda v: True)

    # For simple types, use vectorized NumPy operations
    if pg_type in (PostgresType.INTEGER, PostgresType.SMALLINT, PostgresType.BIGINT):
        # Vectorized integer check
        try:
            arr = np.array(values, dtype=object)
            # Try to convert to numeric, coerce errors to NaN
            numeric = pd.to_numeric(arr, errors='coerce')
            # Check which ones are whole numbers (integers)
            # Suppress warning for invalid values during cast
            with np.errstate(invalid='ignore'):
                is_int = ~np.isnan(numeric) & (numeric == numeric.astype(int))
            return np.sum(is_int) / len(values)
        except:
            # Fallback to loop if vectorization fails
            matches = sum(1 for v in values if validator(v))
            return matches / len(values)

    elif pg_type in (PostgresType.REAL, PostgresType.DOUBLE_PRECISION):
        # Vectorized float check
        try:
            arr = np.array(values, dtype=object)
            numeric = pd.to_numeric(arr, errors='coerce')
            is_float = ~np.isnan(numeric)
            return np.sum(is_float) / len(values)
        except:
            matches = sum(1 for v in values if validator(v))
            return matches / len(values)

    else:
        # For complex types (UUID, JSON, etc.), use loop-based validation
        matches = sum(1 for v in values if validator(v))
        return matches / len(values)


def _refine_integer_type(values: list) -> PostgresType:
    """
    Determine smallint/integer/bigint based on value range.
    OPTIMIZED: Uses NumPy vectorized operations.
    """
    try:
        # Convert to NumPy array and use vectorized numeric conversion
        arr = np.array(values, dtype=object)
        numeric = pd.to_numeric(arr, errors='coerce')

        # Filter out NaN values
        int_values = numeric[~np.isnan(numeric)]

        if len(int_values) == 0:
            return PostgresType.INTEGER

        # Vectorized min/max
        min_val = np.min(int_values)
        max_val = np.max(int_values)

        if settings.SMALLINT_MIN <= min_val and max_val <= settings.SMALLINT_MAX:
            return PostgresType.SMALLINT
        elif settings.INTEGER_MIN <= min_val and max_val <= settings.INTEGER_MAX:
            return PostgresType.INTEGER
        else:
            return PostgresType.BIGINT

    except Exception:
        # Fallback to original implementation if vectorization fails
        int_values = []
        for v in values:
            try:
                int_values.append(parse_integer(v))
            except (ValueError, TypeError, OverflowError):
                continue

        if not int_values:
            return PostgresType.INTEGER

        min_val = min(int_values)
        max_val = max(int_values)

        if settings.SMALLINT_MIN <= min_val and max_val <= settings.SMALLINT_MAX:
            return PostgresType.SMALLINT
        elif settings.INTEGER_MIN <= min_val and max_val <= settings.INTEGER_MAX:
            return PostgresType.INTEGER
        else:
            return PostgresType.BIGINT


def _refine_float_type(values: list) -> PostgresType:
    """Determine real vs double precision based on decimal places."""
    max_decimals = 0
    for v in values:
        try:
            s = str(v).strip()
            if "." in s:
                decimals = len(s.split(".")[-1].rstrip("0"))
                max_decimals = max(max_decimals, decimals)
        except (ValueError, TypeError):
            continue

    if max_decimals <= 6:
        return PostgresType.REAL
    return PostgresType.DOUBLE_PRECISION


def _compute_string_length(values: list) -> int:
    """Compute max string length for varchar sizing."""
    return max((len(str(v)) for v in values if not is_null(v)), default=0)


def _build_metadata(values: list, non_null: list) -> dict:
    """Build column metadata."""
    meta = {
        "total_count": len(values),
        "null_count": len(values) - len(non_null),
        "unique_count": len(set(str(v) for v in non_null)),
    }
    return meta


def detect_column_type(
    name: str,
    values: list,
    type_match_threshold: float = None,
    null_threshold: float = None,
    sample_size: int = None,
) -> ColumnTypeResult:
    """
    Detect the best PostgreSQL data type for a column.

    Algorithm:
    1. Separate null and non-null values
    2. Sample if column is large
    3. Score each type by % match (priority order)
    4. Pick the most specific type above threshold
    5. Refine numeric subtypes based on value ranges
    """
    threshold = type_match_threshold or settings.DEFAULT_TYPE_MATCH_THRESHOLD
    null_thresh = null_threshold or settings.DEFAULT_NULL_THRESHOLD
    sample_sz = sample_size or settings.DEFAULT_SAMPLE_SIZE

    # Separate nulls
    non_null = [v for v in values if not is_null(v)]
    null_pct = (len(values) - len(non_null)) / len(values) if values else 0
    nullable = null_pct > 0  # Mark nullable if any nulls present

    metadata = _build_metadata(values, non_null)

    # All null column
    if not non_null:
        return ColumnTypeResult(
            name=name,
            postgres_type=PostgresType.TEXT,
            nullable=True,
            metadata=metadata,
        )

    # Sample for large columns
    sample = non_null
    if len(non_null) > sample_sz:
        import random
        random.seed(42)
        sample = random.sample(non_null, sample_sz)

    # Score each type in priority order
    type_scores: dict[PostgresType, float] = {}
    for pg_type in TYPE_DETECTION_PRIORITY:
        score = _compute_type_score(sample, pg_type)
        type_scores[pg_type] = score

    # Find the most specific type above threshold
    # Priority order means first match wins (UUID before BOOLEAN before INTEGER, etc.)
    selected_type = PostgresType.TEXT
    detected_format = None
    varchar_length = None

    for pg_type in TYPE_DETECTION_PRIORITY:
        score = type_scores.get(pg_type, 0)
        if score >= threshold:
            # For date types, use the date-specific score and detect format
            if pg_type in (PostgresType.DATE, PostgresType.TIMESTAMP, PostgresType.TIMESTAMPTZ):
                fmt, confidence, has_time = detect_date_format(sample)
                if fmt and confidence >= threshold:
                    detected_format = fmt
                    if has_time:
                        selected_type = PostgresType.TIMESTAMP
                    else:
                        selected_type = PostgresType.DATE
                    break
                continue

            # For integer types, check if values match integer specifically
            if pg_type in (PostgresType.SMALLINT, PostgresType.INTEGER, PostgresType.BIGINT):
                # Only pick integer if score is above threshold AND float score
                # is not significantly higher (i.e., values are whole numbers)
                int_score = type_scores.get(PostgresType.INTEGER, 0)
                float_score = type_scores.get(PostgresType.DOUBLE_PRECISION, 0)
                if int_score >= threshold:
                    selected_type = _refine_integer_type(sample)
                    break
                continue

            # For float types
            if pg_type in (PostgresType.REAL, PostgresType.DOUBLE_PRECISION):
                float_score = type_scores.get(PostgresType.DOUBLE_PRECISION, 0)
                int_score = type_scores.get(PostgresType.INTEGER, 0)
                # Only use float if not all integers
                if float_score >= threshold and int_score < threshold:
                    selected_type = _refine_float_type(sample)
                    break
                elif float_score >= threshold and int_score >= threshold:
                    # All values are integers, prefer integer type
                    continue
                continue

            selected_type = pg_type
            break

    # If text, determine varchar vs text
    if selected_type == PostgresType.TEXT:
        max_len = _compute_string_length(non_null)
        if max_len <= settings.VARCHAR_MAX_LENGTH:
            selected_type = PostgresType.VARCHAR
            varchar_length = min(int(max_len * 1.5), 255) if max_len > 0 else 255

    metadata["type_scores"] = {k.value: round(v, 4) for k, v in type_scores.items()}

    return ColumnTypeResult(
        name=name,
        postgres_type=selected_type,
        nullable=nullable,
        detected_format=detected_format,
        varchar_length=varchar_length,
        metadata=metadata,
    )


def detect_all_columns(
    df: pd.DataFrame,
    type_match_threshold: float = None,
    null_threshold: float = None,
    sample_size: int = None,
) -> list[ColumnTypeResult]:
    """
    Detect types for all columns in a DataFrame.
    OPTIMIZED: Uses NumPy arrays instead of Python lists.
    """
    results = []
    for col in df.columns:
        # Use NumPy array directly instead of converting to list
        values = df[col].values.tolist()  # Faster than df[col].tolist()
        result = detect_column_type(
            name=col,
            values=values,
            type_match_threshold=type_match_threshold,
            null_threshold=null_threshold,
            sample_size=sample_size,
        )
        results.append(result)
    return results
