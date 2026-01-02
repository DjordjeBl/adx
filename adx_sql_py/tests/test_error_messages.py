"""Tests for improved error messages."""

import pytest
from adx_sql_translator.parser import SimpleKQLParser
from adx_sql_translator.exceptions import KQLParseError


class TestErrorMessages:
    """Test cases for error message quality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.parser = SimpleKQLParser()
    
    def test_empty_query_error(self):
        """Test error message for empty query."""
        with pytest.raises(KQLParseError) as exc_info:
            self.parser.parse("")
        
        error = exc_info.value
        assert "empty" in str(error).lower() or "missing" in str(error).lower()
    
    def test_missing_table_name_error(self):
        """Test error message for missing table name."""
        with pytest.raises(KQLParseError) as exc_info:
            self.parser.parse("| project col1")
        
        error = exc_info.value
        assert "table" in str(error).lower() or "missing" in str(error).lower()
    
    def test_invalid_table_name_error(self):
        """Test error message for invalid table name."""
        with pytest.raises(KQLParseError) as exc_info:
            self.parser.parse("123Table | project col1")
        
        error = exc_info.value
        assert "table" in str(error).lower() or "invalid" in str(error).lower()
    
    def test_empty_project_error(self):
        """Test error message for empty project clause."""
        with pytest.raises(KQLParseError) as exc_info:
            self.parser.parse("TableName | project")
        
        error = exc_info.value
        assert "project" in str(error).lower()
        assert hasattr(error, 'clause')
    
    def test_empty_where_error(self):
        """Test error message for empty where clause."""
        with pytest.raises(KQLParseError) as exc_info:
            self.parser.parse("TableName | where")
        
        error = exc_info.value
        assert "where" in str(error).lower()
    
    def test_invalid_take_error(self):
        """Test error message for invalid take clause."""
        with pytest.raises(KQLParseError) as exc_info:
            self.parser.parse("TableName | take abc")
        
        error = exc_info.value
        assert "take" in str(error).lower() or "count" in str(error).lower()
        assert "number" in str(error).lower() or "invalid" in str(error).lower()
    
    def test_negative_take_error(self):
        """Test error message for negative take count."""
        with pytest.raises(KQLParseError) as exc_info:
            self.parser.parse("TableName | take -1")
        
        error = exc_info.value
        assert "negative" in str(error).lower() or "non-negative" in str(error).lower()
    
    def test_unknown_clause_error(self):
        """Test error message for unknown clause."""
        with pytest.raises(KQLParseError) as exc_info:
            self.parser.parse("TableName | unknown_clause col1")
        
        error = exc_info.value
        assert "unknown" in str(error).lower() or "clause" in str(error).lower()
        assert hasattr(error, 'clause')

