"""FastAPI application for SQL Query Agent."""
import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.openai_client import OpenAIClient
from app.planner import plan_question
from app.schema_catalog import load_schema_catalog
from app.sql_executor import execute_query, initialize_pool, close_pool
from app.sql_generator import generate_sql_from_plan
from app.sql_validate import validate_sql

# Load environment variables (override system env vars with .env file)
load_dotenv(override=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global state
app_state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting SQL Query Agent service...")
    
    # Validate required environment variables
    required_vars = ["OPENAI_API_KEY"]
    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")
    
    # Load schema catalog
    try:
        app_state["schema_catalog"] = load_schema_catalog()
        logger.info("Schema catalog loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load schema catalog: {e}")
        raise
    
    # Initialize OpenAI client
    try:
        app_state["openai_client"] = OpenAIClient()
        logger.info(f"OpenAI client initialized (model: {app_state['openai_client'].model})")
    except Exception as e:
        logger.error(f"Failed to initialize OpenAI client: {e}")
        raise
    
    # Initialize database connection pool
    try:
        initialize_pool()
    except Exception as e:
        logger.error(f"Failed to initialize database connection pool: {e}")
        raise
    
    logger.info("SQL Query Agent service started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down SQL Query Agent service...")
    close_pool()
    app_state.clear()


app = FastAPI(
    title="SQL Query Agent",
    description="Natural language to SQL query service with deterministic validation",
    version="1.0.0",
    lifespan=lifespan,
)


class QueryRequest(BaseModel):
    """Request body for SQL agent endpoint."""
    question: str = Field(
        ...,
        examples=["How many orders were completed in March 2026?"]
    )


class QueryResponse(BaseModel):
    """Response body for SQL agent endpoint."""
    question: str
    plan: dict
    draft: dict
    validation: dict


@app.post("/sql-agent", response_model=QueryResponse)
async def sql_agent(request: QueryRequest):
    """
    Process natural language question and return query plan, SQL draft, and validation.
    
    - **question**: Natural language analytics question
    
    Returns:
        - plan: Structured query plan (JSON)
        - draft: SQL query with explanation and metadata (JSON)
        - validation: Deterministic validation results
    
    Status codes:
        - 200: Validation passed
        - 400: Validation failed (returns plan + draft + validation details)
        - 502: LLM step failed (plan or SQL generation)
    """
    question = request.question.strip()
    
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    logger.info(f"Processing question: {question}")
    
    schema_catalog = app_state["schema_catalog"]
    openai_client = app_state["openai_client"]
    
    # Step 1: Generate plan
    try:
        plan = plan_question(question, schema_catalog, openai_client)
        logger.info(f"Plan generated: intent={plan.get('intent')}, metric={plan.get('metric', {}).get('name')}")
    except Exception as e:
        logger.error(f"Plan generation failed: {e}")
        raise HTTPException(
            status_code=502,
            detail=f"Plan generation failed: {str(e)}"
        )
    
    # Step 2: Generate SQL from plan
    try:
        draft = generate_sql_from_plan(question, plan, schema_catalog, openai_client)
        logger.info(f"SQL generated: {len(draft.get('sql', ''))} chars, tables={draft.get('tables_used')}")
    except Exception as e:
        logger.error(f"SQL generation failed: {e}")
        raise HTTPException(
            status_code=502,
            detail=f"SQL generation failed: {str(e)}"
        )
    
    # Step 3: Validate SQL deterministically
    try:
        validation = validate_sql(
            sql=draft["sql"],
            schema_catalog=schema_catalog,
            declared_tables=draft["tables_used"],
            declared_columns=draft["columns_used"],
        )
        logger.info(f"Validation completed: passed={validation['passed']}, errors={len(validation['errors'])}")
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Validation process failed: {str(e)}"
        )
    
    # Build response
    response_data = {
        "question": question,
        "plan": plan,
        "draft": draft,
        "validation": validation,
    }
    
    # Return 400 if validation failed, but include full response for debugging
    if not validation["passed"]:
        logger.warning(f"Validation failed: {validation['errors']}")
        return JSONResponse(
            status_code=400,
            content=response_data
        )
    
    logger.info("Query processed successfully")
    return response_data


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "schema_loaded": "schema_catalog" in app_state,
        "openai_ready": "openai_client" in app_state,
    }


class ExecuteQueryRequest(BaseModel):
    """Request model for query execution."""
    sql: str = Field(
        ...,
        examples=["SELECT country FROM customers LIMIT 5"]
    )


@app.post("/execute-sql")
async def execute_sql_endpoint(request: ExecuteQueryRequest):
    """
    Execute a SQL query and return the results.
    
    Args:
        request: Contains the SQL query to execute
        
    Returns:
        Query results with columns, rows, and row count
    """
    try:
        logger.info(f"Executing SQL query: {request.sql[:100]}...")
        
        # First pass: validate without declared tables/columns to extract them
        initial_validation = validate_sql(
            request.sql,
            app_state["schema_catalog"],
            [],
            []
        )
        
        # Second pass: validate with extracted tables/columns
        validation_result = validate_sql(
            request.sql,
            app_state["schema_catalog"],
            initial_validation.get("parsed_tables", []),
            initial_validation.get("parsed_columns", [])
        )
        
        if not validation_result["passed"]:
            logger.warning(f"SQL validation failed: {validation_result['errors']}")
            raise HTTPException(
                status_code=400,
                detail=f"SQL validation failed: {', '.join(validation_result['errors'])}"
            )
        
        # Execute the validated query
        result = execute_query(request.sql)
        logger.info(f"Query executed successfully, returned {result['row_count']} rows")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Query execution failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Query execution failed: {str(e)}"
        )


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "SQL Query Agent",
        "version": "1.0.0",
        "endpoints": {
            "POST /sql-agent": "Process natural language question",
            "POST /execute-sql": "Execute SQL query and return results",
            "GET /health": "Health check",
        }
    }
