"""Execute SQL queries against the database."""
import logging
import os
import time
from typing import Any

import mysql.connector
from mysql.connector import Error, pooling

logger = logging.getLogger(__name__)

# Global connection pool
_connection_pool = None


def initialize_pool(max_retries: int = 5, retry_delay: int = 2):
    """Initialize the MySQL connection pool with retry logic."""
    global _connection_pool
    
    for attempt in range(1, max_retries + 1):
        try:
            _connection_pool = pooling.MySQLConnectionPool(
                pool_name="sql_agent_pool",
                pool_size=5,
                host=os.getenv("MYSQL_HOST", "localhost"),
                port=int(os.getenv("MYSQL_PORT", "3307")),
                database=os.getenv("MYSQL_DB", "analytics_demo"),
                user=os.getenv("MYSQL_USER", "readonly_user"),
                password=os.getenv("MYSQL_PASSWORD", "readonly_pass123"),
            )
            logger.info("MySQL connection pool initialized successfully")
            return
        except Error as e:
            if attempt < max_retries:
                logger.warning(f"Failed to initialize connection pool (attempt {attempt}/{max_retries}): {e}")
                logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                logger.error(f"Error initializing connection pool after {max_retries} attempts: {e}")
                raise


def close_pool():
    """Close all connections in the pool."""
    global _connection_pool
    if _connection_pool:
        logger.info("Closing MySQL connection pool")
        _connection_pool = None


def get_db_connection():
    """Get a connection from the pool."""
    global _connection_pool
    if not _connection_pool:
        logger.warning("Connection pool not initialized, initializing now")
        initialize_pool()
    try:
        return _connection_pool.get_connection()
    except Error as e:
        logger.error(f"Error getting connection from pool: {e}")
        raise


def execute_query(sql: str) -> dict[str, Any]:
    """
    Execute a SQL query and return the results.
    
    Args:
        sql: The SQL query to execute
        
    Returns:
        dict with:
            - columns: list of column names
            - rows: list of row data (each row is a list)
            - row_count: number of rows returned
            
    Raises:
        Exception: If query execution fails
    """
    connection = None
    cursor = None
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        logger.info(f"Executing SQL: {sql}")
        cursor.execute(sql)
        
        # Fetch results
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        
        result = {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows)
        }
        
        logger.info(f"Query returned {len(rows)} rows")
        return result
        
    except Error as e:
        logger.error(f"Error executing query: {e}")
        raise Exception(f"Database error: {str(e)}")
        
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()
