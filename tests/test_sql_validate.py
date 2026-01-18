"""Tests for SQL validation module."""
import pytest

from app.sql_validate import validate_sql


@pytest.fixture
def mock_schema_catalog():
    """Mock schema catalog for testing."""
    return {
        "dialect": "mysql",
        "tables": {
            "orders": {
                "columns": {
                    "id": {"type": "INT"},
                    "customer_id": {"type": "INT"},
                    "status": {"type": "VARCHAR"},
                    "created_at": {"type": "DATETIME"},
                    "completed_at": {"type": "DATETIME"},
                    "total_amount": {"type": "DECIMAL"},
                }
            },
            "customers": {
                "columns": {
                    "id": {"type": "INT"},
                    "country": {"type": "VARCHAR"},
                    "created_at": {"type": "DATETIME"},
                }
            },
        }
    }


def test_valid_simple_select(mock_schema_catalog):
    """Test valid simple SELECT query passes validation."""
    sql = """
        SELECT orders.id, orders.status, orders.total_amount
        FROM orders
        WHERE orders.status = 'completed'
        LIMIT 100
    """
    declared_tables = ["orders"]
    declared_columns = ["orders.id", "orders.status", "orders.total_amount"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is True
    assert len(result["errors"]) == 0
    assert result["policy"]["read_only"] is True
    assert result["policy"]["allowed_tables_only"] is True
    assert result["policy"]["allowed_columns_only"] is True
    assert result["policy"]["limit_enforced"] is True


def test_valid_aggregation_query(mock_schema_catalog):
    """Test valid aggregation query passes validation."""
    sql = """
        SELECT COUNT(orders.id) as order_count
        FROM orders
        WHERE orders.status = 'completed'
          AND orders.completed_at >= '2026-01-01'
          AND orders.completed_at < '2026-02-01'
        LIMIT 10
    """
    declared_tables = ["orders"]
    declared_columns = ["orders.id", "orders.status", "orders.completed_at"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is True
    assert len(result["errors"]) == 0


def test_reject_delete_statement(mock_schema_catalog):
    """Test DELETE statement is rejected."""
    sql = "DELETE FROM orders WHERE status = 'cancelled'"
    declared_tables = ["orders"]
    declared_columns = ["orders.status"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("must be a SELECT" in err for err in result["errors"])
    assert result["policy"]["read_only"] is False


def test_reject_multi_statement(mock_schema_catalog):
    """Test multi-statement SQL is rejected."""
    sql = """
        SELECT orders.id FROM orders LIMIT 10;
        DROP TABLE orders;
    """
    declared_tables = ["orders"]
    declared_columns = ["orders.id"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("Multiple statements" in err for err in result["errors"])


def test_reject_comments(mock_schema_catalog):
    """Test queries with comments are rejected."""
    sql = """
        SELECT orders.id -- this is a comment
        FROM orders
        LIMIT 10
    """
    declared_tables = ["orders"]
    declared_columns = ["orders.id"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("Comments" in err for err in result["errors"])


def test_reject_union(mock_schema_catalog):
    """Test UNION queries are rejected."""
    sql = """
        SELECT orders.id FROM orders LIMIT 10
        UNION
        SELECT customers.id FROM customers LIMIT 10
    """
    declared_tables = ["orders", "customers"]
    declared_columns = ["orders.id", "customers.id"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False


def test_reject_cte(mock_schema_catalog):
    """Test CTE (WITH clause) is rejected."""
    sql = """
        WITH completed_orders AS (
            SELECT * FROM orders WHERE status = 'completed'
        )
        SELECT * FROM completed_orders LIMIT 10
    """
    declared_tables = ["orders"]
    declared_columns = ["orders.id"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False


def test_reject_select_star(mock_schema_catalog):
    """Test SELECT * is rejected."""
    sql = "SELECT * FROM orders LIMIT 10"
    declared_tables = ["orders"]
    declared_columns = ["orders.id"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("SELECT *" in err for err in result["errors"])


def test_reject_unauthorized_table(mock_schema_catalog):
    """Test query with unauthorized table is rejected."""
    sql = "SELECT secret_data.value FROM secret_data LIMIT 10"
    declared_tables = ["secret_data"]
    declared_columns = ["secret_data.value"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("Unauthorized tables" in err for err in result["errors"])


def test_reject_unauthorized_column(mock_schema_catalog):
    """Test query with unauthorized column is rejected."""
    sql = "SELECT orders.id, orders.secret_field FROM orders LIMIT 10"
    declared_tables = ["orders"]
    declared_columns = ["orders.id", "orders.secret_field"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("Unauthorized columns" in err for err in result["errors"])


def test_reject_missing_limit(mock_schema_catalog):
    """Test query without LIMIT is rejected."""
    sql = "SELECT orders.id FROM orders WHERE orders.status = 'completed'"
    declared_tables = ["orders"]
    declared_columns = ["orders.id", "orders.status"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("LIMIT" in err for err in result["errors"])


def test_reject_excessive_limit(mock_schema_catalog, monkeypatch):
    """Test query with LIMIT exceeding MAX_LIMIT is rejected."""
    monkeypatch.setenv("MAX_LIMIT", "100")
    
    sql = "SELECT orders.id FROM orders LIMIT 500"
    declared_tables = ["orders"]
    declared_columns = ["orders.id"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("exceeds maximum" in err for err in result["errors"])


def test_reject_table_mismatch(mock_schema_catalog):
    """Test query with table mismatch between declared and parsed."""
    sql = "SELECT orders.id FROM orders LIMIT 10"
    declared_tables = ["customers"]  # Wrong table declared
    declared_columns = ["orders.id"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("do not match" in err for err in result["errors"])


def test_reject_undeclared_columns(mock_schema_catalog):
    """Test query using columns not declared by LLM."""
    sql = "SELECT orders.id, orders.status FROM orders LIMIT 10"
    declared_tables = ["orders"]
    declared_columns = ["orders.id"]  # Missing orders.status
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is False
    assert any("undeclared columns" in err for err in result["errors"])


def test_valid_join_query(mock_schema_catalog):
    """Test valid JOIN query passes validation."""
    sql = """
        SELECT orders.id, customers.country
        FROM orders
        JOIN customers ON orders.customer_id = customers.id
        WHERE orders.status = 'completed'
        LIMIT 50
    """
    declared_tables = ["orders", "customers"]
    declared_columns = ["orders.id", "orders.customer_id", "orders.status", "customers.id", "customers.country"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is True
    assert set(result["parsed_tables"]) == {"orders", "customers"}


def test_valid_count_star(mock_schema_catalog):
    """Test COUNT(*) is allowed."""
    sql = "SELECT COUNT(*) as total FROM orders WHERE orders.status = 'completed' LIMIT 1"
    declared_tables = ["orders"]
    declared_columns = ["orders.status"]
    
    result = validate_sql(sql, mock_schema_catalog, declared_tables, declared_columns)
    
    assert result["passed"] is True
