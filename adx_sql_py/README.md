# ADX to SQL Translator

A production-ready tool for translating Azure Data Explorer (KQL/Kusto Query Language) queries to SQL.

## Features

- **Comprehensive KQL Support**: Translates common KQL operators including:
  - `project` → `SELECT`
  - `where` → `WHERE`
  - `summarize` → `GROUP BY`
  - `join` → `JOIN`
  - `extend` → computed columns
  - `sort` / `order by` → `ORDER BY`
  - `take` / `limit` → `LIMIT`
  - `distinct` → `DISTINCT`
  - `count` → `COUNT`
  - And more...

- **Production Ready**: Includes error handling, logging, validation, and comprehensive testing
- **CLI Interface**: Easy-to-use command-line tool
- **Python API**: Can be used as a library in your Python projects

## Installation

```bash
pip install -e .
```

## Usage

### Command Line

```bash
# Translate a KQL query from a file
adx2sql translate query.kql

# Translate a KQL query from stdin
echo "TableName | project col1, col2 | where col1 > 100" | adx2sql translate -

# Translate and save to file
adx2sql translate query.kql -o output.sql

# Interactive mode
adx2sql interactive
```

### Python API

```python
from adx_sql_translator import translate_kql_to_sql

kql_query = "TableName | project col1, col2 | where col1 > 100"
sql_query = translate_kql_to_sql(kql_query)
print(sql_query)
```

## Examples

### Basic Query
**KQL:**
```kql
TableName
| project col1, col2
| where col1 > 100
| take 10
```

**SQL:**
```sql
SELECT col1, col2
FROM TableName
WHERE col1 > 100
LIMIT 10
```

### Aggregation
**KQL:**
```kql
TableName
| summarize count() by col1
| sort by col1 desc
```

**SQL:**
```sql
SELECT col1, COUNT(*) AS count
FROM TableName
GROUP BY col1
ORDER BY col1 DESC
```

### Join
**KQL:**
```kql
Table1
| join kind=inner (Table2) on $left.key == $right.key
| project col1, col2
```

**SQL:**
```sql
SELECT t1.col1, t1.col2
FROM Table1 AS t1
INNER JOIN Table2 AS t2 ON t1.key = t2.key
```

## Project Structure

```
adx_sql_py/
├── adx_sql_translator/
│   ├── __init__.py
│   ├── parser.py          # KQL parser
│   ├── translator.py      # SQL generator
│   ├── ast.py            # Abstract Syntax Tree definitions
│   ├── exceptions.py     # Custom exceptions
│   └── cli.py            # CLI interface
├── tests/
│   ├── __init__.py
│   ├── test_parser.py
│   ├── test_translator.py
│   └── test_integration.py
├── setup.py
├── requirements.txt
└── README.md
```

## Development

```bash
# Install in development mode
pip install -e .

# Run tests
pytest tests/

# Run with coverage
pytest --cov=adx_sql_translator tests/
```

## License

MIT License

