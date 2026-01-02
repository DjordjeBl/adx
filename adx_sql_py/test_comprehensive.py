#!/usr/bin/env python3
"""
Comprehensive test suite for ADX to SQL Translator.
Tests queries from simple to complex.
"""

from adx_sql_translator import translate_kql_to_sql
from adx_sql_translator.diagnostics import TranslationDiagnostics
from adx_sql_translator.exceptions import KQLParseError, TranslationError

# Comprehensive test cases - from simple to complex
TEST_QUERIES = [
    # ========== LEVEL 1: BASIC QUERIES ==========
    {
        "category": "Basic - Simple Table",
        "kql": "TableName",
        "expected": "SELECT",
        "complexity": 1
    },
    {
        "category": "Basic - Project Single Column",
        "kql": "TableName | project col1",
        "expected": "SELECT col1",
        "complexity": 1
    },
    {
        "category": "Basic - Project Multiple Columns",
        "kql": "TableName | project col1, col2, col3",
        "expected": "SELECT",
        "complexity": 1
    },
    {
        "category": "Basic - Where Simple",
        "kql": "TableName | where col1 > 100",
        "expected": "WHERE",
        "complexity": 1
    },
    {
        "category": "Basic - Take/Limit",
        "kql": "TableName | take 10",
        "expected": "LIMIT",
        "complexity": 1
    },
    {
        "category": "Basic - Distinct",
        "kql": "TableName | distinct col1",
        "expected": "DISTINCT",
        "complexity": 1
    },
    
    # ========== LEVEL 2: COMBINATIONS ==========
    {
        "category": "Combination - Project + Where",
        "kql": "TableName | project col1, col2 | where col1 > 100",
        "expected": "SELECT",
        "complexity": 2
    },
    {
        "category": "Combination - Project + Take",
        "kql": "TableName | project col1 | take 5",
        "expected": "LIMIT",
        "complexity": 2
    },
    {
        "category": "Combination - Where + Take",
        "kql": "TableName | where col1 > 100 | take 10",
        "expected": "WHERE",
        "complexity": 2
    },
    {
        "category": "Combination - Project + Where + Take",
        "kql": "TableName | project col1, col2 | where col1 > 100 | take 10",
        "expected": "SELECT",
        "complexity": 2
    },
    {
        "category": "Combination - Project + Sort",
        "kql": "TableName | project col1, col2 | sort by col1 desc",
        "expected": "ORDER BY",
        "complexity": 2
    },
    
    # ========== LEVEL 3: AGGREGATIONS ==========
    {
        "category": "Aggregation - Simple Count",
        "kql": "TableName | summarize count()",
        "expected": "COUNT",
        "complexity": 3
    },
    {
        "category": "Aggregation - Count by Column",
        "kql": "TableName | summarize count() by col1",
        "expected": "GROUP BY",
        "complexity": 3
    },
    {
        "category": "Aggregation - Sum",
        "kql": "TableName | summarize sum(col1) by col2",
        "expected": "SUM",
        "complexity": 3
    },
    {
        "category": "Aggregation - Multiple Aggregations",
        "kql": "TableName | summarize count(), sum(col1), avg(col2) by col3",
        "expected": "GROUP BY",
        "complexity": 3
    },
    {
        "category": "Aggregation - Min Max",
        "kql": "TableName | summarize min(col1), max(col2) by col3",
        "expected": "MIN",
        "complexity": 3
    },
    {
        "category": "Aggregation - With Sort",
        "kql": "TableName | summarize count() by col1 | sort by col1 desc",
        "expected": "ORDER BY",
        "complexity": 3
    },
    
    # ========== LEVEL 4: EXPRESSIONS ==========
    {
        "category": "Expression - Simple Arithmetic",
        "kql": "TableName | extend total = col1 + col2",
        "expected": "AS total",
        "complexity": 4
    },
    {
        "category": "Expression - Complex Arithmetic",
        "kql": "TableName | extend result = col1 + col2 * 2",
        "expected": "AS result",
        "complexity": 4
    },
    {
        "category": "Expression - Division",
        "kql": "TableName | extend ratio = col1 / col2",
        "expected": "AS ratio",
        "complexity": 4
    },
    {
        "category": "Expression - Multiple Extends",
        "kql": "TableName | extend sum = col1 + col2, diff = col1 - col2",
        "expected": "AS sum",
        "complexity": 4
    },
    {
        "category": "Expression - In Where Clause",
        "kql": "TableName | where col1 + col2 > 100",
        "expected": "WHERE",
        "complexity": 4
    },
    {
        "category": "Expression - In Project",
        "kql": "TableName | project col1, (col2 + col3) as total",
        "expected": "AS total",
        "complexity": 4
    },
    
    # ========== LEVEL 5: COMPLEX CONDITIONS ==========
    {
        "category": "Condition - AND",
        "kql": "TableName | where col1 > 100 and col2 < 50",
        "expected": "AND",
        "complexity": 5
    },
    {
        "category": "Condition - OR",
        "kql": "TableName | where col1 == 'A' or col2 == 'B'",
        "expected": "OR",
        "complexity": 5
    },
    {
        "category": "Condition - Complex AND/OR",
        "kql": "TableName | where (col1 > 100 and col2 < 50) or col3 == 'test'",
        "expected": "OR",
        "complexity": 5
    },
    {
        "category": "Condition - Multiple Comparisons",
        "kql": "TableName | where col1 >= 10 and col1 <= 100",
        "expected": "AND",
        "complexity": 5
    },
    {
        "category": "Condition - Not Equal",
        "kql": "TableName | where col1 != 'value'",
        "expected": "!=",
        "complexity": 5
    },
    {
        "category": "Condition - String Comparison",
        "kql": "TableName | where col1 == 'test'",
        "expected": "WHERE",
        "complexity": 5
    },
    
    # ========== LEVEL 6: FUNCTIONS ==========
    {
        "category": "Function - String Length",
        "kql": "TableName | project strlen(col1) as length",
        "expected": "LENGTH",
        "complexity": 6
    },
    {
        "category": "Function - Lower Case",
        "kql": "TableName | project tolower(col1) as lower_col",
        "expected": "LOWER",
        "complexity": 6
    },
    {
        "category": "Function - Upper Case",
        "kql": "TableName | project toupper(col1) as upper_col",
        "expected": "UPPER",
        "complexity": 6
    },
    {
        "category": "Function - Math Abs",
        "kql": "TableName | project abs(col1) as absolute",
        "expected": "ABS",
        "complexity": 6
    },
    {
        "category": "Function - Math Round",
        "kql": "TableName | project round(col1) as rounded",
        "expected": "ROUND",
        "complexity": 6
    },
    {
        "category": "Function - Concat",
        "kql": "TableName | project strcat(col1, col2) as combined",
        "expected": "CONCAT",
        "complexity": 6
    },
    
    # ========== LEVEL 7: COMPLEX PIPELINES ==========
    {
        "category": "Pipeline - Full Query",
        "kql": "TableName | project col1, col2 | where col1 > 100 | summarize count() by col2 | sort by col2 desc | take 10",
        "expected": "SELECT",
        "complexity": 7
    },
    {
        "category": "Pipeline - With Extend",
        "kql": "TableName | extend total = col1 + col2 | project total | where total > 100",
        "expected": "AS total",
        "complexity": 7
    },
    {
        "category": "Pipeline - Aggregation Pipeline",
        "kql": "TableName | where col1 > 0 | summarize sum(col2), avg(col3) by col1 | sort by col1 | take 20",
        "expected": "SUM",
        "complexity": 7
    },
    {
        "category": "Pipeline - Complex Expression",
        "kql": "TableName | extend profit = (price - cost) * quantity | project profit | where profit > 0 | sort by profit desc",
        "expected": "AS profit",
        "complexity": 7
    },
    
    # ========== LEVEL 8: ADVANCED FEATURES ==========
    {
        "category": "Advanced - Multiple Aggregations with Aliases",
        "kql": "TableName | summarize Total = sum(col1), Average = avg(col2), Count = count() by col3",
        "expected": "AS Total",
        "complexity": 8
    },
    {
        "category": "Advanced - Nested Expressions",
        "kql": "TableName | extend result = (col1 + col2) * (col3 - col4)",
        "expected": "AS result",
        "complexity": 8
    },
    {
        "category": "Advanced - Function in Aggregation",
        "kql": "TableName | summarize sum(abs(col1)) by col2",
        "expected": "SUM",
        "complexity": 8
    },
    {
        "category": "Advanced - Multiple Group By",
        "kql": "TableName | summarize count() by col1, col2, col3",
        "expected": "GROUP BY",
        "complexity": 8
    },
    {
        "category": "Advanced - Complex Where with Functions",
        "kql": "TableName | where strlen(col1) > 10 and tolower(col2) == 'active'",
        "expected": "AND",
        "complexity": 8
    },
    
    # ========== LEVEL 9: EDGE CASES ==========
    {
        "category": "Edge Case - Single Character Column",
        "kql": "TableName | project a",
        "expected": "SELECT",
        "complexity": 9
    },
    {
        "category": "Edge Case - Numeric Column Names",
        "kql": "TableName | project col1, col2, col3",
        "expected": "SELECT",
        "complexity": 9
    },
    {
        "category": "Edge Case - Large Number",
        "kql": "TableName | take 999999",
        "expected": "LIMIT",
        "complexity": 9
    },
    {
        "category": "Edge Case - Zero Take",
        "kql": "TableName | take 0",
        "expected": "LIMIT",
        "complexity": 9,
        "should_warn": True
    },
    {
        "category": "Edge Case - Boolean Literal",
        "kql": "TableName | where col1 == true",
        "expected": "WHERE",
        "complexity": 9
    },
    {
        "category": "Edge Case - Null Comparison",
        "kql": "TableName | where col1 == null",
        "expected": "WHERE",
        "complexity": 9
    },
    
    # ========== LEVEL 10: VERY COMPLEX ==========
    {
        "category": "Very Complex - Multi-level Pipeline",
        "kql": "TableName | extend calc1 = col1 * 2, calc2 = col2 / 3 | project calc1, calc2, col3 | where calc1 > calc2 | summarize sum(calc1), avg(calc2) by col3 | sort by col3 desc | take 50",
        "expected": "SELECT",
        "complexity": 10
    },
    {
        "category": "Very Complex - Deep Nesting",
        "kql": "TableName | extend result = ((col1 + col2) * (col3 - col4)) / (col5 + 1) | project result | where result > 0 and result < 1000",
        "expected": "AS result",
        "complexity": 10
    },
    {
        "category": "Very Complex - Multiple Functions",
        "kql": "TableName | extend len1 = strlen(col1), len2 = strlen(col2), combined = strcat(col1, col2) | project len1, len2, combined | where len1 + len2 > 20",
        "expected": "AS len1",
        "complexity": 10
    },
    {
        "category": "Very Complex - Complex Aggregation",
        "kql": "TableName | where col1 > 0 and col2 > 0 | extend ratio = col1 / col2 | summarize sum(ratio), avg(ratio), min(ratio), max(ratio) by col3 | sort by sum(ratio) desc",
        "expected": "SUM",
        "complexity": 10
    },
]

# Expected to fail (invalid queries)
INVALID_QUERIES = [
    {
        "category": "Invalid - Empty Query",
        "kql": "",
        "should_fail": True
    },
    {
        "category": "Invalid - Empty Project",
        "kql": "TableName | project",
        "should_fail": True
    },
    {
        "category": "Invalid - Empty Where",
        "kql": "TableName | where",
        "should_fail": True
    },
    {
        "category": "Invalid - Invalid Take",
        "kql": "TableName | take abc",
        "should_fail": True
    },
    {
        "category": "Invalid - Negative Take",
        "kql": "TableName | take -1",
        "should_fail": True
    },
]


def run_comprehensive_tests():
    """Run comprehensive test suite."""
    print("=" * 80)
    print("COMPREHENSIVE TEST SUITE - ADX to SQL Translator")
    print("=" * 80)
    print()
    
    results = {
        "passed": 0,
        "failed": 0,
        "warnings": 0,
        "by_complexity": {i: {"passed": 0, "failed": 0} for i in range(1, 11)},
        "by_category": {}
    }
    
    # Test valid queries
    print("TESTING VALID QUERIES")
    print("-" * 80)
    
    for i, test in enumerate(TEST_QUERIES, 1):
        category = test["category"]
        kql = test["kql"]
        expected = test["expected"]
        complexity = test["complexity"]
        should_warn = test.get("should_warn", False)
        
        print(f"\n[{i}/{len(TEST_QUERIES)}] {category} (Complexity: {complexity})")
        print(f"  KQL: {kql}")
        
        try:
            diagnostics = TranslationDiagnostics()
            sql = translate_kql_to_sql(kql, diagnostics=diagnostics, validate=False)
            
            # Check if expected content is in SQL
            if expected.lower() in sql.lower():
                print(f"  SQL: {sql[:100]}{'...' if len(sql) > 100 else ''}")
                print(f"  ✓ PASSED ({diagnostics.get_summary()['timing']['total_ms']:.2f}ms)")
                results["passed"] += 1
                results["by_complexity"][complexity]["passed"] += 1
                
                if category not in results["by_category"]:
                    results["by_category"][category] = {"passed": 0, "failed": 0}
                results["by_category"][category]["passed"] += 1
                
                # Check for warnings
                if diagnostics.get_summary()['issues']['warnings'] > 0:
                    results["warnings"] += 1
                    if should_warn:
                        print(f"  ⚠ Warning (expected): {diagnostics.get_summary()['issues']['warnings']} warning(s)")
            else:
                print(f"  SQL: {sql[:100]}{'...' if len(sql) > 100 else ''}")
                print(f"  ✗ FAILED - Expected '{expected}' not found in SQL")
                results["failed"] += 1
                results["by_complexity"][complexity]["failed"] += 1
                
                if category not in results["by_category"]:
                    results["by_category"][category] = {"passed": 0, "failed": 0}
                results["by_category"][category]["failed"] += 1
                
        except (KQLParseError, TranslationError) as e:
            print(f"  ✗ FAILED - {type(e).__name__}: {e}")
            results["failed"] += 1
            results["by_complexity"][complexity]["failed"] += 1
            
            if category not in results["by_category"]:
                results["by_category"][category] = {"passed": 0, "failed": 0}
            results["by_category"][category]["failed"] += 1
            
        except Exception as e:
            print(f"  ✗ FAILED - Unexpected error: {type(e).__name__}: {e}")
            results["failed"] += 1
            results["by_complexity"][complexity]["failed"] += 1
    
    # Test invalid queries (should fail)
    print("\n\n" + "=" * 80)
    print("TESTING INVALID QUERIES (Should Fail)")
    print("-" * 80)
    
    for i, test in enumerate(INVALID_QUERIES, 1):
        category = test["category"]
        kql = test["kql"]
        
        print(f"\n[{i}/{len(INVALID_QUERIES)}] {category}")
        print(f"  KQL: {kql if kql else '(empty)'}")
        
        try:
            sql = translate_kql_to_sql(kql, validate=False)
            print(f"  ✗ FAILED - Should have raised an error but got: {sql[:100]}")
            results["failed"] += 1
        except (KQLParseError, TranslationError, ValueError) as e:
            print(f"  ✓ PASSED - Correctly raised {type(e).__name__}: {e}")
            results["passed"] += 1
        except Exception as e:
            print(f"  ? UNEXPECTED - {type(e).__name__}: {e}")
            results["failed"] += 1
    
    # Print summary
    print("\n\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"Total Tests: {len(TEST_QUERIES) + len(INVALID_QUERIES)}")
    print(f"Passed: {results['passed']} ({results['passed']/(len(TEST_QUERIES) + len(INVALID_QUERIES))*100:.1f}%)")
    print(f"Failed: {results['failed']} ({results['failed']/(len(TEST_QUERIES) + len(INVALID_QUERIES))*100:.1f}%)")
    print(f"Warnings: {results['warnings']}")
    
    print("\nResults by Complexity:")
    for complexity in sorted(results["by_complexity"].keys()):
        stats = results["by_complexity"][complexity]
        total = stats["passed"] + stats["failed"]
        if total > 0:
            print(f"  Level {complexity}: {stats['passed']}/{total} passed ({stats['passed']/total*100:.1f}%)")
    
    print("\n" + "=" * 80)
    
    return results


if __name__ == "__main__":
    results = run_comprehensive_tests()
    
    # Exit with appropriate code
    if results["failed"] == 0:
        print("🎉 ALL TESTS PASSED!")
        exit(0)
    else:
        print(f"⚠️  {results['failed']} test(s) failed")
        exit(1)

