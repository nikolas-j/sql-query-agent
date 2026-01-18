# SQL Query Agent

Natural language to validated SQL queries using OpenAI + deterministic AST validation.

## Example Input & Model Output

**Input Question:**
```
How many orders were completed in March 2026?
```

**Model SQL Output:**
```sql
SELECT COUNT(orders.id) AS completed_orders_count
FROM orders
WHERE orders.status = 'completed'
  AND orders.completed_at IS NOT NULL
  AND orders.completed_at >= '2026-03-01'
  AND orders.completed_at < '2026-04-01'
LIMIT 100;
```

## How It Works

The agent converts natural language questions into safe, validated SQL queries through a multi-layered process:

1. **Database Metadata**: The agent has complete knowledge of your database schema via `schema_catalog.json`, which defines all tables, columns, data types, and relationships. This ensures queries reference only valid database objects.

2. **Two-Step SQL-Query Construction**:
   - **Planning**: First LLM call analyzes the question and creates a structured plan (intent, required metrics, tables, columns)
   - **SQL Generation**: Second LLM call converts the plan into executable SQL using the schema context

3. **Guardrails**:
   - **System Prompts**: Guide the LLM to generate safe, read-only queries following best practices
   - **Hard Validation**: Deterministic AST parsing with sqlglot enforces:
     - Valid JSON structure from LLM responses
     - Syntactically correct SQL
     - Only allowed tables/columns from schema catalog
     - Only permitted SQL clauses (SELECT, WHERE, JOIN, GROUP BY, ORDER BY, LIMIT)
     - Read-only queries only (no INSERT, UPDATE, DELETE, DROP, etc.)
     - Execution via read-only database user

4. **Simple FastAPI Endpoints**:
   - `/sql-agent`: Natural language → validated SQL
   - `/execute-sql`: Direct SQL execution with validation for demoing

## Quick Start

**Prerequisites:** Docker, Python 3.11+, OpenAI API key, MySQL

### 1. Environment Setup
```bash
cp .env.example .env
# Edit .env and add: OPENAI_API_KEY=sk-your-key-here
```

### 2. Install uv
```bash
pip install uv
```

### 3. Start Database
```bash
# Ensure Docker Desktop is running first, then:
docker compose up -d
```

### 4. Run API
```bash
uv run uvicorn app.main:app --reload
```

API available at `http://localhost:8000`

### 5. Test
```powershell
Invoke-RestMethod -Uri http://localhost:8000/sql-agent -Method Post -ContentType "application/json" -Body '{"question": "How many orders were completed in March 2026?"}'
```

## Execute SQL Queries

### API Endpoint
Execute a SQL query directly and get results:
```powershell
Invoke-RestMethod -Uri http://localhost:8000/execute-sql -Method Post -ContentType "application/json" -Body '{"sql": "SELECT COUNT(*) as order_count FROM orders WHERE status = 'completed' LIMIT 100"}'
```

### CLI Tool
Execute queries from the command line:
```bash
# Execute a query
uv run python cli.py "SELECT * FROM customers LIMIT 5"

# Output as JSON
uv run python cli.py --json "SELECT COUNT(*) FROM orders LIMIT 5"

# Read query from file
uv run python cli.py --file query.sql
```

## Environment Variables

Required in `.env`:
```
OPENAI_API_KEY=sk-your-key-here
```

Optional (defaults provided):
```
OPENAI_MODEL=gpt-4o-2024-08-06
MYSQL_HOST=localhost
MYSQL_PORT=3307
MAX_LIMIT=500
```

## Run tests

In project root:

```bash
uv run pytest
```


## Limitations

- Current version works on small table and column counts. Further tool calls or logic required to more accurately fetch relevant columns.

## Extending

- Question ambiquity flag when the user question is ambiquous and cannot be deterministically answered based on the data
- Result evaluation score
- Ability to manually enter allowed tables and columns
- Tool calls for questions needing multiple queries or columns for answers or subqueries
- Analysis agent for executing the SQL query and presenting findings from data




