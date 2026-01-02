"""
Utility functions for the ADX to SQL translator.
"""

import re
from typing import List, Optional


def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize a table name for SQL.
    
    Args:
        table_name: The table name to sanitize
        
    Returns:
        Sanitized table name
    """
    # Remove any existing quotes
    table_name = table_name.strip('"`[]')
    
    # Check if it's a valid identifier
    if re.match(r'^[a-zA-Z_][a-zA-Z0-9_.]*$', table_name):
        return table_name
    
    # If it contains special characters, quote it
    return f'"{table_name}"'


def split_sql_identifier(identifier: str) -> List[str]:
    """
    Split a qualified SQL identifier (e.g., "schema.table.column").
    
    Args:
        identifier: The identifier to split
        
    Returns:
        List of identifier parts
    """
    # Handle quoted identifiers
    parts = []
    current = ""
    in_quotes = False
    quote_char = None
    
    for char in identifier:
        if char in ['"', '`', '['] and not in_quotes:
            in_quotes = True
            quote_char = char
            current += char
        elif in_quotes:
            current += char
            if (char == '"' and quote_char == '"') or \
               (char == '`' and quote_char == '`') or \
               (char == ']' and quote_char == '['):
                in_quotes = False
                quote_char = None
        elif char == '.':
            if current:
                parts.append(current)
                current = ""
        else:
            current += char
    
    if current:
        parts.append(current)
    
    return parts if parts else [identifier]


def format_sql_query(sql: str, indent: bool = False) -> str:
    """
    Format a SQL query for better readability.
    
    Args:
        sql: The SQL query to format
        indent: Whether to add indentation
        
    Returns:
        Formatted SQL query
    """
    if not indent:
        return sql
    
    # Simple formatting - add line breaks after major keywords
    keywords = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'INNER JOIN', 'LEFT JOIN',
                'RIGHT JOIN', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT']
    
    formatted = sql
    for keyword in keywords:
        # Add line break before keyword (except SELECT)
        if keyword != 'SELECT':
            formatted = formatted.replace(f' {keyword}', f'\n{keyword}')
        else:
            formatted = formatted.replace(keyword, f'{keyword}')
    
    # Add indentation
    lines = formatted.split('\n')
    indented_lines = []
    indent_level = 0
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Decrease indent before certain keywords
        if line.upper().startswith(('FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'LIMIT')):
            indent_level = max(0, indent_level - 1)
        
        indented_lines.append('  ' * indent_level + line)
        
        # Increase indent after certain keywords
        if line.upper().startswith(('SELECT', 'FROM', 'WHERE', 'JOIN', 'GROUP BY', 'ORDER BY')):
            indent_level += 1
    
    return '\n'.join(indented_lines)


def extract_table_names_from_sql(sql: str) -> List[str]:
    """
    Extract table names from a SQL query.
    
    Args:
        sql: The SQL query
        
    Returns:
        List of table names found
    """
    # Simple regex-based extraction
    # This is a basic implementation - a full SQL parser would be better
    table_pattern = r'FROM\s+([a-zA-Z_][a-zA-Z0-9_.]*)'
    tables = re.findall(table_pattern, sql, re.IGNORECASE)
    
    # Also check JOIN clauses
    join_pattern = r'JOIN\s+([a-zA-Z_][a-zA-Z0-9_.]*)'
    tables.extend(re.findall(join_pattern, sql, re.IGNORECASE))
    
    return list(set(tables))  # Remove duplicates


def validate_sql_identifier(identifier: str) -> bool:
    """
    Validate if a string is a valid SQL identifier.
    
    Args:
        identifier: The identifier to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not identifier:
        return False
    
    # Remove quotes if present
    identifier = identifier.strip('"`[]')
    
    # Check if it matches SQL identifier rules
    return bool(re.match(r'^[a-zA-Z_][a-zA-Z0-9_$.]*$', identifier))


def escape_sql_string(value: str) -> str:
    """
    Escape a string value for use in SQL.
    
    Args:
        value: The string value to escape
        
    Returns:
        Escaped string
    """
    # Escape single quotes by doubling them
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def normalize_whitespace(text: str) -> str:
    """
    Normalize whitespace in text.
    
    Args:
        text: The text to normalize
        
    Returns:
        Normalized text
    """
    # Replace multiple spaces with single space
    text = re.sub(r' +', ' ', text)
    # Remove leading/trailing whitespace
    text = text.strip()
    return text

