"""Query planning with LLM using structured outputs."""
from datetime import datetime
from typing import Any

from app.openai_client import OpenAIClient
from app.schema_catalog import format_catalog_for_llm


# JSON Schema for plan output (strict mode)
PLAN_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "query_plan",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "enum": [
                        "compare_metric_over_time",
                        "single_metric",
                        "grouped_metric",
                        "trend_analysis"
                    ],
                    "description": "High-level intent of the query"
                },
                "metric": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "enum": [
                                "completed_orders",
                                "total_revenue",
                                "order_count",
                                "customer_count"
                            ],
                            "description": "Business metric to calculate"
                        },
                        "aggregation": {
                            "type": "string",
                            "enum": ["count", "sum", "avg", "min", "max"],
                            "description": "SQL aggregation function"
                        }
                    },
                    "required": ["name", "aggregation"],
                    "additionalProperties": False
                },
                "time_windows": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "label": {
                                "type": "string",
                                "description": "Human-readable label for this time period"
                            },
                            "start_date": {
                                "type": "string",
                                "description": "Start date in YYYY-MM-DD format"
                            },
                            "end_date": {
                                "type": "string",
                                "description": "End date (exclusive) in YYYY-MM-DD format"
                            }
                        },
                        "required": ["label", "start_date", "end_date"],
                        "additionalProperties": False
                    },
                    "description": "Time periods for filtering or comparison"
                },
                "comparison": {
                    "type": ["object", "null"],
                    "properties": {
                        "type": {
                            "type": "string",
                            "enum": ["difference", "percent_change", "ratio"],
                            "description": "Type of comparison calculation"
                        },
                        "base_label": {
                            "type": "string",
                            "description": "Label of the baseline time window"
                        },
                        "compare_label": {
                            "type": "string",
                            "description": "Label of the comparison time window"
                        }
                    },
                    "required": ["type", "base_label", "compare_label"],
                    "additionalProperties": False
                },
                "group_by": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Columns to group by (empty for MVP)"
                },
                "assumptions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of assumptions made during planning"
                }
            },
            "required": [
                "intent",
                "metric",
                "time_windows",
                "comparison",
                "group_by",
                "assumptions"
            ],
            "additionalProperties": False
        }
    }
}


PLANNING_PROMPT_TEMPLATE = """You are a query planning assistant for an analytics database.

Your task: Analyze the user's question and create a structured query plan.

CURRENT DATE: {current_date}

SCHEMA:
{schema}

BUSINESS DEFINITIONS:
- "completed_orders" means: orders.status='completed' AND orders.completed_at IS NOT NULL
- Use orders.completed_at as the date column for time filtering on completed orders
- "total_revenue" means: SUM(orders.total_amount) for completed orders only

RULES:
1. If the user mentions "this month" or "this March" without a year, assume year {current_year}
2. For month comparisons, determine exact date boundaries (e.g., January = 2026-01-01 to 2026-02-01)
3. Clearly identify the metric and aggregation type
4. List all assumptions explicitly (e.g., "Assumed year 2026 for 'this March'")
5. Use the "completed_orders" business definition when the user asks about completed orders

USER QUESTION: {question}

Create a query plan as JSON.
"""


def plan_question(
    question: str,
    schema_catalog: dict[str, Any],
    openai_client: OpenAIClient,
) -> dict[str, Any]:
    """
    Generate a structured query plan from a natural language question.
    
    Args:
        question: User's natural language query
        schema_catalog: Loaded schema catalog dict
        openai_client: Configured OpenAI client
    
    Returns:
        Plan dict matching PLAN_SCHEMA
    
    Raises:
        RuntimeError: If LLM call fails
    """
    current_date = datetime.now().strftime("%Y-%m-%d")
    current_year = datetime.now().year
    
    schema_text = format_catalog_for_llm(schema_catalog)
    
    prompt = PLANNING_PROMPT_TEMPLATE.format(
        current_date=current_date,
        current_year=current_year,
        schema=schema_text,
        question=question,
    )
    
    messages = [
        {
            "role": "system",
            "content": "You are a precise query planning assistant. Always output valid JSON matching the provided schema."
        },
        {
            "role": "user",
            "content": prompt
        }
    ]
    
    plan = openai_client.create_structured_completion(
        messages=messages,
        response_format=PLAN_SCHEMA,
        temperature=0.3,
    )
    
    return plan
