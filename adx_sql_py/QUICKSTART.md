# Quick Start Guide

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd adx_sql_py

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install the package
pip install -e .
```

## Basic Usage

### Command Line

```bash
# Translate a KQL query from a file
adx2sql translate query.kql

# Translate from stdin
echo "TableName | project col1, col2 | where col1 > 100" | adx2sql translate -

# Save output to file
adx2sql translate query.kql -o output.sql

# Interactive mode
adx2sql interactive

# Specify SQL dialect
adx2sql translate query.kql --dialect postgresql
```

### Python API

```python
from adx_sql_translator import translate_kql_to_sql

# Basic translation
kql = "TableName | project col1, col2 | where col1 > 100"
sql = translate_kql_to_sql(kql)
print(sql)

# With dialect
sql = translate_kql_to_sql(kql, dialect="postgresql")
```

## Examples

### Example 1: Simple Select
```kql
TableName
| project col1, col2
```
**Output:**
```sql
SELECT col1, col2 FROM TableName
```

### Example 2: With Filtering
```kql
TableName
| project col1, col2
| where col1 > 100
| take 10
```
**Output:**
```sql
SELECT col1, col2 FROM TableName WHERE (col1 > 100) LIMIT 10
```

### Example 3: Aggregation
```kql
TableName
| summarize count() by col1
| sort by col1 desc
```
**Output:**
```sql
SELECT col1, COUNT(*) FROM TableName GROUP BY col1 ORDER BY col1 DESC
```

### Example 4: Computed Columns
```kql
TableName
| extend total = col1 + col2
| project total
```
**Output:**
```sql
SELECT (col1 + col2) AS total FROM TableName
```

## Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest --cov=adx_sql_translator tests/

# Run specific test file
pytest tests/test_translator.py
```

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
make test

# Run tests with coverage
make test-cov

# Clean build artifacts
make clean
```

## Getting Help

- Check the [README.md](README.md) for detailed documentation
- See [examples/](examples/) for more query examples
- Report issues on GitHub
- Check [CHANGELOG.md](CHANGELOG.md) for recent changes

