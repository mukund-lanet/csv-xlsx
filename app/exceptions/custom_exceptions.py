class FileReadError(Exception):
    def __init__(self, message: str = "Failed to read file"):
        self.message = message
        super().__init__(self.message)


class UnsupportedFileTypeError(Exception):
    def __init__(self, extension: str):
        self.message = f"Unsupported file type: '{extension}'. Allowed: .csv, .xlsx, .xls"
        super().__init__(self.message)


class FileTooLargeError(Exception):
    def __init__(self, size_mb: float, max_mb: int):
        self.size_mb = size_mb
        self.max_mb = max_mb
        self.message = f"File size ({size_mb:.1f}MB) exceeds maximum ({max_mb}MB)"
        super().__init__(self.message)


class EmptyFileError(Exception):
    def __init__(self):
        self.message = "The uploaded file contains no data"
        super().__init__(self.message)
