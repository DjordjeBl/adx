#!/usr/bin/env python3
"""Advanced test script to verify improvements."""

from adx_sql_translator import translate_kql_to_sql
from adx_sql_translator.diagnostics import TranslationDiagnostics
from adx_sql_translator.exceptions import KQLParseError

# Advanced test cases
test_cases = [
    # Complex expressions
    ("TableName | where col1 > 100 and col2 < 50", "Complex where with AND"),
    ("TableName | where col1 == 'test' or col2 == 'value'", "Complex where with OR"),
    ("TableName | extend total = col1 + col2 * 2", "Arithmetic in extend"),
    ("TableName | project col1, col2, (col1 + col2) as sum", "Computed column in project"),
    
    # Functions
    ("TableName | summarize count(), sum(col1), avg(col2) by col3", "Multiple aggregations"),
    ("TableName | project strlen(col1) as length", "String function"),
    ("TableName | project tolower(col1) as lower_col", "Case function"),
    
    # Complex queries
    ("TableName | project col1, col2 | where col1 > 100 | summarize count() by col2 | sort by col2 desc | take 5", "Full pipeline"),
    
    # Edge cases
    ("TableName | project col1", "Simple project"),
    ("TableName | distinct col1, col2", "Distinct with columns"),
    ("TableName | distinct", "Distinct without columns"),
]

print("Advanced Testing - ADX to SQL Translator\n" + "=" * 60)

passed = 0
failed = 0
warnings = 0

for kql, description in test_cases:
    print(f"\n{description}:")
    print(f"KQL: {kql}")
    try:
        diagnostics = TranslationDiagnostics()
        sql = translate_kql_to_sql(kql, diagnostics=diagnostics)
        print(f"SQL: {sql}")
        
        # Check diagnostics
        summary = diagnostics.get_summary()
        if summary['issues']['warnings'] > 0:
            warnings += 1
            print(f"⚠ {summary['issues']['warnings']} warning(s)")
        
        print(f"✓ Success ({summary['timing']['total_ms']:.2f}ms)")
        passed += 1
    except KQLParseError as e:
        print(f"✗ Parse Error: {e}")
        failed += 1
    except Exception as e:
        print(f"✗ Error: {e}")
        failed += 1

print("\n" + "=" * 60)
print(f"Results: {passed} passed, {failed} failed, {warnings} warnings")
print("=" * 60)

# Test error messages
print("\n\nTesting Error Messages:")
print("=" * 60)

error_tests = [
    ("", "Empty query"),
    ("| project col1", "Missing table name"),
    ("TableName | project", "Empty project"),
    ("TableName | where", "Empty where"),
    ("TableName | take abc", "Invalid take value"),
    ("TableName | take -1", "Negative take value"),
]

for kql, description in error_tests:
    print(f"\n{description}:")
    print(f"KQL: {kql}")
    try:
        sql = translate_kql_to_sql(kql)
        print(f"✗ Should have failed but got: {sql}")
        failed += 1
    except KQLParseError as e:
        print(f"✓ Got expected error: {e}")
        passed += 1
    except Exception as e:
        print(f"✓ Got error: {e}")
        passed += 1

print("\n" + "=" * 60)
print(f"Final Results: {passed} passed, {failed} failed")
print("=" * 60)

