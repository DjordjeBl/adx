"""Tests for input validation and security."""

import pytest
from adx_sql_translator.validator import QueryValidator, SQLValidator


class TestQueryValidator:
    """Test cases for QueryValidator."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = QueryValidator()
    
    def test_validate_empty_query(self):
        """Test validation of empty query."""
        is_valid, error = self.validator.validate("")
        assert not is_valid
        assert "empty" in error.lower()
    
    def test_validate_valid_query(self):
        """Test validation of valid query."""
        is_valid, error = self.validator.validate("TableName | project col1")
        assert is_valid
        assert error is None
    
    def test_validate_query_too_long(self):
        """Test validation of query that's too long."""
        long_query = "TableName | project " + "x" * (QueryValidator.MAX_QUERY_LENGTH + 1)
        is_valid, error = self.validator.validate(long_query)
        assert not is_valid
        assert "length" in error.lower()
    
    def test_validate_too_many_clauses(self):
        """Test validation of query with too many clauses."""
        many_clauses = "TableName" + " | project col1" * (QueryValidator.MAX_CLAUSES + 1)
        is_valid, error = self.validator.validate(many_clauses)
        assert not is_valid
        assert "clauses" in error.lower()
    
    def test_validate_null_bytes(self):
        """Test validation of query with null bytes."""
        is_valid, error = self.validator.validate("TableName\x00 | project col1")
        assert not is_valid
        assert "null" in error.lower()


class TestSQLValidator:
    """Test cases for SQLValidator."""
    
    def test_validate_empty_sql(self):
        """Test validation of empty SQL."""
        is_valid, error = SQLValidator.validate("")
        assert not is_valid
        assert "empty" in error.lower()
    
    def test_validate_valid_sql(self):
        """Test validation of valid SQL."""
        is_valid, error = SQLValidator.validate("SELECT col1 FROM TableName")
        assert is_valid
        assert error is None
    
    def test_validate_sql_not_select(self):
        """Test validation of SQL that doesn't start with SELECT."""
        is_valid, error = SQLValidator.validate("INSERT INTO TableName VALUES (1)")
        assert not is_valid
        assert "SELECT" in error
    
    def test_sanitize_identifier(self):
        """Test identifier sanitization."""
        # Reserved word should be quoted
        assert SQLValidator.sanitize_identifier("select") == '"select"'
        
        # Normal identifier should not be quoted
        assert SQLValidator.sanitize_identifier("col1") == "col1"
        
        # Identifier with special chars should be quoted
        assert SQLValidator.sanitize_identifier("col-1") == '"col-1"'
        
        # Already quoted should be handled
        assert '"col1"' in SQLValidator.sanitize_identifier('"col1"')

