import pandas as pd
import pytest

from app.core.type_detector import ColumnTypeResult, detect_all_columns
from app.core.type_validator import validate_and_fix
from app.models.enums import PostgresType


class TestValidateAndFix:
    def test_valid_data_no_errors(self):
        df = pd.DataFrame({
            "id": ["1", "2", "3"],
            "name": ["Alice", "Bob", "Charlie"],
        })
        column_types = detect_all_columns(df)
        result = validate_and_fix(df, column_types)
        assert result.summary.total_errors == 0
        assert result.summary.total_unfixable == 0

    def test_auto_fix_integer_with_commas(self):
        df = pd.DataFrame({
            "amount": ["1,000", "2,500", "3,750", "4,200", "5,100",
                        "6,000", "7,300", "8,400", "9,600", "10,000"],
        })
        column_types = detect_all_columns(df)
        result = validate_and_fix(df, column_types, auto_fix=True)
        # Commas should be auto-fixed
        assert result.summary.total_unfixable == 0

    def test_unfixable_errors_reported(self):
        df = pd.DataFrame({
            "age": ["25", "30", "abc", "40", "50",
                    "60", "70", "80", "90", "100"],
        })
        column_types = [
            ColumnTypeResult(
                name="age",
                postgres_type=PostgresType.INTEGER,
                nullable=False,
            )
        ]
        result = validate_and_fix(df, column_types, auto_fix=True)
        assert result.summary.total_unfixable == 1
        assert len(result.errors) == 1
        assert result.errors[0].column == "age"
        assert result.errors[0].row == 3  # 1-indexed
        assert result.errors[0].value == "abc"

    def test_null_values_handled(self):
        df = pd.DataFrame({
            "id": ["1", "", "3", "null", "5"],
        })
        column_types = [
            ColumnTypeResult(
                name="id",
                postgres_type=PostgresType.INTEGER,
                nullable=True,
            )
        ]
        result = validate_and_fix(df, column_types, auto_fix=True)
        # Nulls should pass validation
        assert result.summary.total_unfixable == 0

    def test_max_errors_limit(self):
        # All bad data
        df = pd.DataFrame({
            "num": [f"bad_{i}" for i in range(100)],
        })
        column_types = [
            ColumnTypeResult(
                name="num",
                postgres_type=PostgresType.INTEGER,
                nullable=False,
            )
        ]
        result = validate_and_fix(df, column_types, max_errors=10)
        assert len(result.errors) <= 10
