"""
SQL generator that converts KQL AST to SQL queries.
"""

import logging
import time
from typing import List, Optional, Set

from adx_sql_translator.ast import (
    KQLQuery, ProjectClause, WhereClause, ExtendClause, SummarizeClause,
    JoinClause, SortClause, TakeClause, DistinctClause,
    ColumnReference, Expression, LiteralExpression, ColumnExpression,
    BinaryExpression, FunctionCall, JoinKind, SortDirection
)
from adx_sql_translator.exceptions import TranslationError, UnsupportedKQLFeatureError
from adx_sql_translator.validator import SQLValidator
from adx_sql_translator.diagnostics import TranslationDiagnostics

logger = logging.getLogger(__name__)


class SQLTranslator:
    """Translates KQL AST to SQL queries."""
    
    # Function name mappings from KQL to SQL
    FUNCTION_MAPPINGS = {
        # Aggregation functions
        'count': 'COUNT',
        'sum': 'SUM',
        'avg': 'AVG',
        'average': 'AVG',
        'min': 'MIN',
        'max': 'MAX',
        'stdev': 'STDDEV',
        'stdevp': 'STDDEV_POP',
        'variance': 'VARIANCE',
        'var': 'VAR',
        'dcount': 'COUNT(DISTINCT',
        'dcountif': 'COUNT(DISTINCT CASE WHEN',
        'make_list': 'ARRAY_AGG',
        'make_set': 'ARRAY_AGG(DISTINCT',
        
        # String functions
        'tostring': 'CAST',
        'strcat': 'CONCAT',
        'strlen': 'LENGTH',
        'substring': 'SUBSTRING',
        'tolower': 'LOWER',
        'toupper': 'UPPER',
        'trim': 'TRIM',
        'replace': 'REPLACE',
        'split': 'SPLIT_PART',  # Approximate
        
        # Type conversion
        'toint': 'CAST',
        'tolong': 'CAST',
        'todouble': 'CAST',
        'todecimal': 'CAST',
        'tobool': 'CAST',
        'totimespan': 'CAST',
        'todatetime': 'CAST',
        'tostring': 'CAST',
        
        # Math functions
        'abs': 'ABS',
        'ceil': 'CEIL',
        'floor': 'FLOOR',
        'round': 'ROUND',
        'sqrt': 'SQRT',
        'pow': 'POWER',
        'log': 'LN',
        'exp': 'EXP',
        
        # Date/time functions (approximate mappings)
        'ago': 'DATE_SUB',  # Needs special handling
        'now': 'NOW',
        'bin': 'DATE_TRUNC',  # Needs special handling
        'startofday': 'DATE_TRUNC',
        'startofweek': 'DATE_TRUNC',
        'startofmonth': 'DATE_TRUNC',
        'startofyear': 'DATE_TRUNC',
        
        # Conditional
        'iff': 'CASE WHEN',
        'case': 'CASE',
        'isnull': 'ISNULL',
        'isnotnull': 'IS NOT NULL',
        'isempty': "= ''",
        'isnotempty': "!= ''",
    }
    
    def __init__(self, dialect: str = "standard"):
        """
        Initialize the SQL translator.
        
        Args:
            dialect: SQL dialect to use (standard, postgresql, mysql, mssql, etc.)
        """
        self.dialect = dialect
        self.table_alias_counter = 0
    
    def translate(self, kql_query: KQLQuery) -> str:
        """
        Translate a KQL query AST to SQL.
        
        Args:
            kql_query: The KQL query AST
            
        Returns:
            SQL query string
        """
        try:
            sql_parts = []
            
            # SELECT clause
            select_clause = self._translate_select(kql_query)
            sql_parts.append(select_clause)
            
            # FROM clause
            from_clause = self._translate_from(kql_query)
            sql_parts.append(from_clause)
            
            # JOIN clause
            if kql_query.join:
                join_clause = self._translate_join(kql_query)
                sql_parts.append(join_clause)
            
            # WHERE clause
            if kql_query.where:
                where_clause = self._translate_where(kql_query.where)
                sql_parts.append(where_clause)
            
            # Handle extend - if used, we need to add computed columns
            # In SQL, this is typically done in SELECT, but we handle it there
            
            # GROUP BY clause (from summarize)
            if kql_query.summarize:
                group_by_clause = self._translate_group_by(kql_query.summarize)
                if group_by_clause:
                    sql_parts.append(group_by_clause)
            
            # ORDER BY clause
            if kql_query.sort:
                order_by_clause = self._translate_order_by(kql_query.sort)
                sql_parts.append(order_by_clause)
            
            # LIMIT clause
            if kql_query.take:
                limit_clause = self._translate_limit(kql_query.take)
                sql_parts.append(limit_clause)
            
            sql_query = " ".join(sql_parts)
            
            # Validate generated SQL
            is_valid, error_msg = SQLValidator.validate(sql_query)
            if not is_valid:
                logger.warning(f"Generated SQL validation warning: {error_msg}")
                # Continue anyway, but log the warning
            
            return sql_query
            
        except Exception as e:
            logger.error(f"Translation error: {e}")
            if isinstance(e, (TranslationError, UnsupportedKQLFeatureError)):
                raise
            raise TranslationError(f"Failed to translate KQL to SQL: {str(e)}")
    
    def _translate_select(self, query: KQLQuery) -> str:
        """Translate SELECT clause."""
        columns = []
        
        # Handle extend clause - add computed columns to available columns
        extend_columns = {}
        if query.extend:
            for name, expr in query.extend.columns:
                extend_columns[name] = expr
        
        # Handle project clause
        if query.project:
            # If we have extend columns, make them available for project
            extend_columns = {}
            if query.extend:
                for name, expr in query.extend.columns:
                    extend_columns[name] = expr
            
            for col in query.project.columns:
                # Check if this is a reference to an extended column
                if isinstance(col, ColumnExpression) and col.column.name in extend_columns:
                    # It's referencing an extended column - use the expression with alias
                    expr = extend_columns[col.column.name]
                    expr_sql = self._translate_expression(expr, query)
                    # Use the extended column name as alias
                    col_sql = f"{expr_sql} AS {SQLValidator.sanitize_identifier(col.column.name)}"
                else:
                    col_sql = self._translate_expression(col, query)
                
                columns.append(col_sql)
            
            if query.project.distinct:
                return f"SELECT DISTINCT {', '.join(columns)}"
        elif query.summarize:
            # If summarize without project, select group by columns first, then aggregations
            for col in query.summarize.group_by_columns:
                col_sql = self._translate_column_reference(col, query)
                columns.append(col_sql)
            
            # Add aggregations
            for agg in query.summarize.aggregations:
                agg_sql = self._translate_expression(agg, query)
                columns.append(agg_sql)
        else:
            # If extend is used, include extended columns
            if extend_columns:
                for name, expr in extend_columns.items():
                    expr_sql = self._translate_expression(expr, query)
                    columns.append(f"{expr_sql} AS {name}")
            else:
                # Default: select all
                columns.append("*")
        
        # Handle distinct clause
        if query.distinct:
            if query.distinct.columns:
                distinct_cols = [self._translate_column_reference(c, query) for c in query.distinct.columns]
                return f"SELECT DISTINCT {', '.join(distinct_cols)}"
            else:
                return f"SELECT DISTINCT {', '.join(columns)}"
        
        return f"SELECT {', '.join(columns)}"
    
    def _translate_from(self, query: KQLQuery) -> str:
        """Translate FROM clause."""
        table_name = SQLValidator.sanitize_identifier(query.table_name)
        if query.table_alias:
            table_alias = SQLValidator.sanitize_identifier(query.table_alias)
            return f"FROM {table_name} AS {table_alias}"
        return f"FROM {table_name}"
    
    def _translate_join(self, query: KQLQuery) -> str:
        """Translate JOIN clause."""
        if not query.join:
            return ""
        
        join = query.join
        
        # Map join kind
        join_type_map = {
            JoinKind.INNER: "INNER JOIN",
            JoinKind.LEFT: "LEFT JOIN",
            JoinKind.RIGHT: "RIGHT JOIN",
            JoinKind.FULL: "FULL OUTER JOIN",
            JoinKind.LEFT_ANTI: "LEFT JOIN",  # Approximate
            JoinKind.RIGHT_ANTI: "RIGHT JOIN",  # Approximate
            JoinKind.LEFT_SEMI: "LEFT JOIN",  # Approximate
            JoinKind.RIGHT_SEMI: "RIGHT JOIN",  # Approximate
        }
        
        join_type = join_type_map.get(join.kind, "INNER JOIN")
        
        # Generate table alias if needed
        right_alias = join.right_table_alias or f"t{self.table_alias_counter}"
        self.table_alias_counter += 1
        
        # Translate ON condition
        on_condition = self._translate_expression(join.on_condition, query)
        
        # Replace $left and $right with table aliases
        on_condition = on_condition.replace("$left", query.table_alias or query.table_name)
        on_condition = on_condition.replace("$right", right_alias)
        
        return f"{join_type} {join.right_table} AS {right_alias} ON {on_condition}"
    
    def _translate_where(self, where: WhereClause) -> str:
        """Translate WHERE clause."""
        condition = self._translate_expression(where.condition, None)
        return f"WHERE {condition}"
    
    def _translate_group_by(self, summarize: SummarizeClause) -> str:
        """Translate GROUP BY clause."""
        if not summarize.group_by_columns:
            return ""
        
        columns = [self._translate_column_reference(col, None) for col in summarize.group_by_columns]
        return f"GROUP BY {', '.join(columns)}"
    
    def _translate_order_by(self, sort: SortClause) -> str:
        """Translate ORDER BY clause."""
        columns = []
        for col, direction in sort.columns:
            col_sql = self._translate_column_reference(col, None)
            dir_sql = direction.value.upper()
            columns.append(f"{col_sql} {dir_sql}")
        
        return f"ORDER BY {', '.join(columns)}"
    
    def _translate_limit(self, take: TakeClause) -> str:
        """Translate LIMIT clause."""
        if self.dialect == "mssql":
            # SQL Server uses TOP
            return f"TOP {take.count}"
        return f"LIMIT {take.count}"
    
    def _translate_expression(self, expr: Expression, query: Optional[KQLQuery]) -> str:
        """Translate an expression to SQL."""
        if isinstance(expr, LiteralExpression):
            return self._translate_literal(expr)
        elif isinstance(expr, ColumnExpression):
            sql = self._translate_column_reference(expr.column, query)
            # Add alias if present
            if expr.column.alias:
                sql = f"{sql} AS {SQLValidator.sanitize_identifier(expr.column.alias)}"
            return sql
        elif isinstance(expr, BinaryExpression):
            sql = self._translate_binary_expression(expr, query)
            # Check if expression has alias (stored as attribute)
            if hasattr(expr, 'alias') and expr.alias:
                sql = f"{sql} AS {SQLValidator.sanitize_identifier(expr.alias)}"
            return sql
        elif isinstance(expr, FunctionCall):
            return self._translate_function_call(expr, query)
        else:
            raise TranslationError(f"Unsupported expression type: {type(expr)}")
    
    def _translate_literal(self, literal: LiteralExpression) -> str:
        """Translate a literal value."""
        if literal.value_type == 'string':
            # Escape single quotes
            value = str(literal.value).replace("'", "''")
            return f"'{value}'"
        elif literal.value_type == 'null':
            return 'NULL'
        elif literal.value_type == 'boolean':
            return 'TRUE' if literal.value else 'FALSE'
        else:
            return str(literal.value)
    
    def _translate_column_reference(self, col: ColumnReference, query: Optional[KQLQuery]) -> str:
        """Translate a column reference."""
        # Sanitize identifiers
        col_name = SQLValidator.sanitize_identifier(col.name)
        
        if col.table_alias:
            table_alias = SQLValidator.sanitize_identifier(col.table_alias)
            return f"{table_alias}.{col_name}"
        elif query and query.table_alias:
            table_alias = SQLValidator.sanitize_identifier(query.table_alias)
            return f"{table_alias}.{col_name}"
        return col_name
    
    def _translate_binary_expression(self, expr: BinaryExpression, query: Optional[KQLQuery]) -> str:
        """Translate a binary expression."""
        left = self._translate_expression(expr.left, query)
        right = self._translate_expression(expr.right, query)
        
        # Map operators
        op_map = {
            '==': '=',
            '!=': '!=',
            'and': 'AND',
            'or': 'OR',
        }
        operator = op_map.get(expr.operator, expr.operator)
        
        return f"({left} {operator} {right})"
    
    def _translate_function_call(self, func: FunctionCall, query: Optional[KQLQuery]) -> str:
        """Translate a function call."""
        func_name = func.function_name.lower()
        
        # Map function name
        sql_func_name = self.FUNCTION_MAPPINGS.get(func_name, func.function_name.upper())
        
        # Special handling for COUNT()
        if func_name == 'count' and not func.arguments:
            sql_func_name = 'COUNT(*)'
            args_sql = ''
        else:
            args_sql = ', '.join(self._translate_expression(arg, query) for arg in func.arguments)
        
        if sql_func_name == 'COUNT(*)':
            result = sql_func_name
        else:
            result = f"{sql_func_name}({args_sql})"
        
        # Add alias if present
        if func.alias:
            result = f"{result} AS {func.alias}"
        
        return result


def translate_kql_to_sql(kql_query: str, dialect: str = "standard", validate: bool = True, 
                        diagnostics: Optional[TranslationDiagnostics] = None,
                        use_cache: bool = True) -> str:
    """
    Translate a KQL query string to SQL.
    
    Args:
        kql_query: The KQL query string
        dialect: SQL dialect to use (standard, postgresql, mysql, mssql)
        validate: Whether to validate the input query (default: True)
        diagnostics: Optional diagnostics collector for timing and stats
        use_cache: Whether to use query caching (default: True)
        
    Returns:
        SQL query string
        
    Raises:
        KQLParseError: If the KQL query cannot be parsed
        TranslationError: If the query cannot be translated
        ValueError: If input validation fails
    """
    import time
    from adx_sql_translator.parser import SimpleKQLParser
    from adx_sql_translator.validator import QueryValidator
    from adx_sql_translator.cache import get_cache
    
    # Check cache first
    if use_cache:
        cache = get_cache()
        cached_result = cache.get(kql_query, dialect)
        if cached_result:
            logger.debug("Using cached translation")
            return cached_result
    
    if diagnostics is None:
        diagnostics = TranslationDiagnostics()
    
    diagnostics.start()
    
    try:
        # Validate input if requested
        if validate:
            validator = QueryValidator()
            is_valid, error_msg = validator.validate(kql_query)
            if not is_valid:
                diagnostics.add_error(f"Validation failed: {error_msg}")
                raise ValueError(f"Query validation failed: {error_msg}")
        
        # Parse KQL
        parse_start = time.time()
        parser = SimpleKQLParser()
        ast = parser.parse(kql_query)
        parse_time = (time.time() - parse_start) * 1000
        diagnostics.record_parse_time(parse_time)
        
        # Record query info
        clause_count = sum([
            1 for x in [ast.project, ast.where, ast.extend, ast.summarize,
                       ast.join, ast.sort, ast.take, ast.distinct] if x is not None
        ])
        diagnostics.record_query_info(len(kql_query), clause_count)
        
        # Record clauses
        if ast.project:
            diagnostics.record_clause('project', {'column_count': len(ast.project.columns)})
        if ast.where:
            diagnostics.record_clause('where')
        if ast.summarize:
            diagnostics.record_clause('summarize', {
                'aggregation_count': len(ast.summarize.aggregations),
                'group_by_count': len(ast.summarize.group_by_columns)
            })
        
        # Translate to SQL
        translate_start = time.time()
        translator = SQLTranslator(dialect=dialect)
        sql = translator.translate(ast)
        translate_time = (time.time() - translate_start) * 1000
        diagnostics.record_translate_time(translate_time)
        
        # Cache the result
        if use_cache:
            cache = get_cache()
            cache.set(kql_query, dialect, sql)
        
        return sql
        
    finally:
        diagnostics.end()
        if logger.isEnabledFor(logging.DEBUG):
            diagnostics.log_summary(logging.DEBUG)

