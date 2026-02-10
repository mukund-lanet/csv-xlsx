# PostgreSQL Data Type Detector

A Python/FastAPI utility that reads CSV or Excel files, automatically detects the best PostgreSQL data type for each column, validates data, auto-fixes type mismatches where possible, and reports errors for unfixable values.

---

## Table of Contents

- [Overview](#overview)
- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Running the Server](#running-the-server)
- [API Endpoints](#api-endpoints)
- [Configuration Options](#configuration-options)
- [Supported PostgreSQL Types](#supported-postgresql-types)
- [Type Detection Algorithm](#type-detection-algorithm)
- [Auto-Fix (Type Casting) Rules](#auto-fix-type-casting-rules)
- [Validation Error Format](#validation-error-format)
- [Example Usage](#example-usage)
- [Running Tests](#running-tests)
- [Docker](#docker)
- [Environment Variables](#environment-variables)

---

## Overview

Users upload **CSV** or **Excel** files. The utility:

1. **Detects** the most appropriate PostgreSQL data type for each column based on data distribution (threshold-based, default 90%).
2. **Validates** every row to check if data matches the detected type.
3. **Auto-fixes** mismatched data via type casting/conversion where possible (e.g., `"1,000"` to `1000`, `"yes"` to `true`).
4. **Reports errors** for unfixable values, including: column name, row number, expected type, and the invalid value.

The user can then correct the data in the CSV/Excel file and upload again.

---

## How It Works

```
CSV/Excel File
      |
      v
 [File Reader]          -- Reads file, auto-detects encoding
      |
      v
 [Type Detector]        -- Scores each column against all PG types
      |                     using threshold-based algorithm (default 90%)
      v
 [Type Validator]       -- Validates every row against detected types
      |
      v
 [Type Converter]       -- Attempts auto-fix via casting chains
      |
      v
 [JSON Response]        -- Returns detected types, fixed values, and errors
```

---

## Project Structure

```
postgresql-type-detector/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI application entry point
│   ├── config.py                  # Settings & thresholds (via env vars)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── enums.py               # PostgresType enum + detection priority
│   │   ├── request_models.py      # Pydantic request schemas
│   │   └── response_models.py     # Pydantic response schemas
│   ├── core/
│   │   ├── __init__.py
│   │   ├── file_reader.py         # CSV/Excel ingestion (pandas + chardet)
│   │   ├── type_detector.py       # Core threshold-based type detection
│   │   ├── type_validator.py      # Row-by-row validation + error collection
│   │   ├── type_converter.py      # Auto-fix via casting chains per type
│   │   └── postgres_mapper.py     # Maps detected types to PG type strings
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── date_parser.py         # 25+ date format detection & parsing
│   │   └── validators.py          # Per-type validators (is_integer, is_uuid, etc.)
│   ├── api/
│   │   ├── __init__.py
│   │   └── endpoints.py           # REST API endpoint definitions
│   └── exceptions/
│       ├── __init__.py
│       └── custom_exceptions.py   # Custom exception classes
├── tests/
│   ├── __init__.py
│   ├── test_type_detector.py      # Type detection tests (11 test cases)
│   ├── test_type_validator.py     # Validation & auto-fix tests (5 test cases)
│   ├── test_file_reader.py        # File reading tests (4 test cases)
│   └── fixtures/
│       └── sample.csv             # Sample test data (10 rows, 10 columns)
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Prerequisites

- **Python 3.9+**
- **pip** (Python package manager)

---

## Installation

```bash
# Navigate to the project folder
cd postgresql-type-detector

# Install dependencies
python3 -m pip install -r requirements.txt
```

---

## Running the Server

### Start on port 5091

```bash
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 5091
```

### Start with auto-reload (development)

```bash
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 5091 --reload
```

### Stop the server

Press `Ctrl + C` in the terminal.

### Verify it's running

```bash
curl http://localhost:5091/health
# {"status":"healthy","version":"1.0.0"}
```

### Swagger UI (Interactive Docs)

Open in browser: **http://localhost:5091/docs**

---

## API Endpoints

### 1. `GET /health` — Health Check

```bash
curl http://localhost:5091/health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

---

### 2. `GET /api/v1/types` — List Supported PostgreSQL Types

```bash
curl http://localhost:5091/api/v1/types
```

**Response:**
```json
{
  "postgres_types": [
    { "name": "smallint", "description": "2-byte signed integer (-32768 to 32767)" },
    { "name": "integer", "description": "4-byte signed integer (-2147483648 to 2147483647)" },
    { "name": "bigint", "description": "8-byte signed integer" },
    { "name": "real", "description": "4-byte floating point (6 decimal digits)" },
    { "name": "double precision", "description": "8-byte floating point (15 decimal digits)" },
    { "name": "numeric", "description": "Variable-precision decimal" },
    { "name": "boolean", "description": "true/false" },
    { "name": "varchar", "description": "Variable-length string with limit" },
    { "name": "text", "description": "Unlimited-length string" },
    { "name": "date", "description": "Calendar date (YYYY-MM-DD)" },
    { "name": "timestamp without time zone", "description": "Date and time without timezone" },
    { "name": "timestamp with time zone", "description": "Date and time with timezone" },
    { "name": "uuid", "description": "Universally unique identifier" },
    { "name": "jsonb", "description": "Binary JSON data" }
  ]
}
```

---

### 3. `POST /api/v1/detect-types` — Detect Types from File

Upload a CSV or Excel file. Optionally pass a JSON config string.

```bash
curl -X POST http://localhost:5091/api/v1/detect-types \
  -F "file=@/path/to/your/file.csv"
```

**With custom config:**
```bash
curl -X POST http://localhost:5091/api/v1/detect-types \
  -F "file=@/path/to/your/file.csv" \
  -F 'config={"type_match_threshold": 0.85, "auto_fix": true, "max_errors": 500}'
```

**Response:**
```json
{
  "response": {
    "columns": [
      {
        "name": "id",
        "postgres_type": "smallint",
        "nullable": false,
        "detected_format": null,
        "values": [1, 2, 3, 4, 5],
        "metadata": {
          "total_count": 5,
          "null_count": 0,
          "unique_count": 5,
          "type_scores": { "uuid": 0.0, "boolean": 0.0, "integer": 1.0, "text": 1.0 }
        }
      },
      {
        "name": "created_at",
        "postgres_type": "date",
        "nullable": false,
        "detected_format": "%d/%m/%Y",
        "values": ["2017-10-15", "2016-08-16", "2015-05-21"],
        "metadata": { "total_count": 3, "null_count": 0, "unique_count": 3 }
      }
    ],
    "row_count": 5,
    "validation_summary": {
      "total_errors": 1,
      "total_fixed": 0,
      "total_unfixable": 1
    },
    "errors": [
      {
        "row": 3,
        "column": "age",
        "value": "N/A",
        "expected_type": "integer",
        "message": "Cannot convert 'N/A' to integer",
        "fixable": false
      }
    ]
  }
}
```

---

## Configuration Options

Pass as JSON string in the `config` form field:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `type_match_threshold` | float | `0.90` | Minimum fraction (0.5–1.0) of values that must match a type for it to be selected |
| `null_threshold` | float | `0.50` | Null fraction threshold for marking a column as nullable |
| `auto_fix` | bool | `true` | Whether to attempt auto-fixing mismatched values via casting |
| `return_values` | bool | `true` | Whether to include all column values in the response |
| `max_errors` | int | `1000` | Maximum number of validation errors to collect (1–10000) |
| `sample_size` | int | `10000` | Number of rows to sample for type detection on large files (100–100000) |

---

## Supported PostgreSQL Types

The detector identifies and maps to these PostgreSQL types:

| Category | Type | When Selected |
|----------|------|---------------|
| **Numeric** | `smallint` | Integers in range -32,768 to 32,767 |
| | `integer` | Integers in range -2,147,483,648 to 2,147,483,647 |
| | `bigint` | Integers beyond integer range |
| | `real` | Floating-point numbers with up to 6 decimal digits |
| | `double precision` | Floating-point numbers with more than 6 decimal digits |
| **String** | `varchar(n)` | Strings with max length ≤ 255 chars (n = max_length * 1.5) |
| | `text` | Strings with max length > 255 chars |
| **Boolean** | `boolean` | Values like `true/false`, `yes/no`, `1/0`, `t/f`, `on/off` |
| **Date/Time** | `date` | Date values (no time component) |
| | `timestamp` | Date + time values |
| | `timestamp with time zone` | Date + time with timezone info |
| **Other** | `uuid` | UUID format (`xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`) |
| | `jsonb` | Valid JSON objects or arrays |

---

## Type Detection Algorithm

Detection follows a **priority order** (most specific type first):

```
UUID > Boolean > JSONB > Timestamp(tz) > Timestamp > Date > Integer > Float > Text
```

**For each column:**

1. Filter out null/empty values (`null`, `""`, `NA`, `N/A`, `NaN`, `None`)
2. Sample rows if column has more than 10,000 non-null values
3. Score each PostgreSQL type by % of values that match
4. Select the most specific type with score >= threshold (default 90%)
5. If no type meets threshold, fall back to `text`/`varchar`
6. **Refine numeric types** based on value ranges:
   - `-32768` to `32767` → `smallint`
   - `-2147483648` to `2147483647` → `integer`
   - Beyond → `bigint`
7. **Refine string types** based on max length:
   - max_length ≤ 255 → `varchar(n)` where n = max_length * 1.5
   - max_length > 255 → `text`

---

## Auto-Fix (Type Casting) Rules

When `auto_fix: true` (default), the converter attempts these fixes per type:

| Target Type | Fix Attempts |
|-------------|-------------|
| **Integer** | Strip whitespace → Remove commas (`"1,000"` → `1000`) → Parse int |
| **Float** | Strip whitespace → Remove commas → Parse float |
| **Boolean** | Normalize: `"yes"/"y"/"1"/"t"/"on"` → `true`; `"no"/"n"/"0"/"f"/"off"` → `false` |
| **Date** | Try 25+ format patterns (DD/MM/YYYY, YYYY-MM-DD, ISO 8601, etc.) |
| **Timestamp** | Same date formats + time components |
| **UUID** | Strip whitespace → Add hyphens if 32-char hex string |
| **Text** | Convert to string (always succeeds) |

If auto-fix succeeds, the corrected value replaces the original in the response.
If auto-fix fails, the value is added to the `errors` list.

---

## Validation Error Format

Each error in the `errors` array contains:

```json
{
  "row": 5,                              // 1-indexed row number
  "column": "age",                       // Column name
  "value": "N/A",                        // The invalid value found
  "expected_type": "integer",            // The detected PostgreSQL type
  "message": "Cannot convert 'N/A' to integer",  // Human-readable message
  "fixable": false                       // Whether auto-fix was attempted
}
```

---

## Example Usage

### Upload a CSV file

```bash
curl -X POST http://localhost:5091/api/v1/detect-types \
  -F "file=@data.csv"
```

### Upload an Excel file with custom threshold

```bash
curl -X POST http://localhost:5091/api/v1/detect-types \
  -F "file=@data.xlsx" \
  -F 'config={"type_match_threshold": 0.80, "auto_fix": true}'
```

### Upload without returning all values (faster for large files)

```bash
curl -X POST http://localhost:5091/api/v1/detect-types \
  -F "file=@large_data.csv" \
  -F 'config={"return_values": false}'
```

### Using Python requests

```python
import requests

url = "http://localhost:5091/api/v1/detect-types"

with open("data.csv", "rb") as f:
    response = requests.post(
        url,
        files={"file": ("data.csv", f, "text/csv")},
        data={"config": '{"type_match_threshold": 0.90, "auto_fix": true}'},
    )

result = response.json()

# Print detected types
for col in result["response"]["columns"]:
    print(f"{col['name']}: {col['postgres_type']} (nullable={col['nullable']})")

# Print errors
for err in result["response"]["errors"]:
    print(f"Row {err['row']}, Column '{err['column']}': {err['message']}")
```

---

## Running Tests

```bash
cd postgresql-type-detector

# Run all 20 tests
python3 -m pytest tests/ -v

# Run specific test file
python3 -m pytest tests/test_type_detector.py -v
python3 -m pytest tests/test_type_validator.py -v
python3 -m pytest tests/test_file_reader.py -v
```

**Test coverage:**

| Test File | Tests | Covers |
|-----------|-------|--------|
| `test_type_detector.py` | 11 | Integer, bigint, float, text, boolean, date, UUID, null, mixed types, nullable |
| `test_type_validator.py` | 5 | Valid data, auto-fix commas, unfixable errors, null handling, max errors limit |
| `test_file_reader.py` | 4 | CSV reading, unsupported file type, empty file, string dtype enforcement |

---

## Docker

### Build and run

```bash
docker-compose up --build
```

### Or build manually

```bash
docker build -t pg-type-detector .
docker run -p 5091:8000 pg-type-detector
```

To change the port inside the container, set the CMD in the Dockerfile or use:

```bash
docker run -p 5091:8000 -e PORT=8000 pg-type-detector
```

---

## Environment Variables

All settings can be overridden via environment variables or a `.env` file. See `.env.example`:

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | `PostgreSQL Type Detector` | Application name |
| `VERSION` | `1.0.0` | API version |
| `MAX_UPLOAD_SIZE_MB` | `100` | Maximum file upload size in MB |
| `DEFAULT_TYPE_MATCH_THRESHOLD` | `0.90` | Default detection threshold |
| `DEFAULT_NULL_THRESHOLD` | `0.50` | Default null threshold |
| `DEFAULT_SAMPLE_SIZE` | `10000` | Rows to sample for large files |
| `DEFAULT_CHUNK_SIZE` | `10000` | Chunk size for streaming CSV reads |
| `MAX_ERRORS` | `1000` | Max validation errors to collect |

---

## File Size Limits

- **Maximum upload**: 100 MB (configurable via `MAX_UPLOAD_SIZE_MB`)
- **Allowed file types**: `.csv`, `.xlsx`, `.xls`
- **Large file handling**: For CSV files, chunked reading is supported. For type detection, rows are sampled (default 10,000) when the file exceeds the sample size.

---

## Tech Stack

| Library | Version | Purpose |
|---------|---------|---------|
| FastAPI | 0.109.0 | REST API framework |
| Uvicorn | 0.27.0 | ASGI server |
| Pandas | 2.2.0 | CSV/Excel reading and data manipulation |
| Openpyxl | 3.1.2 | Excel (.xlsx) file support |
| Pydantic | 2.5.3 | Request/response validation |
| Pydantic-Settings | 2.1.0 | Environment-based configuration |
| Chardet | 5.2.0 | Auto-detect file encoding |
| python-dateutil | 2.8.2 | Date parsing utilities |
| psycopg2-binary | 2.9.9 | PostgreSQL adapter (for future DB integration) |
| Pytest | 8.0.0 | Testing framework |
