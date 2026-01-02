#!/usr/bin/env python3
"""
Standalone script for batch translating KQL queries.
Usage: python batch_translate.py input.json output.json
"""

import sys
import json
import argparse
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from adx_sql_translator.batch import process_batch


def main():
    parser = argparse.ArgumentParser(description='Batch translate KQL queries to SQL')
    parser.add_argument('input_file', help='Input file (JSON, CSV, or TXT)')
    parser.add_argument('output_file', help='Output file')
    parser.add_argument('--dialect', '-d', default='standard',
                       choices=['standard', 'postgresql', 'mysql', 'mssql'],
                       help='SQL dialect (default: standard)')
    parser.add_argument('--error-file', '-e', help='File to write errors to')
    parser.add_argument('--workers', '-w', type=int, default=4,
                       help='Number of parallel workers (default: 4)')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')
    
    args = parser.parse_args()
    
    def progress_callback(processed, total, current_query):
        if args.verbose or processed % 100 == 0:
            percent = (processed / total * 100) if total > 0 else 0
            query_id = current_query.get('id', 'unknown')
            print(f"\r[{processed}/{total}] ({percent:.1f}%) - {query_id}", end='', flush=True)
    
    try:
        print(f"Processing {args.input_file}...")
        stats = process_batch(
            input_file=args.input_file,
            output_file=args.output_file,
            dialect=args.dialect,
            error_file=args.error_file,
            max_workers=args.workers,
            progress_callback=progress_callback
        )
        
        print("\n" + "=" * 60)
        print("Batch Processing Complete")
        print("=" * 60)
        print(f"Total: {stats['total']}")
        print(f"Succeeded: {stats['succeeded']} ({stats['succeeded']/stats['total']*100:.1f}%)")
        print(f"Failed: {stats['failed']} ({stats['failed']/stats['total']*100:.1f}%)")
        print(f"Duration: {stats['duration_seconds']:.2f}s")
        print(f"Average: {stats['average_time_ms']:.2f}ms per query")
        print(f"Output: {args.output_file}")
        
        if args.error_file and stats['failed'] > 0:
            print(f"Errors: {args.error_file}")
        
        # Exit with error code if any failed
        sys.exit(1 if stats['failed'] > 0 else 0)
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

