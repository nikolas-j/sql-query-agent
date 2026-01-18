"""SQL generation from query plan using LLM with structured outputs."""
from typing import Any

from app.openai_client import OpenAIClient
from app.schema_catalog import format_catalog_for_llm


# JSON Schema for SQL draft output (strict mode)
SQL_DRAFT_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "sql_draft",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "Complete SQL query in MySQL dialect"
                },
                "explanation": {
                    "type": "string",
                    "description": "2-6 sentence explanation of what the query does"
                },
                "tables_used": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of table names referenced in the query"
                },
                "columns_used": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of fully-qualified column names (table.column)"
                },
                "assumptions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Assumptions made during SQL generation"
                }
            },
            "required": ["sql", "explanation", "tables_used", "columns_used", "assumptions"],
            "additionalProperties": False
        }
    }
}


SQL_GENERATION_PROMPT_TEMPLATE = """You are a SQL generation assistant for MySQL analytics queries.

Your task: Generate a MySQL SELECT query based on the provided plan.

SCHEMA:
{schema}

QUERY PLAN:
{plan}

ORIGINAL QUESTION: {question}

RULES:
1. Target MySQL dialect
2. MUST be read-only SELECT statement
3. MUST explicitly list all selected columns (NO "SELECT *")
4. MUST include LIMIT clause (use LIMIT 500 for non-aggregated, LIMIT 100 for aggregated results)
5. Use business definition for "completed_orders": orders.status='completed' AND orders.completed_at IS NOT NULL
6. Use time window boundaries from the plan exactly as specified
7. Prefer single query (no CTEs, no subqueries unless absolutely necessary)
8. For comparisons, you may use CASE expressions or separate aggregations

RESPONSE REQUIREMENTS:
- sql: Complete, executable MySQL query
- explanation: Explain what the query calculates, which tables/columns are used, and how "completed orders" is defined
- tables_used: List exact table names referenced (e.g., ["orders"])
- columns_used: List exact qualified column names (e.g., ["orders.id", "orders.status", "orders.completed_at"])
- assumptions: Any assumptions or interpretation decisions

Generate the SQL query as JSON.
"""


def generate_sql_from_plan(
    question: str,
    plan: dict[str, Any],
    schema_catalog: dict[str, Any],
    openai_client: OpenAIClient,
) -> dict[str, Any]:
    """
    Generate SQL query and explanation from a query plan.
    
    Args:
        question: Original user question
        plan: Structured query plan from planner
        schema_catalog: Loaded schema catalog
        openai_client: Configured OpenAI client
    
    Returns:
        SQL draft dict with sql, explanation, tables_used, columns_used, assumptions
    
    Raises:
        RuntimeError: If LLM call fails
    """
    import json
    
    schema_text = format_catalog_for_llm(schema_catalog)
    plan_text = json.dumps(plan, indent=2)
    
    prompt = SQL_GENERATION_PROMPT_TEMPLATE.format(
        schema=schema_text,
        plan=plan_text,
        question=question,
    )
    
    messages = [
        {
            "role": "system",
            "content": "You are a precise SQL query generator for MySQL. Always output valid JSON matching the provided schema."
        },
        {
            "role": "user",
            "content": prompt
        }
    ]
    
    draft = openai_client.create_structured_completion(
        messages=messages,
        response_format=SQL_DRAFT_SCHEMA,
        temperature=0.2,
    )
    
    return draft
