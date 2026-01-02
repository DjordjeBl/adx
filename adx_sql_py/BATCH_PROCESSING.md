# Batch Processing Guide

## Overview

The ADX to SQL Translator now supports batch processing for translating large numbers of queries (15,000+). This guide explains how to use it.

## Features

- ✅ **Parallel Processing**: Process multiple queries simultaneously
- ✅ **Multiple Formats**: Support for JSON, CSV, and TXT input files
- ✅ **Progress Tracking**: Real-time progress updates
- ✅ **Error Handling**: Automatic error collection and reporting
- ✅ **Resume Capability**: Can process in chunks and resume
- ✅ **Performance**: Optimized for large-scale processing

## Quick Start

### 1. Prepare Your Queries

**JSON Format** (Recommended):
```json
[
  {"id": "q1", "kql": "TableName | project col1, col2"},
  {"id": "q2", "kql": "TableName | where col1 > 100"},
  {"id": "q3", "kql": "TableName | summarize count() by col1"}
]
```

**CSV Format**:
```csv
id,kql
q1,"TableName | project col1, col2"
q2,"TableName | where col1 > 100"
q3,"TableName | summarize count() by col1"
```

**TXT Format** (one query per line):
```
TableName | project col1, col2
TableName | where col1 > 100
TableName | summarize count() by col1
```

### 2. Process the Batch

**Using CLI**:
```bash
adx2sql batch input.json output.json --workers 8 --error-file errors.json
```

**Using Python**:
```python
from adx_sql_translator.batch import process_batch

stats = process_batch(
    input_file='queries.json',
    output_file='results.json',
    dialect='standard',
    error_file='errors.json',
    max_workers=8
)

print(f"Processed: {stats['succeeded']}/{stats['total']}")
```

**Using Script**:
```bash
python scripts/batch_translate.py input.json output.json --workers 8
```

## Performance Optimization

### For 15,000 Queries

**Recommended Settings**:
- **Workers**: 8-16 (depending on CPU cores)
- **Format**: JSON (fastest parsing)
- **Chunking**: Process in batches of 1,000-5,000

**Example**:
```python
from adx_sql_translator.batch import BatchProcessor
import json

# Load queries
with open('all_queries.json') as f:
    all_queries = json.load(f)

# Process in chunks
processor = BatchProcessor(max_workers=12)
chunk_size = 2000

for i in range(0, len(all_queries), chunk_size):
    chunk = all_queries[i:i+chunk_size]
    output_file = f'results_chunk_{i//chunk_size + 1}.json'
    
    stats = processor.process_queries(
        chunk,
        output_file,
        dialect='standard',
        error_file=f'errors_chunk_{i//chunk_size + 1}.json'
    )
    
    print(f"Chunk {i//chunk_size + 1}: {stats['succeeded']}/{stats['total']}")
```

## Expected Performance

### Single Query
- **Average**: < 1ms per query
- **Simple queries**: ~0.1ms
- **Complex queries**: ~0.5-1ms

### Batch Processing (15,000 queries)
- **With 8 workers**: ~2-3 minutes
- **With 16 workers**: ~1-2 minutes
- **Sequential**: ~15-20 minutes

### Throughput
- **8 workers**: ~50-80 queries/second
- **16 workers**: ~100-150 queries/second

## Output Formats

### JSON Output
```json
[
  {
    "id": "q1",
    "kql": "TableName | project col1",
    "sql": "SELECT col1 FROM TableName",
    "success": true,
    "duration_ms": 0.5
  }
]
```

### CSV Output
```csv
id,kql,sql,success,duration_ms
q1,"TableName | project col1","SELECT col1 FROM TableName",true,0.5
```

### TXT Output
```sql
-- Query ID: q1
-- Original KQL: TableName | project col1
SELECT col1 FROM TableName
```

## Error Handling

Failed queries are automatically collected and can be written to a separate file:

```python
stats = process_batch(
    input_file='queries.json',
    output_file='results.json',
    error_file='errors.json'  # Failed queries go here
)

# Check errors
for error in stats['errors']:
    print(f"{error['id']}: {error['error']}")
```

## Progress Tracking

### CLI Progress
```
Progress: 5000/15000 (33.3%) - Processing: query_5000
```

### Custom Progress Callback
```python
def my_progress(processed, total, current_query):
    percent = processed / total * 100
    print(f"{percent:.1f}% - {current_query['id']}")

stats = process_batch(
    input_file='queries.json',
    output_file='results.json',
    progress_callback=my_progress
)
```

## Best Practices

### 1. Pre-validate Queries
```python
# Quick validation before batch processing
from adx_sql_translator import translate_kql_to_sql

for query in queries:
    try:
        translate_kql_to_sql(query['kql'], validate=True)
    except Exception as e:
        print(f"Invalid: {query['id']} - {e}")
```

### 2. Process in Chunks
For very large batches (15,000+), process in chunks to:
- Avoid memory issues
- Enable resume on failure
- Better progress tracking

### 3. Monitor Performance
```python
stats = process_batch(...)
print(f"Average: {stats['average_time_ms']:.2f}ms")
print(f"Total time: {stats['duration_seconds']:.2f}s")
```

### 4. Handle Errors Gracefully
```python
# Process with error file
stats = process_batch(
    input_file='queries.json',
    output_file='results.json',
    error_file='errors.json'
)

# Retry failed queries
if stats['failed'] > 0:
    # Load errors and retry
    with open('errors.json') as f:
        errors = json.load(f)
    # Fix and retry...
```

## Troubleshooting

### Out of Memory
- Reduce `max_workers`
- Process in smaller chunks
- Use streaming for very large files

### Slow Performance
- Increase `max_workers` (up to CPU cores)
- Use JSON format (faster than CSV)
- Disable validation for known-good queries

### High Failure Rate
- Check error file for patterns
- Validate queries before batch processing
- Review error messages for common issues

## Example: Processing 15,000 Queries

```python
from adx_sql_translator.batch import BatchProcessor
import json
import time

# Load all queries
print("Loading queries...")
with open('15000_queries.json') as f:
    all_queries = json.load(f)

print(f"Loaded {len(all_queries)} queries")

# Process with optimal settings
processor = BatchProcessor(max_workers=12)

start_time = time.time()
stats = processor.process_queries(
    all_queries,
    output_file='results.json',
    dialect='standard',
    error_file='errors.json'
)
end_time = time.time()

print(f"\nCompleted in {end_time - start_time:.2f} seconds")
print(f"Success rate: {stats['succeeded']/stats['total']*100:.1f}%")
print(f"Average: {stats['average_time_ms']:.2f}ms per query")
```

## Advanced Usage

### Custom Executor
```python
from concurrent.futures import ThreadPoolExecutor

class CustomBatchProcessor(BatchProcessor):
    def __init__(self, max_workers=4):
        super().__init__(max_workers, use_multiprocessing=False)
        # Custom initialization
```

### Resume on Failure
```python
# Process in chunks and save progress
processed_ids = set()
for chunk in chunks:
    # Skip already processed
    chunk = [q for q in chunk if q['id'] not in processed_ids]
    
    stats = processor.process_queries(chunk, ...)
    processed_ids.update(q['id'] for q in chunk if stats['succeeded'])
```

## Performance Tips

1. **Use JSON format** - Fastest parsing
2. **Optimal workers** - 2x CPU cores for I/O bound, 1x for CPU bound
3. **Disable validation** - Set `validate=False` for known-good queries
4. **Process in chunks** - Better memory usage and resume capability
5. **Monitor resources** - Watch CPU and memory usage

## Support

For issues or questions:
- Check error files for detailed error messages
- Review logs for warnings
- Test with smaller batches first
- Validate queries individually if needed

