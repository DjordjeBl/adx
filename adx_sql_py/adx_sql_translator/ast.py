"""
Abstract Syntax Tree (AST) definitions for KQL queries.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Union, Dict, Any
from enum import Enum


class JoinKind(Enum):
    """Types of joins in KQL."""
    INNER = "inner"
    LEFT = "leftouter"
    RIGHT = "rightouter"
    FULL = "fullouter"
    LEFT_ANTI = "leftanti"
    RIGHT_ANTI = "rightanti"
    LEFT_SEMI = "leftsemi"
    RIGHT_SEMI = "rightsemi"


class SortDirection(Enum):
    """Sort direction."""
    ASC = "asc"
    DESC = "desc"


@dataclass
class ColumnReference:
    """Reference to a column."""
    name: str
    alias: Optional[str] = None
    table_alias: Optional[str] = None

    def __str__(self):
        if self.table_alias:
            return f"{self.table_alias}.{self.name}"
        return self.name


@dataclass
class Expression:
    """Base class for expressions."""
    pass


@dataclass
class LiteralExpression(Expression):
    """Literal value expression."""
    value: Union[str, int, float, bool, None]
    value_type: str  # 'string', 'number', 'boolean', 'null'

    def __str__(self):
        if self.value_type == 'string':
            return f"'{self.value}'"
        elif self.value_type == 'null':
            return 'NULL'
        return str(self.value)


@dataclass
class ColumnExpression(Expression):
    """Column reference expression."""
    column: ColumnReference

    def __str__(self):
        return str(self.column)


@dataclass
class BinaryExpression(Expression):
    """Binary operation expression."""
    operator: str  # '==', '!=', '>', '<', '>=', '<=', '+', '-', '*', '/', 'and', 'or'
    left: Expression
    right: Expression

    def __str__(self):
        op_map = {
            '==': '=',
            '!=': '!=',
            'and': 'AND',
            'or': 'OR',
        }
        op = op_map.get(self.operator, self.operator)
        return f"({self.left} {op} {self.right})"


@dataclass
class FunctionCall(Expression):
    """Function call expression."""
    function_name: str
    arguments: List[Expression] = field(default_factory=list)
    alias: Optional[str] = None

    def __str__(self):
        args_str = ", ".join(str(arg) for arg in self.arguments)
        return f"{self.function_name}({args_str})"


@dataclass
class ProjectClause:
    """Project clause (SELECT columns)."""
    columns: List[Union[ColumnReference, FunctionCall, Expression]]
    distinct: bool = False


@dataclass
class WhereClause:
    """Where clause (filtering)."""
    condition: Expression


@dataclass
class ExtendClause:
    """Extend clause (computed columns)."""
    columns: List[tuple]  # List of (name, expression) tuples


@dataclass
class SummarizeClause:
    """Summarize clause (GROUP BY with aggregations)."""
    aggregations: List[FunctionCall]
    group_by_columns: List[ColumnReference]


@dataclass
class JoinClause:
    """Join clause."""
    kind: JoinKind
    right_table: str
    on_condition: Expression
    right_table_alias: Optional[str] = None


@dataclass
class SortClause:
    """Sort clause (ORDER BY)."""
    columns: List[tuple]  # List of (column, direction) tuples


@dataclass
class TakeClause:
    """Take/Limit clause."""
    count: int


@dataclass
class DistinctClause:
    """Distinct clause."""
    columns: Optional[List[ColumnReference]] = None


@dataclass
class KQLQuery:
    """Complete KQL query AST."""
    table_name: str
    table_alias: Optional[str] = None
    project: Optional[ProjectClause] = None
    where: Optional[WhereClause] = None
    extend: Optional[ExtendClause] = None
    summarize: Optional[SummarizeClause] = None
    join: Optional[JoinClause] = None
    sort: Optional[SortClause] = None
    take: Optional[TakeClause] = None
    distinct: Optional[DistinctClause] = None
    subqueries: List['KQLQuery'] = field(default_factory=list)

