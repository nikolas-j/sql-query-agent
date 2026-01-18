"""Deterministic SQL validation using AST parsing (non-LLM)."""
import os
from typing import Any

import sqlglot
from sqlglot import exp


# Allowed SQL clause types for MVP
ALLOWED_NODE_TYPES = {
    exp.Select,
    exp.From,
    exp.Join,
    exp.Where,
    exp.Group,
    exp.Having,
    exp.Order,
    exp.Limit,
    exp.Offset,
    exp.Column,
    exp.Table,
    exp.Identifier,
    exp.Alias,
    exp.And,
    exp.Or,
    exp.Not,
    exp.EQ,
    exp.NEQ,
    exp.GT,
    exp.GTE,
    exp.LT,
    exp.LTE,
    exp.In,
    exp.Is,
    exp.Like,
    exp.Between,
    exp.Add,
    exp.Sub,
    exp.Mul,
    exp.Div,
    exp.Mod,
    exp.Literal,
    exp.Null,
    exp.Boolean,
    exp.Star,  # Will reject SELECT * separately
    exp.Count,
    exp.Sum,
    exp.Avg,
    exp.Min,
    exp.Max,
    exp.Cast,
    exp.Case,
    exp.If,
    exp.Coalesce,
    exp.Anonymous,  # For some MySQL functions
    exp.Paren,
    exp.Distinct,
}

# Forbidden statement types (DML/DDL)
FORBIDDEN_STATEMENT_TYPES = {
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Create,
    exp.Alter,
    exp.Merge,
    exp.Union,
    exp.Intersect,
    exp.Except,
    exp.With,  # CTE
}


def validate_sql(
    sql: str,
    schema_catalog: dict[str, Any],
    declared_tables: list[str],
    declared_columns: list[str],
) -> dict[str, Any]:
    """
    Validate SQL query against policy using deterministic AST parsing.
    
    Args:
        sql: SQL query string to validate
        schema_catalog: Schema catalog with allowed tables/columns
        declared_tables: Tables the LLM claims to use
        declared_columns: Columns the LLM claims to use (qualified names)
    
    Returns:
        Validation result dict with:
            - passed: bool
            - errors: list of error messages
            - parsed_tables: list of tables found in AST
            - parsed_columns: list of columns found in AST
            - policy: dict of individual policy check results
    """
    max_limit = int(os.getenv("MAX_LIMIT", "500"))
    
    result = {
        "passed": False,
        "errors": [],
        "parsed_tables": [],
        "parsed_columns": [],
        "policy": {
            "read_only": False,
            "single_statement": False,
            "allowed_clauses_only": False,
            "allowed_tables_only": False,
            "allowed_columns_only": False,
            "limit_enforced": False,
        }
    }
    
    # Early reject: check for multi-statement or dangerous comment patterns
    if ";" in sql.strip().rstrip(";"):
        result["errors"].append("Multiple statements detected (semi-colon found mid-query)")
        return result
    
    if "--" in sql or "/*" in sql:
        result["errors"].append("Comments are not allowed in SQL queries")
        return result
    
    # Parse SQL
    try:
        parsed = sqlglot.parse_one(sql, read="mysql")
    except Exception as e:
        result["errors"].append(f"SQL parsing failed: {str(e)}")
        return result
    
    # Policy 1: Must be a single SELECT statement
    if not isinstance(parsed, exp.Select):
        result["errors"].append(f"Query must be a SELECT statement, got {type(parsed).__name__}")
        return result
    
    result["policy"]["single_statement"] = True
    result["policy"]["read_only"] = True
    
    # Policy 2: Check for forbidden statement types in AST
    forbidden_found = []
    for node in parsed.walk():
        node_type = type(node)
        if node_type in FORBIDDEN_STATEMENT_TYPES:
            forbidden_found.append(node_type.__name__)
    
    if forbidden_found:
        result["errors"].append(f"Forbidden statement types: {', '.join(set(forbidden_found))}")
        result["policy"]["read_only"] = False
        return result
    
    # Policy 3: Check for disallowed clause types
    disallowed_nodes = []
    for node in parsed.walk():
        node_type = type(node)
        # Allow ALLOWED_NODE_TYPES and ignore descendants
        if node_type not in ALLOWED_NODE_TYPES:
            # Some types like Function might be ok, but let's be strict for MVP
            # Anonymous functions might be MySQL-specific, allow cautiously
            if node_type.__name__ not in ["Func", "Anonymous", "Window"]:
                if not issubclass(node_type, (exp.Condition, exp.Predicate, exp.Binary, exp.Unary)):
                    disallowed_nodes.append(node_type.__name__)
    
    if disallowed_nodes:
        unique_disallowed = list(set(disallowed_nodes))
        result["errors"].append(f"Disallowed SQL constructs: {', '.join(unique_disallowed)}")
        return result
    
    result["policy"]["allowed_clauses_only"] = True
    
    # Policy 4: Extract tables and validate against catalog
    tables_found = set()
    for table_node in parsed.find_all(exp.Table):
        table_name = table_node.name
        if table_name:
            tables_found.add(table_name)
    
    result["parsed_tables"] = sorted(list(tables_found))
    
    allowed_tables = set(schema_catalog["tables"].keys())
    invalid_tables = tables_found - allowed_tables
    
    if invalid_tables:
        result["errors"].append(f"Unauthorized tables: {', '.join(invalid_tables)}")
        return result
    
    result["policy"]["allowed_tables_only"] = True
    
    # Policy 5: Extract columns and validate
    columns_found = set()
    
    # Check for SELECT *
    for star_node in parsed.find_all(exp.Star):
        # Allow COUNT(*) but reject SELECT *
        parent = star_node.parent
        if not isinstance(parent, exp.Count):
            result["errors"].append("SELECT * is not allowed; explicitly list all columns")
            return result
    
    # Extract column references
    for col_node in parsed.find_all(exp.Column):
        table = col_node.table
        col_name = col_node.name
        
        if table and col_name:
            qualified = f"{table}.{col_name}"
            columns_found.add(qualified)
        elif col_name:
            # Unqualified column - try to resolve
            # For MVP, we could reject or try to match against any table
            # Let's be strict: reject ambiguous columns if multiple tables
            if len(tables_found) > 1:
                result["errors"].append(f"Ambiguous column '{col_name}' - must qualify with table name")
                return result
            elif len(tables_found) == 1:
                table_name = list(tables_found)[0]
                qualified = f"{table_name}.{col_name}"
                columns_found.add(qualified)
            else:
                result["errors"].append(f"Cannot resolve column '{col_name}' without table context")
                return result
    
    result["parsed_columns"] = sorted(list(columns_found))
    
    # Validate columns against catalog
    invalid_columns = []
    for qual_col in columns_found:
        table, col = qual_col.split(".", 1)
        if table in allowed_tables:
            allowed_cols = set(schema_catalog["tables"][table]["columns"].keys())
            if col not in allowed_cols:
                invalid_columns.append(qual_col)
        else:
            invalid_columns.append(qual_col)
    
    if invalid_columns:
        result["errors"].append(f"Unauthorized columns: {', '.join(invalid_columns)}")
        return result
    
    result["policy"]["allowed_columns_only"] = True
    
    # Policy 6: LIMIT enforcement
    limit_node = parsed.find(exp.Limit)
    if not limit_node:
        result["errors"].append("Query must include a LIMIT clause")
        return result
    
    # Extract limit value
    limit_expr = limit_node.expression
    if isinstance(limit_expr, exp.Literal):
        try:
            limit_val = int(limit_expr.this)
            if limit_val > max_limit:
                result["errors"].append(f"LIMIT {limit_val} exceeds maximum allowed {max_limit}")
                return result
            result["policy"]["limit_enforced"] = True
        except (ValueError, AttributeError):
            result["errors"].append("LIMIT value must be a numeric literal")
            return result
    else:
        result["errors"].append("LIMIT must be a constant integer")
        return result
    
    # Policy 7: Cross-check declared vs parsed
    declared_tables_set = set(declared_tables)
    parsed_tables_set = set(result["parsed_tables"])
    
    if declared_tables_set != parsed_tables_set:
        result["errors"].append(
            f"Declared tables {declared_tables} do not match parsed tables {result['parsed_tables']}"
        )
        return result
    
    declared_columns_set = set(declared_columns)
    parsed_columns_set = set(result["parsed_columns"])
    
    # Allow declared columns to be a subset or equal (LLM might list more for clarity)
    # But parsed columns should not have extras beyond declared
    extra_parsed = parsed_columns_set - declared_columns_set
    if extra_parsed:
        result["errors"].append(
            f"Query uses undeclared columns: {', '.join(extra_parsed)}"
        )
        return result
    
    # All checks passed
    result["passed"] = True
    return result
