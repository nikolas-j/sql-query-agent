"""Tests for schema catalog module."""
import json
from pathlib import Path

import pytest

from app.schema_catalog import (
    get_all_qualified_columns,
    get_allowed_columns,
    get_allowed_tables,
    load_schema_catalog,
)


def test_load_schema_catalog():
    """Test schema catalog loads successfully."""
    catalog = load_schema_catalog()
    
    assert catalog is not None
    assert "dialect" in catalog
    assert "tables" in catalog
    assert "relationships" in catalog
    assert "business_definitions" in catalog
    assert catalog["dialect"] == "mysql"


def test_schema_catalog_has_required_tables():
    """Test schema catalog contains expected tables."""
    catalog = load_schema_catalog()
    
    tables = catalog["tables"]
    assert "orders" in tables
    assert "customers" in tables
    assert "order_items" in tables


def test_schema_catalog_table_structure():
    """Test each table has proper structure."""
    catalog = load_schema_catalog()
    
    for table_name, table_def in catalog["tables"].items():
        assert "columns" in table_def, f"Table {table_name} missing columns"
        assert isinstance(table_def["columns"], dict)
        
        for col_name, col_def in table_def["columns"].items():
            assert "type" in col_def, f"Column {table_name}.{col_name} missing type"
            assert "description" in col_def, f"Column {table_name}.{col_name} missing description"


def test_get_allowed_tables():
    """Test get_allowed_tables returns correct set."""
    catalog = load_schema_catalog()
    tables = get_allowed_tables(catalog)
    
    assert isinstance(tables, set)
    assert "orders" in tables
    assert "customers" in tables
    assert "order_items" in tables


def test_get_allowed_columns():
    """Test get_allowed_columns returns correct columns for a table."""
    catalog = load_schema_catalog()
    
    orders_cols = get_allowed_columns(catalog, "orders")
    assert isinstance(orders_cols, set)
    assert "id" in orders_cols
    assert "status" in orders_cols
    assert "completed_at" in orders_cols
    
    customers_cols = get_allowed_columns(catalog, "customers")
    assert "id" in customers_cols
    assert "country" in customers_cols


def test_get_allowed_columns_invalid_table():
    """Test get_allowed_columns returns empty set for invalid table."""
    catalog = load_schema_catalog()
    cols = get_allowed_columns(catalog, "nonexistent_table")
    
    assert isinstance(cols, set)
    assert len(cols) == 0


def test_get_all_qualified_columns():
    """Test get_all_qualified_columns returns fully qualified names."""
    catalog = load_schema_catalog()
    qualified = get_all_qualified_columns(catalog)
    
    assert isinstance(qualified, set)
    assert "orders.id" in qualified
    assert "orders.status" in qualified
    assert "customers.country" in qualified
    assert "order_items.product" in qualified


def test_business_definitions_exist():
    """Test business definitions are present."""
    catalog = load_schema_catalog()
    business_defs = catalog["business_definitions"]
    
    assert "completed_orders" in business_defs
    
    completed_orders_def = business_defs["completed_orders"]
    assert "description" in completed_orders_def
    assert "filters" in completed_orders_def
    assert "date_column" in completed_orders_def


def test_relationships_exist():
    """Test relationships are defined."""
    catalog = load_schema_catalog()
    relationships = catalog["relationships"]
    
    assert isinstance(relationships, list)
    assert len(relationships) > 0
    
    for rel in relationships:
        assert "from_table" in rel
        assert "from_column" in rel
        assert "to_table" in rel
        assert "to_column" in rel
