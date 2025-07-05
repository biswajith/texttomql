#!/usr/bin/env python3
"""
FastAPI server for Text-to-MQL conversion APIs (MCP-only).

Provides APIs for converting natural language queries to MongoDB queries and results.
Simplified to use only MCP-based processing.
"""

import sys
import os
import json
from pathlib import Path
from typing import Optional, Literal, Dict, Any, List
import time

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from contextlib import asynccontextmanager
import uvicorn

from src.core.simple_text_to_mql import SimpleTextToMQL
from src.core.logger import get_logger, TextToMQLLogger
from src.core.config import config
from src.core.exceptions import TextToMQLError, ConfigurationError


# Setup logging
TextToMQLLogger.configure_root_logger("INFO")
logger = get_logger(__name__)

# Global processor instance
processor: Optional[SimpleTextToMQL] = None


def clean_for_json(obj):
    """Clean object for JSON serialization."""
    # Handle MongoDB ObjectId specifically
    try:
        from bson import ObjectId
        if isinstance(obj, ObjectId):
            return str(obj)
    except ImportError:
        pass
    
    if isinstance(obj, dict):
        return {key: clean_for_json(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [clean_for_json(item) for item in obj]
    else:
        # Handle other non-serializable objects
        try:
            # Try to serialize directly
            json.dumps(obj)
            return obj
        except (TypeError, ValueError):
            # Convert to string representation
            return str(obj)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events."""
    global processor
    
    # Startup
    try:
        # Validate configuration
        config.validate()
        
        # Initialize processor
        processor = SimpleTextToMQL()
        
        # Test connections
        test_result = processor.test_connection()
        
        if not all(conn["connected"] for conn in test_result.values() if isinstance(conn, dict) and "connected" in conn):
            logger.error("Some connections failed during startup")
            for service, result in test_result.items():
                if isinstance(result, dict) and not result.get("connected", True):
                    logger.error(f"{service}: {result.get('error', 'Unknown error')}")
        else:
            logger.info("✅ All connections successful - API server ready")
            
    except ConfigurationError as e:
        logger.error(f"❌ Configuration error during startup: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Configuration error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"❌ Startup error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Startup error: {str(e)}"
        )
    
    yield
    
    # Shutdown
    if processor:
        try:
            processor.close()
            logger.info("✅ Processor connections closed")
        except Exception as e:
            logger.error(f"Error during processor shutdown: {e}")


# Initialize FastAPI app
app = FastAPI(
    title="Text-to-MQL API (MCP-only)",
    description="Convert natural language queries to MongoDB queries and results using MCP",
    version="2.0.0",
    docs_url="/docs",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure as needed for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models for request/response
class QueryRequest(BaseModel):
    """Request model for /query endpoint."""
    natural_language: str = Field(..., description="Natural language query", min_length=1)
    type: Literal["nl", "json"] = Field(default="nl", description="Response type: 'nl' for natural language, 'json' for JSON results")


class MQLRequest(BaseModel):
    """Request model for /generate-mql endpoint."""
    natural_language: str = Field(..., description="Natural language query", min_length=1)


class QueryResponse(BaseModel):
    """Response model for /query endpoint with type='nl'."""
    success: bool
    query: str
    natural_response: str
    database: str
    collection: Optional[str] = None
    execution_time: str
    result_count: Optional[int] = None
    mql_query: str
    engine_used: Optional[str] = None


class QueryJSONResponse(BaseModel):
    """Response model for /query endpoint with type='json'."""
    success: bool
    query: str
    database: str
    collection: Optional[str] = None
    execution_time: str
    result_count: Optional[int] = None
    mql_query: str
    results: List[Dict[str, Any]]
    engine_used: Optional[str] = None


class MQLResponse(BaseModel):
    """Response model for /generate-mql endpoint."""
    success: bool
    query: str
    mql_query: str
    database: str
    collection: Optional[str] = None
    execution_time: str
    engine_used: Optional[str] = None


class ErrorResponse(BaseModel):
    """Error response model."""
    success: bool = False
    error: str
    query: Optional[str] = None
    database: Optional[str] = None
    engine_used: Optional[str] = None


@app.get("/health")
async def health_check():
    """Check API server health and connections."""
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        test_result = processor.test_connection()
        return {
            "status": "healthy",
            "connections": test_result,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Health check failed: {str(e)}"
        )


@app.post("/query")
async def query_endpoint(request: QueryRequest):
    """
    Convert natural language to MongoDB query results.
    
    Uses MCP-based processing for natural language to MongoDB conversion.
    """
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        # Process query using MCP-based processor
        result = processor.query(request.natural_language)
        result["engine_used"] = "mcp"
        
        # Handle response format
        if request.type == "json":
            # Return JSON results
            if result["success"]:
                return QueryJSONResponse(
                    success=True,
                    query=result["query"],
                    database=result["database"],
                    collection=result.get("collection"),
                    execution_time=result["execution_time"],
                    result_count=result.get("result_count", 0),
                    mql_query=result["mql_query"],
                    results=clean_for_json(result.get("results", [])),
                    engine_used=result.get("engine_used", "mcp")
                )
            else:
                return ErrorResponse(
                    error=result["error"],
                    query=result["query"],
                    database=result.get("database"),
                    engine_used=result.get("engine_used", "mcp")
                )
        else:
            # Return natural language response
            if result["success"]:
                return QueryResponse(
                    success=True,
                    query=result["query"],
                    natural_response=result.get("natural_response", "No natural response available"),
                    database=result["database"],
                    collection=result.get("collection"),
                    execution_time=result["execution_time"],
                    result_count=result.get("result_count", 0),
                    mql_query=result["mql_query"],
                    engine_used=result.get("engine_used", "mcp")
                )
            else:
                return ErrorResponse(
                    error=result["error"],
                    query=result["query"],
                    database=result.get("database"),
                    engine_used=result.get("engine_used", "mcp")
                )
                
    except Exception as e:
        logger.error(f"Query processing failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query processing failed: {str(e)}"
        )


@app.post("/generate-mql")
async def generate_mql_endpoint(request: MQLRequest):
    """
    Convert natural language to MQL query only.
    
    Uses MCP-based processing for natural language to MQL conversion.
    """
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        # Process query using MCP-based processor
        result = processor.query(request.natural_language)
        result["engine_used"] = "mcp"
        
        if result["success"]:
            return MQLResponse(
                success=True,
                query=result["query"],
                mql_query=result["mql_query"],
                database=result["database"],
                collection=result.get("collection"),
                execution_time=result["execution_time"],
                engine_used=result.get("engine_used")
            )
        else:
            return ErrorResponse(
                error=result["error"],
                query=result["query"],
                database=result.get("database"),
                engine_used=result.get("engine_used")
            )
            
    except Exception as e:
        logger.error(f"MQL generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"MQL generation failed: {str(e)}"
        )


@app.get("/database-info")
async def database_info():
    """Get database information."""
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        db_info = processor.get_database_info()
        return clean_for_json(db_info)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get database info: {str(e)}"
        )


@app.get("/cache-stats")
async def cache_stats():
    """Get cache statistics."""
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        cache_info = processor.get_cache_stats()
        return clean_for_json(cache_info)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cache stats: {str(e)}"
        )


@app.delete("/cache")
async def clear_cache(pattern: Optional[str] = Query(None, description="Cache key pattern to match")):
    """Clear cache entries."""
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        result = processor.clear_cache(pattern)
        return clean_for_json(result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear cache: {str(e)}"
        )


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Text-to-MQL API Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    parser.add_argument("--log-level", default="info", help="Log level")
    
    args = parser.parse_args()
    
    uvicorn.run(app, host=args.host, port=args.port, reload=args.reload) 