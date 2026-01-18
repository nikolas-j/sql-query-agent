#!/usr/bin/env python3
"""CLI tool for executing SQL queries against the database."""
import argparse
import json
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv

from app.sql_executor import execute_query

# Load environment variables
load_dotenv(override=True)


def format_table(columns: list[str], rows: list[tuple]) -> str:
    """Format query results as a table."""
    if not columns or not rows:
        return "No results"
    
    # Calculate column widths
    widths = [len(col) for col in columns]
    for row in rows:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(str(value)))
    
    # Create separator
    separator = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    
    # Create header
    header = "| " + " | ".join(col.ljust(widths[i]) for i, col in enumerate(columns)) + " |"
    
    # Create rows
    table_rows = []
    for row in rows:
        table_row = "| " + " | ".join(str(val).ljust(widths[i]) for i, val in enumerate(row)) + " |"
        table_rows.append(table_row)
    
    # Combine
    result = [separator, header, separator]
    result.extend(table_rows)
    result.append(separator)
    
    return "\n".join(result)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Execute SQL queries against the database"
    )
    parser.add_argument(
        "sql",
        help="SQL query to execute (or use --file to read from file)"
    )
    parser.add_argument(
        "--file",
        "-f",
        action="store_true",
        help="Read SQL from file instead of command line argument"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON instead of formatted table"
    )
    
    args = parser.parse_args()
    
    # Get SQL query
    if args.file:
        try:
            with open(args.sql, "r") as f:
                sql = f.read()
        except FileNotFoundError:
            print(f"Error: File '{args.sql}' not found", file=sys.stderr)
            sys.exit(1)
    else:
        sql = args.sql
    
    # Execute query
    try:
        result = execute_query(sql)
        
        if args.json:
            # Output as JSON
            print(json.dumps(result, indent=2, default=str))
        else:
            # Output as formatted table
            print(f"\nQuery: {sql}\n")
            print(format_table(result["columns"], result["rows"]))
            print(f"\n{result['row_count']} row(s) returned\n")
            
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
