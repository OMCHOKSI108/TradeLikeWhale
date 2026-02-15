#!/usr/bin/env python3
"""
Serverless FastAPI for querying Parquet data on Hugging Face.
Uses DuckDB to query remote Parquet files without downloading them.
"""

import os
import re
import logging
from typing import Dict, List, Any, Optional
from contextlib import contextmanager

import duckdb
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from fastapi.responses import JSONResponse
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
# TODO: Replace OMCHOKSI108 with your actual Hugging Face username
DATASET_URL = "https://huggingface.co/datasets/OMCHOKSI108/my-cloud-data-lake/resolve/main/**/*.parquet"

# Initialize FastAPI app
app = FastAPI(
    title="Cloud Data Lake API",
    description="Serverless API for querying Parquet data stored on Hugging Face",
    version="1.0.0"
)

# Pydantic models
class QueryRequest(BaseModel):
    sql_query: str = Field(..., description="SQL query to execute against the dataset")
    limit: Optional[int] = Field(1000, description="Maximum number of rows to return", ge=1, le=10000)

class QueryResponse(BaseModel):
    data: List[Dict[str, Any]]
    columns: List[str]
    row_count: int
    execution_time_ms: float

class SchemaResponse(BaseModel):
    schema: Dict[str, str]
    total_files: int

# Global DuckDB connection
conn = None

def get_duckdb_connection():
    """Get or create DuckDB connection with httpfs extension."""
    global conn
    
    if conn is None:
        conn = duckdb.connect()
        
        # Configure DuckDB for performance
        conn.execute("""
            SET memory_limit='1GB';
            SET threads=2;
            SET enable_progress_bar=false;
            SET enable_http_file_cache=true;
            SET http_file_cache_size_mb=500;
        """)
        
        # Install and load httpfs extension for remote file access
        try:
            conn.execute("INSTALL httpfs")
            conn.execute("LOAD httpfs")
            logger.info("httpfs extension loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load httpfs extension: {e}")
            raise HTTPException(status_code=500, detail="Failed to initialize remote file access")
    
    return conn

def validate_sql_query(query: str) -> bool:
    """
    Validate SQL query for security and allowed operations.
    Only allows SELECT queries and prevents malicious operations.
    """
    query_upper = query.upper().strip()
    
    # Only allow SELECT statements
    if not query_upper.startswith('SELECT'):
        return False
    
    # Block dangerous keywords
    dangerous_keywords = [
        'DROP', 'DELETE', 'UPDATE', 'INSERT', 'CREATE', 'ALTER',
        'EXEC', 'EXECUTE', 'UNION', 'SCRIPT', 'COPY', 'EXPORT',
        'PRAGMA', 'VACUUM', 'CHECKPOINT'
    ]
    
    for keyword in dangerous_keywords:
        if keyword in query_upper:
            return False
    
    # Check for suspicious patterns
    suspicious_patterns = [
        r';\s*SELECT',  # Multiple statements
        r'--',          # SQL comments
        r'/\*',         # Multi-line comments
        r'xp_',         # Extended procedures
        r'sp_',         # Stored procedures
    ]
    
    for pattern in suspicious_patterns:
        if re.search(pattern, query, re.IGNORECASE):
            return False
    
    return True

def sanitize_query(query: str, dataset_url: str) -> str:
    """
    Sanitize and prepare query for execution against remote Parquet files.
    Ensures query targets the correct dataset URL.
    """
    # Remove any existing FROM clause and replace with our dataset
    query = re.sub(r'FROM\s+\S+', f'FROM read_parquet(\'{dataset_url}\')', query, flags=re.IGNORECASE)
    
    # Ensure the query ends with a semicolon
    if not query.strip().endswith(';'):
        query += ';'
    
    return query

@contextmanager
def duckdb_transaction():
    """Context manager for DuckDB transactions."""
    db_conn = get_duckdb_connection()
    try:
        yield db_conn
    except Exception as e:
        logger.error(f"Database error: {e}")
        raise

@app.on_event("startup")
async def startup_event():
    """Initialize the application on startup."""
    logger.info("Starting Cloud Data Lake API")
    logger.info(f"Dataset URL: {DATASET_URL}")
    
    # Test connection to dataset
    try:
        conn = get_duckdb_connection()
        result = conn.execute(f"SELECT COUNT(*) FROM read_parquet('{DATASET_URL}') LIMIT 1").fetchone()
        logger.info("Successfully connected to remote dataset")
    except Exception as e:
        logger.error(f"Failed to connect to dataset: {e}")
        # Don't raise exception here, allow API to start but log the error

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "cloud-data-lake-api"}

@app.post("/query", response_model=QueryResponse)
async def execute_query(request: QueryRequest):
    """
    Execute SQL query against the remote Parquet dataset.
    
    - **sql_query**: SQL SELECT statement to execute
    - **limit**: Maximum number of rows to return (default: 1000)
    """
    import time
    start_time = time.time()
    
    # Validate query
    if not validate_sql_query(request.sql_query):
        raise HTTPException(
            status_code=400, 
            detail="Invalid SQL query. Only SELECT statements are allowed."
        )
    
    # Prepare query
    sanitized_query = sanitize_query(request.sql_query, DATASET_URL)
    
    # Add limit if not specified in query
    if 'LIMIT' not in sanitized_query.upper():
        sanitized_query = sanitized_query.rstrip(';') + f' LIMIT {request.limit};'
    
    try:
        with duckdb_transaction() as db_conn:
            # Execute query
            result = db_conn.execute(sanitized_query)
            
            # Fetch results
            rows = result.fetchall()
            columns = [desc[0] for desc in result.description]
            
            # Convert to list of dictionaries
            data = []
            for row in rows:
                row_dict = {}
                for i, value in enumerate(row):
                    # Handle None values and convert to JSON-serializable types
                    if value is None:
                        row_dict[columns[i]] = None
                    else:
                        row_dict[columns[i]] = value
                data.append(row_dict)
            
            execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            return QueryResponse(
                data=data,
                columns=columns,
                row_count=len(data),
                execution_time_ms=execution_time
            )
            
    except Exception as e:
        logger.error(f"Query execution failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query execution failed: {str(e)}")

@app.get("/describe", response_model=SchemaResponse)
async def get_dataset_schema():
    """
    Get the schema of the dataset.
    Returns column names, types, and file information.
    """
    try:
        with duckdb_transaction() as db_conn:
            # Get schema from first file
            schema_query = f"""
            SELECT 
                column_name, 
                column_type,
                file_name
            FROM (
                DESCRIBE SELECT * FROM read_parquet('{DATASET_URL}' LIMIT 1)
            )
            """
            
            result = db_conn.execute(schema_query)
            schema_rows = result.fetchall()
            
            # Build schema dictionary
            schema_dict = {}
            for row in schema_rows:
                column_name, column_type, file_name = row
                schema_dict[column_name] = column_type
            
            # Get file count
            file_count_query = f"""
            SELECT COUNT(DISTINCT filename) 
            FROM read_parquet('{DATASET_URL}' LIMIT 1)
            """
            
            file_result = db_conn.execute(file_count_query).fetchone()
            total_files = file_result[0] if file_result else 0
            
            return SchemaResponse(
                schema=schema_dict,
                total_files=total_files
            )
            
    except Exception as e:
        logger.error(f"Schema retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve schema: {str(e)}")

@app.get("/preview")
async def preview_data(
    limit: int = Query(10, description="Number of rows to preview", ge=1, le=100)
):
    """
    Get a quick preview of the dataset.
    Returns the first N rows from the dataset.
    """
    try:
        with duckdb_transaction() as db_conn:
            query = f"SELECT * FROM read_parquet('{DATASET_URL}') LIMIT {limit}"
            result = db_conn.execute(query)
            
            rows = result.fetchall()
            columns = [desc[0] for desc in result.description]
            
            # Convert to list of dictionaries
            data = []
            for row in rows:
                row_dict = {}
                for i, value in enumerate(row):
                    row_dict[columns[i]] = value
                data.append(row_dict)
            
            return {
                "data": data,
                "columns": columns,
                "row_count": len(data),
                "message": f"Preview of first {limit} rows"
            }
            
    except Exception as e:
        logger.error(f"Preview failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate preview: {str(e)}")

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Cloud Data Lake API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "query": "POST /query",
            "describe": "/describe", 
            "preview": "/preview"
        },
        "documentation": "/docs",
        "dataset_url": DATASET_URL
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
