#!/usr/bin/env python3
"""Quick test script to verify basic functionality."""

from adx_sql_translator import translate_kql_to_sql

# Test cases
test_cases = [
    ("TableName | project col1, col2", "Basic project"),
    ("TableName | where col1 > 100", "Basic where"),
    ("TableName | take 10", "Basic take"),
    ("TableName | summarize count() by col1", "Basic summarize"),
    ("TableName | project col1, col2 | where col1 > 100 | take 10", "Complex query"),
]

print("Testing ADX to SQL Translator\n" + "=" * 50)

for kql, description in test_cases:
    print(f"\n{description}:")
    print(f"KQL: {kql}")
    try:
        sql = translate_kql_to_sql(kql)
        print(f"SQL: {sql}")
        print("✓ Success")
    except Exception as e:
        print(f"✗ Error: {e}")

print("\n" + "=" * 50)
print("Test complete!")

