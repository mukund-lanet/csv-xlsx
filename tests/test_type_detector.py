import pandas as pd
import pytest

from app.core.type_detector import detect_all_columns, detect_column_type
from app.models.enums import PostgresType


class TestDetectColumnType:
    def test_integer_column(self):
        values = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]
        result = detect_column_type("id", values)
        assert result.postgres_type in (
            PostgresType.SMALLINT,
            PostgresType.INTEGER,
        )

    def test_bigint_column(self):
        values = [str(i * 10_000_000_000) for i in range(1, 11)]
        result = detect_column_type("big_id", values)
        assert result.postgres_type == PostgresType.BIGINT

    def test_float_column(self):
        values = ["1.5", "2.7", "3.14", "4.0", "5.99", "6.1", "7.8", "8.3", "9.2", "10.6"]
        result = detect_column_type("score", values)
        assert result.postgres_type in (
            PostgresType.REAL,
            PostgresType.DOUBLE_PRECISION,
        )

    def test_text_column(self):
        values = ["Alice", "Bob", "Charlie", "Diana", "Eve", "Frank", "Grace", "Heidi", "Ivan", "Judy"]
        result = detect_column_type("name", values)
        assert result.postgres_type in (PostgresType.VARCHAR, PostgresType.TEXT)

    def test_boolean_column(self):
        values = ["true", "false", "yes", "no", "1", "0", "true", "false", "true", "false"]
        result = detect_column_type("is_active", values)
        assert result.postgres_type == PostgresType.BOOLEAN

    def test_date_column(self):
        values = [
            "15/10/2017", "16/08/2016", "21/05/2015",
            "15/10/2017", "16/08/2016", "21/05/2015",
            "15/10/2017", "16/08/2016", "21/05/2015",
            "10/12/2018",
        ]
        result = detect_column_type("date", values)
        assert result.postgres_type == PostgresType.DATE
        assert result.detected_format is not None

    def test_uuid_column(self):
        values = [
            "550e8400-e29b-41d4-a716-446655440000",
            "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
            "6ba7b811-9dad-11d1-80b4-00c04fd430c8",
            "6ba7b812-9dad-11d1-80b4-00c04fd430c8",
            "6ba7b813-9dad-11d1-80b4-00c04fd430c8",
            "6ba7b814-9dad-11d1-80b4-00c04fd430c8",
            "6ba7b815-9dad-11d1-80b4-00c04fd430c8",
            "6ba7b816-9dad-11d1-80b4-00c04fd430c8",
            "6ba7b817-9dad-11d1-80b4-00c04fd430c8",
            "6ba7b818-9dad-11d1-80b4-00c04fd430c8",
        ]
        result = detect_column_type("email_id", values)
        assert result.postgres_type == PostgresType.UUID

    def test_all_null_column(self):
        values = [None, "", "null", "NA", "nan", None, "", "N/A", None, ""]
        result = detect_column_type("empty_col", values)
        assert result.postgres_type == PostgresType.TEXT
        assert result.nullable is True

    def test_mixed_integer_with_some_strings(self):
        # 90% integers, 10% string — should still detect as integer
        values = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "bad"]
        result = detect_column_type("mixed", values, type_match_threshold=0.90)
        assert result.postgres_type in (
            PostgresType.SMALLINT,
            PostgresType.INTEGER,
        )

    def test_nullable_detection(self):
        values = ["1", None, "3", "", "5", "null", "7", "NA", "9", "10"]
        result = detect_column_type("nullable_col", values)
        assert result.nullable is True


class TestDetectAllColumns:
    def test_full_dataframe(self):
        df = pd.DataFrame({
            "id": ["1", "2", "3", "4", "5"],
            "name": ["Alice", "Bob", "Charlie", "Diana", "Eve"],
            "active": ["true", "false", "yes", "no", "true"],
            "score": ["85.5", "92.3", "78.1", "91.0", "88.7"],
        })
        results = detect_all_columns(df)
        assert len(results) == 4

        type_map = {r.name: r.postgres_type for r in results}
        assert type_map["id"] in (PostgresType.SMALLINT, PostgresType.INTEGER)
        assert type_map["name"] in (PostgresType.VARCHAR, PostgresType.TEXT)
        assert type_map["active"] == PostgresType.BOOLEAN
        assert type_map["score"] in (PostgresType.REAL, PostgresType.DOUBLE_PRECISION)
