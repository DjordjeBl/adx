"""
Custom exceptions for the ADX to SQL translator.
"""


class KQLParseError(Exception):
    """Raised when a KQL query cannot be parsed."""

    def __init__(self, message: str, position: int = None, line: int = None, column: int = None, 
                 context: str = None, clause: str = None):
        super().__init__(message)
        self.position = position
        self.line = line
        self.column = column
        self.context = context
        self.clause = clause
        self.message = message

    def __str__(self):
        parts = [self.message]
        
        if self.clause:
            parts.append(f"in clause: {self.clause}")
        
        if self.line is not None:
            parts.append(f"at line {self.line + 1}")
            if self.column is not None:
                parts.append(f"column {self.column + 1}")
        elif self.position is not None:
            parts.append(f"at position {self.position}")
        
        if self.context:
            parts.append(f"near: {self.context[:50]}")
        
        return " | ".join(parts)


class TranslationError(Exception):
    """Raised when a KQL query cannot be translated to SQL."""

    def __init__(self, message: str, kql_operator: str = None):
        super().__init__(message)
        self.kql_operator = kql_operator
        self.message = message

    def __str__(self):
        if self.kql_operator:
            return f"{self.message} (KQL operator: {self.kql_operator})"
        return self.message


class UnsupportedKQLFeatureError(TranslationError):
    """Raised when a KQL feature is not yet supported."""

    pass

