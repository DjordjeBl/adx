"""Tests for KQL parser."""

import pytest
from adx_sql_translator.parser import SimpleKQLParser
from adx_sql_translator.exceptions import KQLParseError
from adx_sql_translator.ast import (
    ProjectClause, WhereClause, TakeClause, SummarizeClause, SortClause
)


class TestSimpleKQLParser:
    """Test cases for SimpleKQLParser."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.parser = SimpleKQLParser()
    
    def test_parse_simple_table(self):
        """Test parsing a simple table reference."""
        query = self.parser.parse("TableName")
        assert query.table_name == "TableName"
        assert query.project is None
    
    def test_parse_project(self):
        """Test parsing project clause."""
        query = self.parser.parse("TableName | project col1, col2")
        assert query.table_name == "TableName"
        assert query.project is not None
        assert len(query.project.columns) == 2
    
    def test_parse_where(self):
        """Test parsing where clause."""
        query = self.parser.parse("TableName | where col1 > 100")
        assert query.where is not None
        assert isinstance(query.where.condition, type(query.where.condition))
    
    def test_parse_take(self):
        """Test parsing take clause."""
        query = self.parser.parse("TableName | take 10")
        assert query.take is not None
        assert query.take.count == 10
    
    def test_parse_summarize(self):
        """Test parsing summarize clause."""
        query = self.parser.parse("TableName | summarize count() by col1")
        assert query.summarize is not None
        assert len(query.summarize.aggregations) > 0
        assert len(query.summarize.group_by_columns) > 0
    
    def test_parse_sort(self):
        """Test parsing sort clause."""
        query = self.parser.parse("TableName | sort by col1 desc")
        assert query.sort is not None
        assert len(query.sort.columns) > 0
    
    def test_parse_multiple_clauses(self):
        """Test parsing multiple clauses."""
        query = self.parser.parse("TableName | project col1, col2 | where col1 > 100 | take 10")
        assert query.project is not None
        assert query.where is not None
        assert query.take is not None
    
    def test_parse_with_comments(self):
        """Test parsing query with comments."""
        query = self.parser.parse("TableName // comment\n| project col1")
        assert query.project is not None
    
    def test_parse_empty_query(self):
        """Test parsing empty query raises error."""
        with pytest.raises(KQLParseError):
            self.parser.parse("")
    
    def test_parse_invalid_take(self):
        """Test parsing invalid take clause."""
        with pytest.raises(KQLParseError):
            self.parser.parse("TableName | take abc")

