# Project Structure

```
adx_sql_py/
├── adx_sql_translator/          # Main package
│   ├── __init__.py              # Package initialization and public API
│   ├── ast.py                   # Abstract Syntax Tree definitions
│   ├── parser.py                # KQL parser (SimpleKQLParser)
│   ├── translator.py            # SQL generator (SQLTranslator)
│   ├── exceptions.py            # Custom exceptions
│   └── cli.py                   # Command-line interface
│
├── tests/                       # Test suite
│   ├── __init__.py
│   ├── test_parser.py           # Parser tests
│   ├── test_translator.py       # Translator tests
│   └── test_integration.py      # Integration tests
│
├── examples/                     # Example KQL queries
│   └── basic_queries.kql
│
├── setup.py                     # Package setup and installation
├── requirements.txt             # Python dependencies
├── pytest.ini                  # Pytest configuration
├── Makefile                     # Build and test commands
│
├── README.md                    # Main documentation
├── QUICKSTART.md               # Quick start guide
├── CONTRIBUTING.md             # Contribution guidelines
├── CHANGELOG.md                # Version history
├── LICENSE                     # MIT License
├── PROJECT_STRUCTURE.md        # This file
│
└── test_basic.py               # Quick verification script
```

## Core Components

### 1. Parser (`parser.py`)
- **SimpleKQLParser**: Regex-based parser for KQL queries
- Parses KQL into AST (Abstract Syntax Tree)
- Supports common KQL operators and expressions
- Handles comments and whitespace normalization

### 2. AST (`ast.py`)
- Defines data structures for parsed KQL queries
- Includes: KQLQuery, ProjectClause, WhereClause, SummarizeClause, etc.
- Expression types: LiteralExpression, ColumnExpression, BinaryExpression, FunctionCall

### 3. Translator (`translator.py`)
- **SQLTranslator**: Converts AST to SQL queries
- Supports multiple SQL dialects (standard, PostgreSQL, MySQL, MSSQL)
- Function name mappings (KQL → SQL)
- Handles all major SQL clause generation

### 4. CLI (`cli.py`)
- Command-line interface using Click
- Supports file input, stdin, and interactive mode
- Configurable SQL dialect
- Verbose/quiet logging options

### 5. Exceptions (`exceptions.py`)
- Custom exception hierarchy
- KQLParseError: Parsing failures
- TranslationError: Translation failures
- UnsupportedKQLFeatureError: Unsupported features

## Features Supported

### KQL Operators
- ✅ `project` → `SELECT`
- ✅ `where` → `WHERE`
- ✅ `summarize` → `GROUP BY` with aggregations
- ✅ `extend` → computed columns
- ✅ `join` → `JOIN` (various types)
- ✅ `sort` / `order by` → `ORDER BY`
- ✅ `take` / `limit` → `LIMIT` / `TOP`
- ✅ `distinct` → `DISTINCT`

### SQL Dialects
- ✅ Standard SQL
- ✅ PostgreSQL
- ✅ MySQL
- ✅ Microsoft SQL Server

### Functions
- ✅ COUNT, SUM, AVG, MIN, MAX
- ✅ STDDEV, VARIANCE
- ✅ Type conversion functions (approximate)

## Testing

- Unit tests for parser
- Unit tests for translator
- Integration tests for end-to-end translation
- Test coverage reporting

## Usage Patterns

1. **CLI**: `adx2sql translate query.kql`
2. **Python API**: `translate_kql_to_sql(kql_query)`
3. **Interactive**: `adx2sql interactive`

## Dependencies

- `pyparsing`: Advanced parsing (for future enhancements)
- `click`: CLI framework
- `pytest`: Testing framework
- `typing-extensions`: Type hints support

