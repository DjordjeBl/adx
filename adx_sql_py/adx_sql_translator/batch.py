"""
Batch processing utilities for translating large numbers of KQL queries.
"""

import logging
import json
import csv
from pathlib import Path
from typing import List, Dict, Optional, Iterator, Tuple
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import time

from adx_sql_translator import translate_kql_to_sql
from adx_sql_translator.exceptions import KQLParseError, TranslationError
from adx_sql_translator.diagnostics import TranslationDiagnostics

logger = logging.getLogger(__name__)


class BatchProcessor:
    """Process large batches of KQL queries efficiently."""
    
    def __init__(self, max_workers: int = 4, use_multiprocessing: bool = False):
        """
        Initialize batch processor.
        
        Args:
            max_workers: Number of parallel workers
            use_multiprocessing: Use multiprocessing instead of threading
        """
        self.max_workers = max_workers
        self.use_multiprocessing = use_multiprocessing
        self.executor_class = ProcessPoolExecutor if use_multiprocessing else ThreadPoolExecutor
    
    def process_file(self, input_file: str, output_file: str, 
                    dialect: str = "standard", 
                    error_file: Optional[str] = None,
                    progress_callback: Optional[callable] = None) -> Dict:
        """
        Process queries from a file.
        
        Args:
            input_file: Path to input file (JSON, CSV, or text file with one query per line)
            output_file: Path to output file
            dialect: SQL dialect to use
            error_file: Optional file to write errors to
            progress_callback: Optional callback function(processed, total, current_query)
            
        Returns:
            Statistics dictionary
        """
        # Read queries
        queries = self._read_queries(input_file)
        
        # Process in batch
        return self.process_queries(
            queries, output_file, dialect, error_file, progress_callback
        )
    
    def process_queries(self, queries: List[Dict], output_file: str,
                      dialect: str = "standard",
                      error_file: Optional[str] = None,
                      progress_callback: Optional[callable] = None) -> Dict:
        """
        Process a list of queries.
        
        Args:
            queries: List of query dictionaries with 'id' and 'kql' keys
            output_file: Path to output file
            dialect: SQL dialect to use
            error_file: Optional file to write errors to
            progress_callback: Optional callback function(processed, total, current_query)
            
        Returns:
            Statistics dictionary
        """
        stats = {
            'total': len(queries),
            'processed': 0,
            'succeeded': 0,
            'failed': 0,
            'errors': [],
            'start_time': datetime.now(),
            'end_time': None,
            'duration_seconds': 0,
            'average_time_ms': 0
        }
        
        results = []
        errors = []
        
        # Process queries
        with self.executor_class(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_query = {
                executor.submit(self._translate_single, q, dialect): q 
                for q in queries
            }
            
            # Process results as they complete
            for future in as_completed(future_to_query):
                query = future_to_query[future]
                stats['processed'] += 1
                
                try:
                    result = future.result()
                    if result['success']:
                        stats['succeeded'] += 1
                        results.append(result)
                    else:
                        stats['failed'] += 1
                        errors.append(result)
                except Exception as e:
                    stats['failed'] += 1
                    error_result = {
                        'id': query.get('id', 'unknown'),
                        'kql': query.get('kql', ''),
                        'success': False,
                        'error': str(e),
                        'error_type': type(e).__name__
                    }
                    errors.append(error_result)
                
                # Progress callback
                if progress_callback:
                    progress_callback(stats['processed'], stats['total'], query)
        
        # Write results
        self._write_results(results, output_file)
        
        # Write errors if requested
        if error_file and errors:
            self._write_errors(errors, error_file)
        
        # Update stats
        stats['end_time'] = datetime.now()
        stats['duration_seconds'] = (stats['end_time'] - stats['start_time']).total_seconds()
        stats['average_time_ms'] = (stats['duration_seconds'] * 1000) / stats['total'] if stats['total'] > 0 else 0
        stats['errors'] = errors
        
        return stats
    
    def _translate_single(self, query: Dict, dialect: str) -> Dict:
        """Translate a single query (used by executor)."""
        query_id = query.get('id', 'unknown')
        kql = query.get('kql', '')
        
        try:
            start_time = time.time()
            diagnostics = TranslationDiagnostics()
            sql = translate_kql_to_sql(kql, dialect=dialect, diagnostics=diagnostics, validate=False)
            duration_ms = (time.time() - start_time) * 1000
            
            return {
                'id': query_id,
                'kql': kql,
                'sql': sql,
                'success': True,
                'duration_ms': duration_ms,
                'diagnostics': diagnostics.get_summary()
            }
        except (KQLParseError, TranslationError) as e:
            return {
                'id': query_id,
                'kql': kql,
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__
            }
        except Exception as e:
            return {
                'id': query_id,
                'kql': kql,
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__
            }
    
    def _read_queries(self, input_file: str) -> List[Dict]:
        """Read queries from various file formats."""
        path = Path(input_file)
        
        if path.suffix == '.json':
            with open(input_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict) and 'queries' in data:
                    return data['queries']
                else:
                    raise ValueError("Invalid JSON format")
        
        elif path.suffix == '.csv':
            queries = []
            with open(input_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    queries.append({
                        'id': row.get('id', ''),
                        'kql': row.get('kql', row.get('query', ''))
                    })
            return queries
        
        else:
            # Plain text file, one query per line
            queries = []
            with open(input_file, 'r', encoding='utf-8') as f:
                for idx, line in enumerate(f, 1):
                    line = line.strip()
                    if line and not line.startswith('#'):
                        queries.append({
                            'id': f'query_{idx}',
                            'kql': line
                        })
            return queries
    
    def _write_results(self, results: List[Dict], output_file: str):
        """Write results to file."""
        path = Path(output_file)
        
        if path.suffix == '.json':
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
        
        elif path.suffix == '.csv':
            with open(output_file, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['id', 'kql', 'sql', 'success', 'duration_ms'])
                writer.writeheader()
                for result in results:
                    writer.writerow({
                        'id': result['id'],
                        'kql': result['kql'],
                        'sql': result.get('sql', ''),
                        'success': result['success'],
                        'duration_ms': result.get('duration_ms', 0)
                    })
        
        else:
            # Plain text file, one SQL query per line
            with open(output_file, 'w', encoding='utf-8') as f:
                for result in results:
                    if result['success']:
                        f.write(f"-- Query ID: {result['id']}\n")
                        f.write(f"-- Original KQL: {result['kql']}\n")
                        f.write(f"{result['sql']}\n\n")
    
    def _write_errors(self, errors: List[Dict], error_file: str):
        """Write errors to file."""
        path = Path(error_file)
        
        if path.suffix == '.json':
            with open(error_file, 'w', encoding='utf-8') as f:
                json.dump(errors, f, indent=2, ensure_ascii=False)
        
        else:
            # Plain text file
            with open(error_file, 'w', encoding='utf-8') as f:
                f.write("Failed Queries\n")
                f.write("=" * 80 + "\n\n")
                for error in errors:
                    f.write(f"ID: {error['id']}\n")
                    f.write(f"KQL: {error['kql']}\n")
                    f.write(f"Error Type: {error.get('error_type', 'Unknown')}\n")
                    f.write(f"Error: {error['error']}\n")
                    f.write("-" * 80 + "\n\n")


def process_batch(input_file: str, output_file: str, 
                  dialect: str = "standard",
                  error_file: Optional[str] = None,
                  max_workers: int = 4,
                  progress_callback: Optional[callable] = None) -> Dict:
    """
    Convenience function to process a batch of queries.
    
    Args:
        input_file: Path to input file
        output_file: Path to output file
        dialect: SQL dialect to use
        error_file: Optional file to write errors to
        max_workers: Number of parallel workers
        progress_callback: Optional callback function(processed, total, current_query)
        
    Returns:
        Statistics dictionary
    """
    processor = BatchProcessor(max_workers=max_workers)
    return processor.process_file(input_file, output_file, dialect, error_file, progress_callback)

