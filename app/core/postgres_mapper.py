from app.core.type_detector import ColumnTypeResult
from app.models.enums import PostgresType


def get_postgres_type_string(col_result: ColumnTypeResult) -> str:
    """
    Get the full PostgreSQL type string for a column, including
    length specifiers for varchar.
    """
    pg_type = col_result.postgres_type

    if pg_type == PostgresType.VARCHAR and col_result.varchar_length:
        return f"varchar({col_result.varchar_length})"

    return pg_type.value


def build_column_info(col_result: ColumnTypeResult) -> dict:
    """Build a column info dict for the API response."""
    return {
        "name": col_result.name,
        "postgres_type": get_postgres_type_string(col_result),
        "nullable": col_result.nullable,
        "detected_format": col_result.detected_format,
        "metadata": col_result.metadata,
    }
