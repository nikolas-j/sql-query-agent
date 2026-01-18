"""Schema catalog loader and validator."""
import json
from pathlib import Path
from typing import Any


def load_schema_catalog() -> dict[str, Any]:
    """Load and validate the schema catalog JSON file."""
    catalog_path = Path(__file__).parent.parent / "schema_catalog.json"
    
    if not catalog_path.exists():
        raise FileNotFoundError(f"Schema catalog not found at {catalog_path}")
    
    with open(catalog_path, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    
    # Basic validation
    required_keys = ["dialect", "tables", "relationships", "business_definitions"]
    for key in required_keys:
        if key not in catalog:
            raise ValueError(f"Schema catalog missing required key: {key}")
    
    if not isinstance(catalog["tables"], dict):
        raise ValueError("Schema catalog 'tables' must be a dictionary")
    
    for table_name, table_def in catalog["tables"].items():
        if "columns" not in table_def:
            raise ValueError(f"Table {table_name} missing 'columns' definition")
        if not isinstance(table_def["columns"], dict):
            raise ValueError(f"Table {table_name} 'columns' must be a dictionary")
    
    return catalog


def get_allowed_tables(catalog: dict[str, Any]) -> set[str]:
    """Extract set of allowed table names from catalog."""
    return set(catalog["tables"].keys())


def get_allowed_columns(catalog: dict[str, Any], table: str) -> set[str]:
    """Extract set of allowed column names for a specific table."""
    if table not in catalog["tables"]:
        return set()
    return set(catalog["tables"][table]["columns"].keys())


def get_all_qualified_columns(catalog: dict[str, Any]) -> set[str]:
    """Get all fully-qualified column names (table.column) from catalog."""
    qualified_cols = set()
    for table_name, table_def in catalog["tables"].items():
        for col_name in table_def["columns"].keys():
            qualified_cols.add(f"{table_name}.{col_name}")
    return qualified_cols


def format_catalog_for_llm(catalog: dict[str, Any]) -> str:
    """Format schema catalog as a readable string for LLM context."""
    lines = [
        f"Database Dialect: {catalog['dialect']}",
        "",
        "TABLES AND COLUMNS:",
    ]
    
    for table_name, table_def in catalog["tables"].items():
        lines.append(f"\n{table_name}:")
        lines.append(f"  Description: {table_def.get('description', 'N/A')}")
        lines.append("  Columns:")
        for col_name, col_def in table_def["columns"].items():
            col_type = col_def.get("type", "?")
            col_desc = col_def.get("description", "")
            examples = col_def.get("examples", [])
            examples_str = f" (examples: {examples})" if examples else ""
            lines.append(f"    - {col_name} ({col_type}): {col_desc}{examples_str}")
    
    lines.append("\nRELATIONSHIPS:")
    for rel in catalog["relationships"]:
        lines.append(
            f"  - {rel['from_table']}.{rel['from_column']} → "
            f"{rel['to_table']}.{rel['to_column']}"
        )
    
    lines.append("\nBUSINESS DEFINITIONS:")
    for def_name, def_data in catalog["business_definitions"].items():
        lines.append(f"\n{def_name}:")
        lines.append(f"  {def_data.get('description', '')}")
        if "filters" in def_data:
            lines.append("  Filters:")
            for f in def_data["filters"]:
                lines.append(f"    - {f['column']} {f['op']} {f['value']}")
        if "date_column" in def_data:
            lines.append(f"  Date Column: {def_data['date_column']}")
    
    return "\n".join(lines)
