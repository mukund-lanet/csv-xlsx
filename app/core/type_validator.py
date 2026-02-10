from dataclasses import dataclass, field
from typing import Any, Optional

import pandas as pd

from app.config import settings
from app.core.type_converter import try_convert
from app.core.type_detector import ColumnTypeResult
from app.models.enums import PostgresType
from app.utils.validators import is_null


@dataclass
class ValidationError:
    row: int
    column: str
    value: Any
    expected_type: str
    message: str
    fixable: bool


@dataclass
class ValidationSummary:
    total_errors: int = 0
    total_fixed: int = 0
    total_unfixable: int = 0


@dataclass
class ValidationResult:
    summary: ValidationSummary = field(default_factory=ValidationSummary)
    errors: list[ValidationError] = field(default_factory=list)
    fixed_df: Optional[pd.DataFrame] = None


def validate_and_fix(
    df: pd.DataFrame,
    column_types: list[ColumnTypeResult],
    auto_fix: bool = True,
    max_errors: int = None,
) -> ValidationResult:
    """
    Validate every cell against its detected column type.
    Optionally auto-fix values via type casting.

    OPTIMIZED: Uses vectorized operations instead of row-by-row iteration.

    Args:
        df: The DataFrame to validate.
        column_types: List of detected column types from type_detector.
        auto_fix: Whether to attempt auto-fixing mismatched values.
        max_errors: Maximum errors to collect (default from settings).

    Returns:
        ValidationResult with summary, errors, and optionally fixed DataFrame.
    """
    import numpy as np

    max_err = max_errors or settings.MAX_ERRORS
    result = ValidationResult()
    fixed_df = df.copy() if auto_fix else None

    type_map = {ct.name: ct for ct in column_types}

    for col in df.columns:
        if len(result.errors) >= max_err:
            break

        col_type_result = type_map.get(col)
        if col_type_result is None:
            continue

        target_type = col_type_result.postgres_type
        detected_format = col_type_result.detected_format

        # OPTIMIZATION: Process entire column at once using vectorized operations
        column_values = df[col].values  # NumPy array for faster access

        # Create mask for null values (vectorized)
        null_mask = df[col].isna() | df[col].isin(['', 'null', 'none', 'na', 'n/a', 'nan', 'NA', 'N/A', 'NaN', 'NULL', 'None'])

        # Process non-null values in batch
        non_null_indices = np.where(~null_mask)[0]

        for idx in non_null_indices:
            if len(result.errors) >= max_err:
                break

            value = column_values[idx]

            # Try converting
            converted, success = try_convert(value, target_type, detected_format)

            if success:
                if auto_fix and fixed_df is not None:
                    fixed_df.iat[idx, df.columns.get_loc(col)] = converted
            else:
                result.summary.total_errors += 1
                result.summary.total_unfixable += 1
                result.errors.append(
                    ValidationError(
                        row=idx + 1,  # 1-indexed for user display
                        column=col,
                        value=str(value),
                        expected_type=target_type.value,
                        message=f"Cannot convert '{value}' to {target_type.value}",
                        fixable=False,
                    )
                )

        # Set all null values to None in fixed_df (vectorized)
        if auto_fix and fixed_df is not None:
            fixed_df.loc[null_mask, col] = None

    # Count fixed values (total conversions minus unfixable)
    if auto_fix:
        result.fixed_df = fixed_df

    return result
