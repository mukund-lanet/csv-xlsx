from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "PostgreSQL Type Detector"
    VERSION: str = "1.0.0"

    # File upload limits
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: list[str] = [".csv", ".xlsx", ".xls"]

    # Detection thresholds
    DEFAULT_TYPE_MATCH_THRESHOLD: float = 0.90
    DEFAULT_NULL_THRESHOLD: float = 0.50
    DEFAULT_SAMPLE_SIZE: int = 10000
    DEFAULT_CHUNK_SIZE: int = 10000

    # Integer range boundaries
    SMALLINT_MIN: int = -32768
    SMALLINT_MAX: int = 32767
    INTEGER_MIN: int = -2147483648
    INTEGER_MAX: int = 2147483647

    # String type boundary
    VARCHAR_MAX_LENGTH: int = 255

    # Max errors to collect before stopping
    MAX_ERRORS: int = 1000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
