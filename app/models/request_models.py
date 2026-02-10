from typing import Optional

from pydantic import BaseModel, Field


class DetectionConfig(BaseModel):
    type_match_threshold: float = Field(
        default=0.90,
        ge=0.5,
        le=1.0,
        description="Minimum fraction of values that must match a type (0.5 to 1.0)",
    )
    null_threshold: float = Field(
        default=0.50,
        ge=0.0,
        le=1.0,
        description="Null fraction threshold for marking column as nullable",
    )
    auto_fix: bool = Field(
        default=True,
        description="Whether to attempt auto-fixing mismatched values",
    )
    skip_validation: bool = Field(
        default=False,
        description="Skip row-by-row validation for faster processing (recommended for large files)",
    )
    return_values: bool = Field(
        default=True,
        description="Whether to include all column values in the response",
    )
    max_errors: int = Field(
        default=1000,
        ge=1,
        le=10000,
        description="Maximum number of validation errors to collect",
    )
    sample_size: int = Field(
        default=10000,
        ge=100,
        le=100000,
        description="Number of rows to sample for type detection on large files",
    )
