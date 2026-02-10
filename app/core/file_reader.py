import os
from io import BytesIO
from pathlib import Path

import chardet
import pandas as pd

from app.config import settings
from app.exceptions.custom_exceptions import (
    EmptyFileError,
    FileTooLargeError,
    UnsupportedFileTypeError,
)


def detect_encoding(file_bytes: bytes) -> str:
    """Detect file encoding using chardet."""
    result = chardet.detect(file_bytes[:10000])
    return result.get("encoding", "utf-8") or "utf-8"


def validate_file(filename: str, file_size: int) -> None:
    """Validate file extension and size."""
    ext = Path(filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError(ext)

    size_mb = file_size / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise FileTooLargeError(size_mb, settings.MAX_UPLOAD_SIZE_MB)


def read_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """
    Read a CSV or Excel file into a pandas DataFrame.

    Args:
        file_bytes: Raw file content as bytes.
        filename: Original filename (used for extension detection).

    Returns:
        pandas DataFrame with all data as-is (no type inference by pandas).
    """
    validate_file(filename, len(file_bytes))

    ext = Path(filename).suffix.lower()

    try:
        if ext == ".csv":
            encoding = detect_encoding(file_bytes)
            df = pd.read_csv(
                BytesIO(file_bytes),
                encoding=encoding,
                dtype=str,  # Read everything as string to avoid pandas auto-inference
                keep_default_na=False,
                na_values=[],
            )
        elif ext in (".xlsx", ".xls"):
            df = pd.read_excel(
                BytesIO(file_bytes),
                dtype=str,
                keep_default_na=False,
                na_values=[],
                engine="openpyxl" if ext == ".xlsx" else None,
            )
        else:
            raise UnsupportedFileTypeError(ext)
    except pd.errors.EmptyDataError:
        raise EmptyFileError()

    if df.empty or len(df.columns) == 0:
        raise EmptyFileError()

    # Normalize column names: strip whitespace
    df.columns = [str(c).strip() for c in df.columns]

    return df


def read_file_chunked(file_bytes: bytes, filename: str, chunk_size: int = None):
    """
    Generator that yields DataFrame chunks for large files.
    Only applicable to CSV files.
    """
    chunk_size = chunk_size or settings.DEFAULT_CHUNK_SIZE
    validate_file(filename, len(file_bytes))
    ext = Path(filename).suffix.lower()

    if ext != ".csv":
        # For Excel, read entire file (openpyxl doesn't support chunked reading)
        yield read_file(file_bytes, filename)
        return

    encoding = detect_encoding(file_bytes)
    for chunk in pd.read_csv(
        BytesIO(file_bytes),
        encoding=encoding,
        dtype=str,
        keep_default_na=False,
        na_values=[],
        chunksize=chunk_size,
    ):
        chunk.columns = [str(c).strip() for c in chunk.columns]
        yield chunk
