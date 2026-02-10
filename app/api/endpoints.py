import json
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import settings
from app.core.file_reader import read_file
from app.core.postgres_mapper import build_column_info
from app.core.type_detector import detect_all_columns
from app.core.type_validator import validate_and_fix
from app.exceptions.custom_exceptions import (
    EmptyFileError,
    FileTooLargeError,
    UnsupportedFileTypeError,
)
from app.models.enums import PostgresType
from app.models.request_models import DetectionConfig
from app.models.response_models import (
    ApiResponse,
    ColumnResponse,
    DetectTypesResponse,
    ErrorResponse,
    HealthResponse,
    PostgresTypeInfo,
    TypesListResponse,
    ValidationErrorResponse,
    ValidationSummaryResponse,
)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(status="healthy", version=settings.VERSION)


@router.get("/api/v1/types", response_model=TypesListResponse)
async def list_types():
    type_descriptions = {
        PostgresType.SMALLINT: "2-byte signed integer (-32768 to 32767)",
        PostgresType.INTEGER: "4-byte signed integer (-2147483648 to 2147483647)",
        PostgresType.BIGINT: "8-byte signed integer",
        PostgresType.REAL: "4-byte floating point (6 decimal digits)",
        PostgresType.DOUBLE_PRECISION: "8-byte floating point (15 decimal digits)",
        PostgresType.NUMERIC: "Variable-precision decimal",
        PostgresType.BOOLEAN: "true/false",
        PostgresType.VARCHAR: "Variable-length string with limit",
        PostgresType.TEXT: "Unlimited-length string",
        PostgresType.DATE: "Calendar date (YYYY-MM-DD)",
        PostgresType.TIMESTAMP: "Date and time without timezone",
        PostgresType.TIMESTAMPTZ: "Date and time with timezone",
        PostgresType.UUID: "Universally unique identifier",
        PostgresType.JSONB: "Binary JSON data",
    }
    return TypesListResponse(
        postgres_types=[
            PostgresTypeInfo(name=t.value, description=d)
            for t, d in type_descriptions.items()
        ]
    )


@router.post("/api/v1/detect-types", response_model=ApiResponse)
async def detect_types(
    file: UploadFile = File(...),
    config: Optional[str] = Form(default=None),
):
    """
    Upload a CSV or Excel file to detect PostgreSQL data types for each column.

    - Analyzes data distribution to determine the best type per column
    - Validates all rows against detected types
    - Auto-fixes values via casting where possible
    - Reports unfixable validation errors
    """
    # Parse config
    detection_config = DetectionConfig()
    if config:
        try:
            config_dict = json.loads(config)
            detection_config = DetectionConfig(**config_dict)
        except (json.JSONDecodeError, ValueError) as e:
            raise HTTPException(status_code=400, detail=f"Invalid config JSON: {e}")

    # Read file
    try:
        file_bytes = await file.read()
        df = read_file(file_bytes, file.filename)
    except UnsupportedFileTypeError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except FileTooLargeError as e:
        raise HTTPException(status_code=413, detail=e.message)
    except EmptyFileError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read file: {str(e)}")

    # Detect types
    column_types = detect_all_columns(
        df,
        type_match_threshold=detection_config.type_match_threshold,
        null_threshold=detection_config.null_threshold,
        sample_size=detection_config.sample_size,
    )

    # Validate and fix (skip if skip_validation is True for faster processing)
    if detection_config.skip_validation:
        # Skip validation entirely for performance
        from app.core.type_validator import ValidationResult, ValidationSummary
        validation_result = ValidationResult(
            summary=ValidationSummary(total_errors=0, total_fixed=0, total_unfixable=0),
            errors=[],
            fixed_df=df if detection_config.auto_fix else None,
        )
    else:
        validation_result = validate_and_fix(
            df,
            column_types,
            auto_fix=detection_config.auto_fix,
            max_errors=detection_config.max_errors,
        )

    # Build response
    columns = []
    for ct in column_types:
        col_info = build_column_info(ct)
        values = None
        if detection_config.return_values:
            if detection_config.auto_fix and validation_result.fixed_df is not None:
                values = validation_result.fixed_df[ct.name].tolist()
            else:
                values = df[ct.name].tolist()
            # Convert NaN/None to None for JSON serialization
            values = [None if v is None or (isinstance(v, float) and v != v) else v for v in values]

        columns.append(
            ColumnResponse(
                name=col_info["name"],
                postgres_type=col_info["postgres_type"],
                nullable=col_info["nullable"],
                detected_format=col_info["detected_format"],
                values=values,
                metadata=col_info["metadata"],
            )
        )

    errors = [
        ValidationErrorResponse(
            row=e.row,
            column=e.column,
            value=e.value,
            expected_type=e.expected_type,
            message=e.message,
            fixable=e.fixable,
        )
        for e in validation_result.errors
    ]

    return ApiResponse(
        response=DetectTypesResponse(
            columns=columns,
            row_count=len(df),
            validation_summary=ValidationSummaryResponse(
                total_errors=validation_result.summary.total_errors,
                total_fixed=validation_result.summary.total_fixed,
                total_unfixable=validation_result.summary.total_unfixable,
            ),
            errors=errors,
        )
    )
