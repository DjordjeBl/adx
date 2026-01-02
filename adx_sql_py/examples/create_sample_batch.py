#!/usr/bin/env python3
"""
Create a sample batch file for testing batch processing.
"""

import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Sample queries of varying complexity
sample_queries = [
    {"id": "q1", "kql": "TableName | project col1, col2"},
    {"id": "q2", "kql": "TableName | where col1 > 100 | take 10"},
    {"id": "q3", "kql": "TableName | summarize count() by col1"},
    {"id": "q4", "kql": "TableName | extend total = col1 + col2 | project total"},
    {"id": "q5", "kql": "TableName | project col1, col2 | where col1 > 100 | sort by col1 desc"},
    {"id": "q6", "kql": "TableName | summarize sum(col1), avg(col2) by col3"},
    {"id": "q7", "kql": "TableName | where col1 > 100 and col2 < 50"},
    {"id": "q8", "kql": "TableName | project strlen(col1) as length"},
    {"id": "q9", "kql": "TableName | extend result = (col1 + col2) * 2 | project result"},
    {"id": "q10", "kql": "TableName | project col1, col2 | where col1 > 100 | summarize count() by col2 | sort by col2 desc | take 10"},
]

# Create a larger batch (100 queries for testing)
large_batch = []
for i in range(100):
    base_query = sample_queries[i % len(sample_queries)]
    large_batch.append({
        "id": f"query_{i+1:05d}",
        "kql": base_query["kql"]
    })

# Save to JSON file
with open('sample_batch.json', 'w') as f:
    json.dump(large_batch, f, indent=2)

print(f"Created sample_batch.json with {len(large_batch)} queries")
print("You can use this file to test batch processing:")
print("  python scripts/batch_translate.py sample_batch.json output.json")

