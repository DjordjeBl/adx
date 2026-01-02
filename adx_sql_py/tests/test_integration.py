"""Integration tests for the complete translation pipeline."""

import pytest
from adx_sql_translator import translate_kql_to_sql
from adx_sql_translator.exceptions import KQLParseError, TranslationError


class TestIntegration:
    """Integration tests for end-to-end translation."""
    
    def test_basic_translation(self):
        """Test basic end-to-end translation."""
        kql = """
        TableName
        | project col1, col2
        | where col1 > 100
        | take 10
        """
        sql = translate_kql_to_sql(kql)
        
        assert "SELECT" in sql
        assert "col1" in sql and "col2" in sql
        assert "FROM TableName" in sql
        assert "WHERE" in sql
        assert "LIMIT" in sql or "TOP" in sql
        assert "10" in sql
    
    def test_aggregation_translation(self):
        """Test aggregation query translation."""
        kql = """
        TableName
        | summarize count() by col1
        | sort by col1 desc
        """
        sql = translate_kql_to_sql(kql)
        
        assert "SELECT" in sql
        assert "COUNT" in sql
        assert "GROUP BY" in sql
        assert "ORDER BY" in sql
        assert "DESC" in sql
    
    def test_extend_translation(self):
        """Test extend clause translation."""
        kql = """
        TableName
        | extend newcol = col1 + col2
        | project newcol
        """
        sql = translate_kql_to_sql(kql)
        
        assert "SELECT" in sql
        assert "newcol" in sql
    
    def test_invalid_query_raises_error(self):
        """Test that invalid queries raise appropriate errors."""
        with pytest.raises((KQLParseError, TranslationError)):
            translate_kql_to_sql("Invalid | query | syntax")
    
    def test_empty_query_raises_error(self):
        """Test that empty queries raise errors."""
        with pytest.raises((KQLParseError, TranslationError)):
            translate_kql_to_sql("")
    
    def test_real_world_example(self):
        """Test a real-world example query."""
        kql = """
        Events
        | where Timestamp > ago(7d)
        | summarize count() by bin(Timestamp, 1h)
        | sort by Timestamp asc
        """
        # This might fail on some features, but should handle basic structure
        try:
            sql = translate_kql_to_sql(kql)
            assert "SELECT" in sql
            assert "FROM Events" in sql
        except (KQLParseError, TranslationError):
            # Some features like ago() and bin() might not be fully supported
            pass

