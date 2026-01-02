# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2025-01-XX

### Added
- Initial release of ADX to SQL Translator
- Support for basic KQL operators:
  - `project` → `SELECT`
  - `where` → `WHERE`
  - `summarize` → `GROUP BY` with aggregations
  - `extend` → computed columns
  - `join` → `JOIN` operations
  - `sort` / `order by` → `ORDER BY`
  - `take` / `limit` → `LIMIT`
  - `distinct` → `DISTINCT`
- Support for multiple SQL dialects (standard, PostgreSQL, MySQL, MSSQL)
- CLI interface with interactive mode
- Python API for programmatic use
- Comprehensive test suite
- Error handling and logging
- Documentation and examples

### Features
- KQL parser using regex-based parsing
- SQL generator with dialect support
- Function name mappings (count, sum, avg, etc.)
- Support for binary expressions and operators
- Support for literals (strings, numbers, booleans, null)
- Column aliasing
- Join type mapping

### Known Limitations
- Some advanced KQL features not yet supported (e.g., `ago()`, `bin()`, time functions)
- Complex nested queries may have limited support
- Some join types are approximated (anti-joins, semi-joins)

