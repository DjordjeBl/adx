"""
Query caching for improved performance on repeated queries.
"""

import hashlib
import json
from functools import lru_cache
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class QueryCache:
    """Cache for translated queries."""
    
    def __init__(self, max_size: int = 10000, enable: bool = True):
        """
        Initialize query cache.
        
        Args:
            max_size: Maximum number of queries to cache
            enable: Whether caching is enabled
        """
        self.max_size = max_size
        self.enabled = enable
        self._cache: Dict[str, str] = {}
        self._hits = 0
        self._misses = 0
    
    def _make_key(self, kql_query: str, dialect: str) -> str:
        """Create cache key from query and dialect."""
        key_data = f"{kql_query}|{dialect}"
        return hashlib.md5(key_data.encode('utf-8')).hexdigest()
    
    def get(self, kql_query: str, dialect: str) -> Optional[str]:
        """
        Get cached SQL query.
        
        Args:
            kql_query: The KQL query
            dialect: SQL dialect
            
        Returns:
            Cached SQL query or None if not found
        """
        if not self.enabled:
            return None
        
        key = self._make_key(kql_query, dialect)
        result = self._cache.get(key)
        
        if result:
            self._hits += 1
            logger.debug(f"Cache hit for query: {kql_query[:50]}...")
            return result
        
        self._misses += 1
        return None
    
    def set(self, kql_query: str, dialect: str, sql_query: str):
        """
        Cache a translated query.
        
        Args:
            kql_query: The KQL query
            dialect: SQL dialect
            sql_query: The translated SQL query
        """
        if not self.enabled:
            return
        
        key = self._make_key(kql_query, dialect)
        
        # Evict oldest if cache is full
        if len(self._cache) >= self.max_size:
            # Remove first item (FIFO)
            first_key = next(iter(self._cache))
            del self._cache[first_key]
        
        self._cache[key] = sql_query
        logger.debug(f"Cached query: {kql_query[:50]}...")
    
    def clear(self):
        """Clear the cache."""
        self._cache.clear()
        self._hits = 0
        self._misses = 0
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        total = self._hits + self._misses
        hit_rate = (self._hits / total * 100) if total > 0 else 0
        
        return {
            'enabled': self.enabled,
            'size': len(self._cache),
            'max_size': self.max_size,
            'hits': self._hits,
            'misses': self._misses,
            'hit_rate': hit_rate,
            'total_queries': total
        }
    
    def save(self, filepath: str):
        """Save cache to file."""
        with open(filepath, 'w') as f:
            json.dump(self._cache, f)
        logger.info(f"Cache saved to {filepath}")
    
    def load(self, filepath: str):
        """Load cache from file."""
        try:
            with open(filepath, 'r') as f:
                self._cache = json.load(f)
            logger.info(f"Cache loaded from {filepath} ({len(self._cache)} entries)")
        except FileNotFoundError:
            logger.warning(f"Cache file not found: {filepath}")
        except Exception as e:
            logger.error(f"Error loading cache: {e}")


# Global cache instance
_global_cache: Optional[QueryCache] = None


def get_cache(max_size: int = 10000, enable: bool = True) -> QueryCache:
    """Get or create global cache instance."""
    global _global_cache
    if _global_cache is None:
        _global_cache = QueryCache(max_size=max_size, enable=enable)
    return _global_cache


def clear_cache():
    """Clear the global cache."""
    global _global_cache
    if _global_cache:
        _global_cache.clear()

