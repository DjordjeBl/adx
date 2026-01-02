# Contributing to ADX to SQL Translator

Thank you for your interest in contributing to the ADX to SQL Translator project!

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/adx-sql-translator.git`
3. Create a virtual environment: `python3 -m venv venv`
4. Activate the virtual environment: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
5. Install in development mode: `pip install -e ".[dev]"`

## Development Workflow

1. Create a new branch for your feature: `git checkout -b feature/your-feature-name`
2. Make your changes
3. Write or update tests
4. Run tests: `pytest tests/ -v`
5. Check code quality: `pytest --cov=adx_sql_translator tests/`
6. Commit your changes: `git commit -am "Add feature: description"`
7. Push to your fork: `git push origin feature/your-feature-name`
8. Create a Pull Request

## Code Style

- Follow PEP 8 style guidelines
- Use type hints where possible
- Write docstrings for all public functions and classes
- Keep functions focused and small

## Testing

- Write tests for all new features
- Ensure all tests pass before submitting a PR
- Aim for good test coverage

## Reporting Issues

When reporting issues, please include:
- Description of the problem
- Steps to reproduce
- Expected behavior
- Actual behavior
- KQL query that causes the issue (if applicable)
- Python version and OS

## Feature Requests

Feature requests are welcome! Please describe:
- The KQL feature you'd like to see supported
- Use case or example
- Expected SQL output

## Questions?

Feel free to open an issue for questions or discussions.

