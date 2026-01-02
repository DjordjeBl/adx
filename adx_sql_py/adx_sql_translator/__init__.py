"""
ADX to SQL Translator - A production-ready tool for translating KQL queries to SQL.
"""

from adx_sql_translator.translator import translate_kql_to_sql
from adx_sql_translator.batch import BatchProcessor, process_batch
from adx_sql_translator.exceptions import (
    KQLParseError,
    TranslationError,
    UnsupportedKQLFeatureError,
)

__version__ = "1.0.0"
__all__ = [
    "translate_kql_to_sql",
    "BatchProcessor",
    "process_batch",
    "KQLParseError",
    "TranslationError",
    "UnsupportedKQLFeatureError",
]
