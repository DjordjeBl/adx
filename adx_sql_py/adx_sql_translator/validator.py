"""
Input validation and security utilities for the ADX to SQL translator.
"""

import re
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class QueryValidator:
    """Validates KQL queries for security and correctness."""
    
    # Maximum query length (1MB)
    MAX_QUERY_LENGTH = 1024 * 1024
    
    # Maximum number of clauses
    MAX_CLAUSES = 100
    
    # Potentially dangerous patterns
    DANGEROUS_PATTERNS = [
        r';\s*(drop|delete|truncate|alter|create|grant|revoke)',
        r'union\s+all\s+select',
        r'exec\s*\(',
        r'xp_\w+',
        r'sp_\w+',
    ]
    
    def __init__(self, max_length: int = MAX_QUERY_LENGTH, max_clauses: int = MAX_CLAUSES):
        """
        Initialize the validator.
        
        Args:
            max_length: Maximum allowed query length
            max_clauses: Maximum allowed number of clauses
        """
        self.max_length = max_length
        self.max_clauses = max_clauses
    
    def validate(self, kql_query: str) -> Tuple[bool, Optional[str]]:
        """
        Validate a KQL query.
        
        Args:
            kql_query: The KQL query to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check if query is empty
        if not kql_query or not kql_query.strip():
            return False, "Query cannot be empty"
        
        # Check query length
        if len(kql_query) > self.max_length:
            return False, f"Query exceeds maximum length of {self.max_length} characters"
        
        # Check for dangerous patterns
        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, kql_query, re.IGNORECASE):
                logger.warning(f"Potentially dangerous pattern detected: {pattern}")
                # Don't block, but log warning
        
        # Check clause count (rough estimate)
        clause_count = kql_query.count('|')
        if clause_count > self.max_clauses:
            return False, f"Query exceeds maximum number of clauses ({self.max_clauses})"
        
        # Check for null bytes
        if '\x00' in kql_query:
            return False, "Query contains null bytes"
        
        # Check for extremely long lines (potential DoS)
        max_line_length = 10000
        for line in kql_query.split('\n'):
            if len(line) > max_line_length:
                return False, f"Query contains line longer than {max_line_length} characters"
        
        return True, None


class SQLValidator:
    """Validates generated SQL for safety."""
    
    DANGEROUS_SQL_PATTERNS = [
        r';\s*(drop|delete|truncate|alter|create|grant|revoke)',
        r'union\s+all\s+select.*from.*information_schema',
        r'exec\s*\(',
    ]
    
    @staticmethod
    def validate(sql_query: str) -> Tuple[bool, Optional[str]]:
        """
        Validate generated SQL query.
        
        Args:
            sql_query: The SQL query to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not sql_query or not sql_query.strip():
            return False, "Generated SQL query is empty"
        
        # Check for dangerous patterns
        for pattern in SQLValidator.DANGEROUS_SQL_PATTERNS:
            if re.search(pattern, sql_query, re.IGNORECASE):
                logger.warning(f"Potentially dangerous SQL pattern detected: {pattern}")
                # Log but don't block - these might be legitimate
        
        # Basic SQL structure check
        sql_upper = sql_query.upper().strip()
        if not sql_upper.startswith('SELECT'):
            return False, "Generated SQL does not start with SELECT"
        
        return True, None
    
    @staticmethod
    def sanitize_identifier(identifier: str) -> str:
        """
        Sanitize a SQL identifier by quoting if necessary.
        
        Args:
            identifier: The identifier to sanitize
            
        Returns:
            Sanitized identifier
        """
        # SQL reserved words that should be quoted
        sql_reserved_words = {
            'select', 'from', 'where', 'group', 'order', 'by', 'having',
            'join', 'inner', 'left', 'right', 'full', 'outer', 'on',
            'as', 'and', 'or', 'not', 'null', 'is', 'in', 'like',
            'between', 'exists', 'case', 'when', 'then', 'else', 'end',
            'union', 'intersect', 'except', 'distinct', 'all', 'limit',
            'offset', 'top', 'insert', 'update', 'delete', 'create',
            'drop', 'alter', 'table', 'index', 'view', 'database',
            'schema', 'user', 'role', 'grant', 'revoke', 'commit',
            'rollback', 'transaction', 'begin', 'end'
        }
        
        # Remove any quotes if already quoted
        identifier = identifier.strip('"`[]')
        
        # Quote if it's a reserved word or contains special characters
        if (identifier.lower() in sql_reserved_words or
            not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', identifier)):
            return f'"{identifier}"'
        
        return identifier

