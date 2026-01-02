"""
Diagnostics and debugging utilities for the ADX to SQL translator.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class TranslationDiagnostics:
    """Collects diagnostics information during translation."""
    
    def __init__(self):
        """Initialize diagnostics collector."""
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.stats: Dict[str, Any] = {
            'query_length': 0,
            'clause_count': 0,
            'parse_time_ms': 0,
            'translate_time_ms': 0,
            'total_time_ms': 0,
            'clauses': [],
            'warnings': [],
            'errors': [],
        }
    
    def start(self):
        """Start timing."""
        self.start_time = datetime.now()
    
    def end(self):
        """End timing."""
        self.end_time = datetime.now()
        if self.start_time:
            delta = self.end_time - self.start_time
            self.stats['total_time_ms'] = delta.total_seconds() * 1000
    
    def record_parse_time(self, time_ms: float):
        """Record parsing time."""
        self.stats['parse_time_ms'] = time_ms
    
    def record_translate_time(self, time_ms: float):
        """Record translation time."""
        self.stats['translate_time_ms'] = time_ms
    
    def record_query_info(self, query_length: int, clause_count: int):
        """Record query information."""
        self.stats['query_length'] = query_length
        self.stats['clause_count'] = clause_count
    
    def record_clause(self, clause_type: str, clause_info: Dict[str, Any] = None):
        """Record a clause that was processed."""
        self.stats['clauses'].append({
            'type': clause_type,
            'info': clause_info or {}
        })
    
    def add_warning(self, warning: str):
        """Add a warning."""
        self.stats['warnings'].append(warning)
        logger.warning(warning)
    
    def add_error(self, error: str):
        """Add an error."""
        self.stats['errors'].append(error)
        logger.error(error)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of diagnostics."""
        return {
            'timing': {
                'parse_ms': self.stats['parse_time_ms'],
                'translate_ms': self.stats['translate_time_ms'],
                'total_ms': self.stats['total_time_ms'],
            },
            'query': {
                'length': self.stats['query_length'],
                'clause_count': self.stats['clause_count'],
                'clauses': [c['type'] for c in self.stats['clauses']],
            },
            'issues': {
                'warnings': len(self.stats['warnings']),
                'errors': len(self.stats['errors']),
            }
        }
    
    def log_summary(self, level: int = logging.INFO):
        """Log a summary of diagnostics."""
        summary = self.get_summary()
        logger.log(level, f"Translation diagnostics: {summary}")
        
        if self.stats['warnings']:
            for warning in self.stats['warnings']:
                logger.warning(f"  Warning: {warning}")
        
        if self.stats['errors']:
            for error in self.stats['errors']:
                logger.error(f"  Error: {error}")


def format_error_message(error: Exception, query: str = None) -> str:
    """
    Format an error message with context.
    
    Args:
        error: The exception that occurred
        query: The original query (optional)
        
    Returns:
        Formatted error message
    """
    message_parts = [str(error)]
    
    if hasattr(error, 'clause'):
        message_parts.append(f"Clause: {error.clause}")
    
    if hasattr(error, 'context') and error.context:
        message_parts.append(f"Context: {error.context[:100]}")
    
    if query and hasattr(error, 'position') and error.position is not None:
        # Try to show the problematic part of the query
        pos = error.position
        start = max(0, pos - 20)
        end = min(len(query), pos + 20)
        snippet = query[start:end]
        message_parts.append(f"Query snippet: ...{snippet}...")
    
    return " | ".join(message_parts)

