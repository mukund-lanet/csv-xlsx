import os

import pytest

from app.core.file_reader import read_file
from app.exceptions.custom_exceptions import EmptyFileError, UnsupportedFileTypeError


FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


class TestFileReader:
    def test_read_csv(self):
        csv_path = os.path.join(FIXTURES_DIR, "sample.csv")
        with open(csv_path, "rb") as f:
            file_bytes = f.read()

        df = read_file(file_bytes, "sample.csv")
        assert len(df) == 10
        assert "id" in df.columns
        assert "first_name" in df.columns
        assert "date" in df.columns

    def test_unsupported_file_type(self):
        with pytest.raises(UnsupportedFileTypeError):
            read_file(b"data", "test.txt")

    def test_empty_csv(self):
        with pytest.raises(EmptyFileError):
            read_file(b"", "empty.csv")

    def test_csv_columns_read_as_string(self):
        csv_path = os.path.join(FIXTURES_DIR, "sample.csv")
        with open(csv_path, "rb") as f:
            file_bytes = f.read()

        df = read_file(file_bytes, "sample.csv")
        # All columns should be read as strings (no pandas type inference)
        for col in df.columns:
            assert df[col].dtype == object
