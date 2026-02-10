from enum import Enum


class PostgresType(str, Enum):
    # Numeric types
    SMALLINT = "smallint"
    INTEGER = "integer"
    BIGINT = "bigint"
    REAL = "real"
    DOUBLE_PRECISION = "double precision"
    NUMERIC = "numeric"

    # String types
    VARCHAR = "varchar"
    TEXT = "text"

    # Boolean
    BOOLEAN = "boolean"

    # Date/Time types
    DATE = "date"
    TIME = "time without time zone"
    TIMESTAMP = "timestamp without time zone"
    TIMESTAMPTZ = "timestamp with time zone"

    # Other types
    UUID = "uuid"
    JSON = "json"
    JSONB = "jsonb"


# Priority order for type detection (most specific first)
TYPE_DETECTION_PRIORITY = [
    PostgresType.UUID,
    PostgresType.BOOLEAN,
    PostgresType.JSONB,
    PostgresType.TIMESTAMPTZ,
    PostgresType.TIMESTAMP,
    PostgresType.DATE,
    PostgresType.SMALLINT,
    PostgresType.INTEGER,
    PostgresType.BIGINT,
    PostgresType.REAL,
    PostgresType.DOUBLE_PRECISION,
    PostgresType.TEXT,
]

# Boolean truthy/falsy representations
BOOLEAN_TRUE_VALUES = {"true", "yes", "y", "1", "t", "on"}
BOOLEAN_FALSE_VALUES = {"false", "no", "n", "0", "f", "off"}
BOOLEAN_ALL_VALUES = BOOLEAN_TRUE_VALUES | BOOLEAN_FALSE_VALUES
