"""Tests for SQL translator."""

import pytest
from adx_sql_translator.translator import translate_kql_to_sql, SQLTranslator
from adx_sql_translator.parser import SimpleKQLParser
from adx_sql_translator.exceptions import TranslationError


class TestSQLTranslator:
    """Test cases for SQLTranslator."""
    
    def test_translate_simple_query(self):
        """Test translating a simple query."""
        kql = "TableName | project col1, col2"
        sql = translate_kql_to_sql(kql)
        assert "SELECT" in sql
        assert "col1" in sql
        assert "col2" in sql
        assert "FROM TableName" in sql
    
    def test_translate_with_where(self):
        """Test translating query with where clause."""
        kql = "TableName | where col1 > 100"
        sql = translate_kql_to_sql(kql)
        assert "WHERE" in sql
        assert "col1" in sql
        assert "100" in sql
    
    def test_translate_with_take(self):
        """Test translating query with take/limit."""
        kql = "TableName | take 10"
        sql = translate_kql_to_sql(kql)
        assert "LIMIT" in sql or "TOP" in sql
        assert "10" in sql
    
    def test_translate_with_summarize(self):
        """Test translating query with summarize."""
        kql = "TableName | summarize count() by col1"
        sql = translate_kql_to_sql(kql)
        assert "COUNT" in sql
        assert "GROUP BY" in sql
        assert "col1" in sql
    
    def test_translate_with_sort(self):
        """Test translating query with sort."""
        kql = "TableName | sort by col1 desc"
        sql = translate_kql_to_sql(kql)
        assert "ORDER BY" in sql
        assert "DESC" in sql
    
    def test_translate_complex_query(self):
        """Test translating a complex query."""
        kql = "TableName | project col1, col2 | where col1 > 100 | sort by col1 desc | take 10"
        sql = translate_kql_to_sql(kql)
        assert "SELECT" in sql
        assert "WHERE" in sql
        assert "ORDER BY" in sql
        assert "LIMIT" in sql or "TOP" in sql
    
    def test_translate_distinct(self):
        """Test translating query with distinct."""
        kql = "TableName | distinct col1, col2"
        sql = translate_kql_to_sql(kql)
        assert "DISTINCT" in sql
    
    def test_translate_mssql_dialect(self):
        """Test translating with MSSQL dialect."""
        kql = "TableName | take 10"
        sql = translate_kql_to_sql(kql, dialect="mssql")
        assert "TOP" in sql
    
    def test_translate_function_calls(self):
        """Test translating function calls."""
        kql = "TableName | summarize count(), sum(col1) by col2"
        sql = translate_kql_to_sql(kql)
        assert "COUNT" in sql
        assert "SUM" in sql

