"""
KQL (Kusto Query Language) parser using pyparsing.
"""

import logging
import re
from typing import List, Optional, Union, Dict, Any
from pyparsing import (
    Word, alphas, alphanums, nums, Literal, Optional as Opt, OneOrMore,
    Group, delimitedList, CaselessKeyword, QuotedString, Combine,
    infixNotation, opAssoc, ParseException, ParserElement, Suppress,
    Forward, ZeroOrMore, pythonStyleComment
)

from adx_sql_translator.ast import (
    KQLQuery, ProjectClause, WhereClause, ExtendClause, SummarizeClause,
    JoinClause, SortClause, TakeClause, DistinctClause,
    ColumnReference, Expression, LiteralExpression, ColumnExpression,
    BinaryExpression, FunctionCall, JoinKind, SortDirection
)
from adx_sql_translator.exceptions import KQLParseError

# Enable packrat parsing for better performance
ParserElement.enablePackrat()

logger = logging.getLogger(__name__)


class KQLParser:
    """Parser for KQL queries."""

    def __init__(self):
        self._build_parser()

    def _build_parser(self):
        """Build the KQL parser grammar."""
        # Basic tokens
        identifier = Word(alphas + "_", alphanums + "_")
        number = Combine(Opt(Literal("-")) + Word(nums) + Opt("." + Word(nums)))
        string_literal = QuotedString("'", escChar="\\") | QuotedString('"', escChar="\\")
        
        # Boolean literals
        boolean = CaselessKeyword("true") | CaselessKeyword("false")
        null = CaselessKeyword("null")
        
        # Operators
        eq_op = Literal("==") | Literal("=")
        ne_op = Literal("!=") | Literal("<>")
        gt_op = Literal(">")
        lt_op = Literal("<")
        ge_op = Literal(">=")
        le_op = Literal("<=")
        and_op = CaselessKeyword("and")
        or_op = CaselessKeyword("or")
        add_op = Literal("+")
        sub_op = Literal("-")
        mul_op = Literal("*")
        div_op = Literal("/")
        
        # Column reference (can have table alias)
        column_ref = Forward()
        table_column = Group(identifier + Suppress(".") + identifier)
        column_ref <<= table_column | identifier
        
        # Literal values
        literal = (
            (boolean | null).setParseAction(lambda t: LiteralExpression(
                True if t[0].lower() == "true" else False if t[0].lower() == "false" else None,
                "boolean" if t[0].lower() in ["true", "false"] else "null"
            ))
            | string_literal.setParseAction(lambda t: LiteralExpression(t[0], "string"))
            | number.setParseAction(lambda t: LiteralExpression(
                float(t[0]) if "." in t[0] else int(t[0]), "number"
            ))
        )
        
        # Expression
        expr = Forward()
        
        # Function call
        function_name = identifier
        function_args = delimitedList(expr)
        function_call = Group(
            function_name + Suppress("(") + Opt(function_args) + Suppress(")")
        )
        
        # Primary expression
        primary = literal | function_call | column_ref | Group(Suppress("(") + expr + Suppress(")"))
        
        # Binary operators with precedence
        expr <<= infixNotation(
            primary,
            [
                (mul_op | div_op, 2, opAssoc.LEFT),
                (add_op | sub_op, 2, opAssoc.LEFT),
                (gt_op | lt_op | ge_op | le_op, 2, opAssoc.LEFT),
                (eq_op | ne_op, 2, opAssoc.LEFT),
                (and_op, 2, opAssoc.LEFT),
                (or_op, 2, opAssoc.LEFT),
            ]
        )
        
        # KQL operators
        pipe = Suppress("|")
        project_kw = CaselessKeyword("project")
        where_kw = CaselessKeyword("where")
        extend_kw = CaselessKeyword("extend")
        summarize_kw = CaselessKeyword("summarize")
        join_kw = CaselessKeyword("join")
        sort_kw = CaselessKeyword("sort") | CaselessKeyword("order")
        by_kw = CaselessKeyword("by")
        take_kw = CaselessKeyword("take") | CaselessKeyword("limit")
        distinct_kw = CaselessKeyword("distinct")
        kind_kw = CaselessKeyword("kind")
        on_kw = CaselessKeyword("on")
        desc_kw = CaselessKeyword("desc") | CaselessKeyword("descending")
        asc_kw = CaselessKeyword("asc") | CaselessKeyword("ascending")
        
        # Project clause
        project_column = Group(
            Opt(expr + Suppress("as") + identifier) | expr
        )
        project_list = delimitedList(project_column)
        project_clause = Group(
            Opt(CaselessKeyword("distinct")) + project_kw + project_list
        )
        
        # Where clause
        where_clause = Group(where_kw + expr)
        
        # Extend clause
        extend_column = Group(identifier + Suppress("=") + expr)
        extend_list = delimitedList(extend_column)
        extend_clause = Group(extend_kw + extend_list)
        
        # Summarize clause
        agg_function = function_call
        agg_list = delimitedList(Group(Opt(agg_function + Suppress("as") + identifier) | agg_function))
        group_by_list = Opt(delimitedList(column_ref) + by_kw)
        summarize_clause = Group(
            summarize_kw + agg_list + Opt(by_kw + group_by_list)
        )
        
        # Join clause
        join_kind = (
            CaselessKeyword("inner") | CaselessKeyword("leftouter") | CaselessKeyword("rightouter") |
            CaselessKeyword("fullouter") | CaselessKeyword("leftanti") | CaselessKeyword("rightanti") |
            CaselessKeyword("leftsemi") | CaselessKeyword("rightsemi")
        )
        join_condition = expr  # Simplified - real KQL uses $left and $right
        join_clause = Group(
            join_kw + Opt(kind_kw + Suppress("=") + join_kind) +
            Suppress("(") + identifier + Suppress(")") +
            Opt(on_kw + join_condition)
        )
        
        # Sort clause
        sort_column = Group(column_ref + Opt(desc_kw | asc_kw))
        sort_list = delimitedList(sort_column)
        sort_clause = Group(sort_kw + Opt(by_kw) + sort_list)
        
        # Take clause
        take_clause = Group(take_kw + number)
        
        # Distinct clause
        distinct_list = Opt(delimitedList(column_ref))
        distinct_clause = Group(distinct_kw + Opt(distinct_list))
        
        # Main query
        table_name = identifier
        query_clauses = Group(
            Opt(project_clause) +
            Opt(where_clause) +
            Opt(extend_clause) +
            Opt(summarize_clause) +
            Opt(join_clause) +
            Opt(sort_clause) +
            Opt(take_clause) +
            Opt(distinct_clause)
        )
        
        # Full query with comments support
        self.parser = (
            pythonStyleComment.suppress() |
            (table_name + ZeroOrMore(pipe + query_clauses))
        )
    
    def parse(self, kql_query: str) -> KQLQuery:
        """
        Parse a KQL query string into an AST.
        
        Args:
            kql_query: The KQL query string to parse
            
        Returns:
            KQLQuery AST object
            
        Raises:
            KQLParseError: If the query cannot be parsed
        """
        try:
            # Remove comments and normalize whitespace
            kql_query = self._preprocess_query(kql_query)
            
            # Parse the query
            result = self.parser.parseString(kql_query, parseAll=True)
            
            # Convert parse result to AST
            return self._build_ast(result)
            
        except ParseException as e:
            logger.error(f"Parse error: {e}")
            raise KQLParseError(
                f"Failed to parse KQL query: {str(e)}",
                position=e.loc
            )
        except Exception as e:
            logger.error(f"Unexpected error during parsing: {e}")
            raise KQLParseError(f"Unexpected error during parsing: {str(e)}")
    
    def _preprocess_query(self, query: str) -> str:
        """Preprocess the query string."""
        # Remove comments
        lines = []
        for line in query.split('\n'):
            # Remove single-line comments
            if '//' in line:
                line = line[:line.index('//')]
            lines.append(line.strip())
        
        # Join lines and normalize whitespace
        query = ' '.join(lines)
        
        # Normalize pipe operators
        query = query.replace('|', ' | ')
        
        return query.strip()
    
    def _build_ast(self, parse_result) -> KQLQuery:
        """Convert parse result to AST."""
        # Extract table name
        table_name = str(parse_result[0])
        query = KQLQuery(table_name=table_name)
        
        # Process clauses from parse result
        # This is a simplified implementation - a full version would parse all clauses properly
        # For production, we'll use a regex-based approach for more reliable parsing
        
        return query


class SimpleKQLParser:
    """
    A simpler, more practical KQL parser using regex and string parsing.
    This provides better reliability for common KQL patterns.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def parse(self, kql_query: str) -> KQLQuery:
        """
        Parse a KQL query string into an AST.
        
        Args:
            kql_query: The KQL query string to parse
            
        Returns:
            KQLQuery AST object
            
        Raises:
            KQLParseError: If the query cannot be parsed
        """
        original_query = kql_query
        try:
            # Store original for error reporting
            self._original_lines = original_query.split('\n')
            
            # Preprocess query
            kql_query = self._preprocess_query(kql_query)
            
            # Split by pipe operators
            parts = [p.strip() for p in kql_query.split('|')]
            if not parts:
                raise KQLParseError("Empty query", context="")
            
            # Validate table name
            table_name = parts[0].strip()
            if not table_name:
                raise KQLParseError(
                    "Missing table name",
                    context=parts[0][:50] if parts[0] else "",
                    clause="table reference"
                )
            
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_.]*$', table_name):
                raise KQLParseError(
                    f"Invalid table name: {table_name}",
                    context=table_name,
                    clause="table reference"
                )
            
            query = KQLQuery(table_name=table_name)
            
            # Process each clause
            for idx, part in enumerate(parts[1:], start=1):
                part = part.strip()
                if not part:
                    continue
                
                try:
                    # Determine clause type
                    clause_type = None
                    if part.lower().startswith('project'):
                        clause_type = 'project'
                        # Check if project is empty (just the keyword)
                        if part.lower().strip() == 'project' or len(part.split()) == 1:
                            raise KQLParseError(
                                "Project clause requires at least one column",
                                context=part,
                                clause=f"clause {idx + 1}"
                            )
                        query.project = self._parse_project(part)
                    elif part.lower().startswith('where'):
                        clause_type = 'where'
                        # Check if where is empty (just the keyword)
                        if part.lower().strip() == 'where' or len(part.split()) == 1:
                            raise KQLParseError(
                                "Where clause requires a condition",
                                context=part,
                                clause=f"clause {idx + 1}"
                            )
                        query.where = self._parse_where(part)
                    elif part.lower().startswith('extend'):
                        clause_type = 'extend'
                        # Check if extend is empty
                        if part.lower().strip() == 'extend' or len(part.split()) == 1:
                            raise KQLParseError(
                                "Extend clause requires at least one computed column",
                                context=part,
                                clause=f"clause {idx + 1}"
                            )
                        query.extend = self._parse_extend(part)
                    elif part.lower().startswith('summarize'):
                        clause_type = 'summarize'
                        # Check if summarize is empty
                        if part.lower().strip() == 'summarize' or len(part.split()) == 1:
                            raise KQLParseError(
                                "Summarize clause requires at least one aggregation",
                                context=part,
                                clause=f"clause {idx + 1}"
                            )
                        query.summarize = self._parse_summarize(part)
                    elif part.lower().startswith('join'):
                        clause_type = 'join'
                        query.join = self._parse_join(part)
                    elif part.lower().startswith('sort') or part.lower().startswith('order'):
                        clause_type = 'sort'
                        query.sort = self._parse_sort(part)
                    elif part.lower().startswith('take') or part.lower().startswith('limit'):
                        clause_type = 'take'
                        query.take = self._parse_take(part)
                    elif part.lower().startswith('distinct'):
                        clause_type = 'distinct'
                        query.distinct = self._parse_distinct(part)
                    else:
                        # Unknown clause type
                        raise KQLParseError(
                            f"Unknown clause type: {part.split()[0] if part.split() else 'empty'}",
                            context=part[:50],
                            clause=f"clause {idx + 1}"
                        )
                except KQLParseError:
                    raise
                except Exception as e:
                    # Wrap in KQLParseError with context
                    raise KQLParseError(
                        f"Error parsing clause: {str(e)}",
                        context=part[:50],
                        clause=f"clause {idx + 1}"
                    ) from e
            
            return query
            
        except KQLParseError:
            raise
        except Exception as e:
            self.logger.error(f"Parse error: {e}", exc_info=True)
            # Try to find line number
            line_num = None
            if hasattr(self, '_original_lines'):
                # Estimate line number from position if available
                pass
            
            raise KQLParseError(
                f"Failed to parse KQL query: {str(e)}",
                context=original_query[:100] if original_query else ""
            ) from e
    
    def _preprocess_query(self, query: str) -> str:
        """Preprocess the query string."""
        # Remove comments
        lines = []
        for line in query.split('\n'):
            if '//' in line:
                line = line[:line.index('//')]
            lines.append(line.strip())
        
        # Join and normalize
        query = ' '.join(lines)
        # Normalize multiple spaces
        query = re.sub(r'\s+', ' ', query)
        return query.strip()
    
    def _parse_project(self, clause: str) -> ProjectClause:
        """Parse project clause."""
        try:
            # Remove 'project' keyword
            content = re.sub(r'^\s*distinct\s+project\s+', '', clause, flags=re.IGNORECASE)
            content = re.sub(r'^\s*project\s+', '', content, flags=re.IGNORECASE)
            distinct = 'distinct' in clause.lower() and clause.lower().index('distinct') < clause.lower().index('project')
            
            if not content.strip():
                raise KQLParseError("Project clause requires at least one column", clause="project")
            
            columns = []
            # Split by comma, but respect quoted strings
            parts = self._split_by_comma(content)
            
            for part in parts:
                part = part.strip()
                if not part:
                    continue
                
                try:
                    # Check for alias (AS keyword) - handle both 'as' and 'AS'
                    alias_match = re.search(r'\s+as\s+([a-zA-Z_][a-zA-Z0-9_]*)', part, re.IGNORECASE)
                    if alias_match:
                        alias = alias_match.group(1)
                        expr_str = part[:alias_match.start()].strip()
                        expr = self._parse_expression(expr_str)
                        
                        # Set alias on the expression
                        if isinstance(expr, ColumnExpression):
                            expr.column.alias = alias
                        elif isinstance(expr, FunctionCall):
                            expr.alias = alias
                        elif isinstance(expr, BinaryExpression):
                            # Store alias as attribute for binary expressions
                            expr.alias = alias
                        # For other expression types, we'll handle it in the translator
                        columns.append(expr)
                    else:
                        expr = self._parse_expression(part)
                        columns.append(expr)
                except Exception as e:
                    raise KQLParseError(
                        f"Error parsing column in project: {str(e)}",
                        context=part,
                        clause="project"
                    ) from e
            
            if not columns:
                raise KQLParseError("Project clause has no valid columns", clause="project")
            
            return ProjectClause(columns=columns, distinct=distinct)
        except KQLParseError:
            raise
        except Exception as e:
            raise KQLParseError(f"Failed to parse project clause: {str(e)}", clause="project") from e
    
    def _parse_where(self, clause: str) -> WhereClause:
        """Parse where clause."""
        try:
            content = re.sub(r'^\s*where\s+', '', clause, flags=re.IGNORECASE)
            if not content.strip():
                raise KQLParseError("Where clause requires a condition", clause="where")
            condition = self._parse_expression(content)
            return WhereClause(condition=condition)
        except KQLParseError:
            raise
        except Exception as e:
            raise KQLParseError(f"Failed to parse where clause: {str(e)}", context=clause[:50], clause="where") from e
    
    def _parse_extend(self, clause: str) -> ExtendClause:
        """Parse extend clause."""
        content = re.sub(r'^\s*extend\s+', '', clause, flags=re.IGNORECASE)
        columns = []
        parts = self._split_by_comma(content)
        
        for part in parts:
            part = part.strip()
            if '=' in part:
                name, expr_str = part.split('=', 1)
                name = name.strip()
                expr = self._parse_expression(expr_str.strip())
                columns.append((name, expr))
        
        return ExtendClause(columns=columns)
    
    def _parse_summarize(self, clause: str) -> SummarizeClause:
        """Parse summarize clause."""
        content = re.sub(r'^\s*summarize\s+', '', clause, flags=re.IGNORECASE)
        
        # Check for 'by' keyword
        if ' by ' in content.lower():
            agg_part, group_part = content.rsplit(' by ', 1)
            group_columns = [ColumnReference(c.strip()) for c in self._split_by_comma(group_part)]
        else:
            agg_part = content
            group_columns = []
        
        # Parse aggregations
        aggregations = []
        parts = self._split_by_comma(agg_part)
        for part in parts:
            part = part.strip()
            if not part:
                continue
            
            # Check for alias with = (e.g., Total = sum(col1))
            alias_match = re.search(r'^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(.+)', part)
            if alias_match:
                alias = alias_match.group(1)
                func_str = alias_match.group(2).strip()
                func = self._parse_function_call(func_str)
                func.alias = alias
                aggregations.append(func)
            # Check for alias with AS (e.g., sum(col1) as Total)
            elif ' as ' in part.lower():
                func_str, alias = part.rsplit(' as ', 1)
                func = self._parse_function_call(func_str.strip())
                func.alias = alias.strip()
                aggregations.append(func)
            else:
                func = self._parse_function_call(part)
                aggregations.append(func)
        
        return SummarizeClause(aggregations=aggregations, group_by_columns=group_columns)
    
    def _parse_join(self, clause: str) -> JoinClause:
        """Parse join clause."""
        # Extract join kind
        kind_match = re.search(r'kind\s*=\s*(\w+)', clause, re.IGNORECASE)
        kind_str = kind_match.group(1).lower() if kind_match else 'inner'
        kind = JoinKind(kind_str)
        
        # Extract table name
        table_match = re.search(r'\((\w+)\)', clause)
        right_table = table_match.group(1) if table_match else ''
        
        # Extract ON condition (simplified)
        on_match = re.search(r'on\s+(.+)', clause, re.IGNORECASE)
        on_condition = self._parse_expression(on_match.group(1)) if on_match else None
        
        if on_condition is None:
            raise KQLParseError("Join clause must have an ON condition")
        
        return JoinClause(kind=kind, right_table=right_table, on_condition=on_condition)
    
    def _parse_sort(self, clause: str) -> SortClause:
        """Parse sort clause."""
        content = re.sub(r'^\s*(sort|order)\s+(by\s+)?', '', clause, flags=re.IGNORECASE)
        columns = []
        parts = self._split_by_comma(content)
        
        for part in parts:
            part = part.strip()
            direction = SortDirection.DESC if 'desc' in part.lower() else SortDirection.ASC
            # Remove direction keywords
            part = re.sub(r'\s+(asc|desc|ascending|descending)', '', part, flags=re.IGNORECASE)
            col = ColumnReference(part.strip())
            columns.append((col, direction))
        
        return SortClause(columns=columns)
    
    def _parse_take(self, clause: str) -> TakeClause:
        """Parse take clause."""
        try:
            content = re.sub(r'^\s*(take|limit)\s+', '', clause, flags=re.IGNORECASE)
            content = content.strip()
            if not content:
                raise KQLParseError("Take/limit clause requires a count", clause="take")
            try:
                count = int(content)
                if count < 0:
                    raise KQLParseError(f"Take/limit count must be non-negative, got: {count}", clause="take")
                if count == 0:
                    self.logger.warning("Take/limit count is 0, which may return no results")
                return TakeClause(count=count)
            except ValueError:
                raise KQLParseError(f"Invalid count in take/limit clause: {content}. Expected a number.", clause="take")
        except KQLParseError:
            raise
        except Exception as e:
            raise KQLParseError(f"Failed to parse take/limit clause: {str(e)}", clause="take") from e
    
    def _parse_distinct(self, clause: str) -> DistinctClause:
        """Parse distinct clause."""
        content = re.sub(r'^\s*distinct\s+', '', clause, flags=re.IGNORECASE)
        if not content.strip():
            return DistinctClause()
        
        columns = [ColumnReference(c.strip()) for c in self._split_by_comma(content)]
        return DistinctClause(columns=columns)
    
    def _parse_expression(self, expr_str: str) -> Expression:
        """Parse an expression with improved operator precedence."""
        expr_str = expr_str.strip()
        
        if not expr_str:
            raise KQLParseError("Empty expression", context=expr_str)
        
        # Handle parentheses first
        if expr_str.startswith('(') and expr_str.endswith(')'):
            # Check if it's a complete parenthesized expression
            paren_count = 0
            is_complete = True
            for i, char in enumerate(expr_str):
                if char == '(':
                    paren_count += 1
                elif char == ')':
                    paren_count -= 1
                    if paren_count == 0 and i < len(expr_str) - 1:
                        is_complete = False
                        break
            
            if is_complete:
                # Parse the inner expression
                return self._parse_expression(expr_str[1:-1])
        
        # Check for function call - look for pattern: identifier(
        # This should be checked before binary operators to handle function calls properly
        func_match = re.search(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(', expr_str)
        if func_match:
            func_name = func_match.group(1)
            func_start = func_match.start()
            
            # Check if this is a standalone function call (no operators before it)
            if func_start == 0 or not any(op in expr_str[:func_start] for op in ['+', '-', '*', '/', '==', '!=', '>', '<', '>=', '<=']):
                # Try to parse as function call
                try:
                    return self._parse_function_call(expr_str)
                except:
                    # If it fails, continue with normal expression parsing
                    pass
        
        # Check for binary operators in order of precedence
        # Logical operators (lowest precedence)
        for op in [' or ', ' OR ']:
            if op in expr_str:
                parts = self._split_by_operator(expr_str, op)
                if len(parts) == 2:
                    left = self._parse_expression(parts[0].strip())
                    right = self._parse_expression(parts[1].strip())
                    return BinaryExpression(operator='or', left=left, right=right)
        
        for op in [' and ', ' AND ']:
            if op in expr_str:
                parts = self._split_by_operator(expr_str, op)
                if len(parts) == 2:
                    left = self._parse_expression(parts[0].strip())
                    right = self._parse_expression(parts[1].strip())
                    return BinaryExpression(operator='and', left=left, right=right)
        
        # Comparison operators
        for op in ['==', '!=', '>=', '<=', '>', '<', '=']:
            if op in expr_str:
                # Make sure it's not part of another operator (e.g., !=)
                idx = expr_str.find(op)
                if idx > 0:
                    parts = [expr_str[:idx].strip(), expr_str[idx+len(op):].strip()]
                    if len(parts) == 2:
                        left = self._parse_expression(parts[0])
                        right = self._parse_expression(parts[1])
                        return BinaryExpression(operator=op, left=left, right=right)
        
        # Arithmetic operators
        for op in ['+', '-', '*', '/']:
            if op in expr_str:
                # Be careful with unary minus
                if op == '-' and expr_str.strip().startswith('-'):
                    # This might be a unary minus, skip it
                    continue
                parts = self._split_by_operator(expr_str, op)
                if len(parts) == 2:
                    left = self._parse_expression(parts[0].strip())
                    right = self._parse_expression(parts[1].strip())
                    return BinaryExpression(operator=op, left=left, right=right)
        
        # Check for function call (standalone)
        if '(' in expr_str and ')' in expr_str:
            return self._parse_function_call(expr_str)
        
        # Check for literal
        if expr_str.startswith("'") and expr_str.endswith("'"):
            # Handle escaped quotes
            value = expr_str[1:-1].replace("''", "'")
            return LiteralExpression(value, "string")
        elif expr_str.startswith('"') and expr_str.endswith('"'):
            value = expr_str[1:-1].replace('""', '"')
            return LiteralExpression(value, "string")
        elif expr_str.lower() in ['true', 'false']:
            return LiteralExpression(expr_str.lower() == 'true', "boolean")
        elif expr_str.lower() == 'null':
            return LiteralExpression(None, "null")
        elif re.match(r'^-?\d+\.?\d*$', expr_str):
            return LiteralExpression(float(expr_str) if '.' in expr_str else int(expr_str), "number")
        
        # Default to column reference
        # Validate column name
        if not re.match(r'^[a-zA-Z_$][a-zA-Z0-9_$.]*$', expr_str):
            raise KQLParseError(f"Invalid column name: {expr_str}", context=expr_str)
        
        return ColumnExpression(ColumnReference(expr_str))
    
    def _split_by_operator(self, expr_str: str, operator: str) -> List[str]:
        """Split expression by operator, respecting parentheses and quotes."""
        parts = []
        current = ""
        paren_count = 0
        in_quotes = False
        quote_char = None
        
        i = 0
        while i < len(expr_str):
            char = expr_str[i]
            
            # Handle quotes
            if char in ["'", '"'] and (i == 0 or expr_str[i-1] != '\\'):
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                elif char == quote_char:
                    in_quotes = False
                    quote_char = None
                current += char
            # Handle parentheses
            elif not in_quotes:
                if char == '(':
                    paren_count += 1
                    current += char
                elif char == ')':
                    paren_count -= 1
                    current += char
                # Check for operator
                elif paren_count == 0 and expr_str[i:i+len(operator)] == operator:
                    parts.append(current)
                    current = ""
                    i += len(operator) - 1  # Skip operator
                else:
                    current += char
            else:
                current += char
            
            i += 1
        
        if current:
            parts.append(current)
        
        return parts
    
    def _parse_function_call(self, func_str: str) -> FunctionCall:
        """Parse a function call."""
        func_str = func_str.strip()
        
        # Extract function name and arguments
        # Match: function_name(arg1, arg2, ...)
        match = re.match(r'([a-zA-Z_][a-zA-Z0-9_]*)\s*\((.*)\)', func_str)
        if not match:
            raise KQLParseError(f"Invalid function call: {func_str}")
        
        func_name = match.group(1)
        args_str = match.group(2).strip()
        
        # Parse arguments
        arguments = []
        if args_str:
            args = self._split_by_comma(args_str)
            for arg in args:
                arg = arg.strip()
                if arg:  # Skip empty arguments
                    arguments.append(self._parse_expression(arg))
        
        return FunctionCall(function_name=func_name, arguments=arguments)
    
    def _split_by_comma(self, text: str) -> List[str]:
        """Split text by comma, respecting quoted strings and parentheses."""
        parts = []
        current = ""
        in_quotes = False
        quote_char = None
        paren_count = 0
        
        for char in text:
            if char in ["'", '"'] and (not current or current[-1] != '\\'):
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                elif char == quote_char:
                    in_quotes = False
                    quote_char = None
                current += char
            elif char == '(' and not in_quotes:
                paren_count += 1
                current += char
            elif char == ')' and not in_quotes:
                paren_count -= 1
                current += char
            elif char == ',' and not in_quotes and paren_count == 0:
                parts.append(current.strip())
                current = ""
            else:
                current += char
        
        if current:
            parts.append(current.strip())
        
        return parts

