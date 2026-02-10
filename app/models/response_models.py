from typing import Any, Optional

from pydantic import BaseModel


class ColumnResponse(BaseModel):
    name: str
    postgres_type: str
    nullable: bool
    detected_format: Optional[str] = None
    values: Optional[list[Any]] = None
    metadata: dict = {}


class ValidationErrorResponse(BaseModel):
    row: int
    column: str
    value: str
    expected_type: str
    message: str
    fixable: bool


class ValidationSummaryResponse(BaseModel):
    total_errors: int = 0
    total_fixed: int = 0
    total_unfixable: int = 0


class DetectTypesResponse(BaseModel):
    columns: list[ColumnResponse]
    row_count: int
    validation_summary: Optional[ValidationSummaryResponse] = None
    errors: list[ValidationErrorResponse] = []


class ApiResponse(BaseModel):
    response: DetectTypesResponse


class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str


class PostgresTypeInfo(BaseModel):
    name: str
    description: str


class TypesListResponse(BaseModel):
    postgres_types: list[PostgresTypeInfo]


class ErrorResponse(BaseModel):
    error: dict
