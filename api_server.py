#!/usr/bin/env python3
"""
FastAPI server for Text-to-MQL conversion APIs.

Provides two APIs:
1. /query - Natural language to results with format options (nl/json)
2. /generate-mql - Natural language to MQL query only

Now supports hybrid MCP and legacy engine with A/B testing capability.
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

from src.core.hybrid_text_to_mql import HybridTextToMQL
from src.core.simple_text_to_mql import SimpleTextToMQL
from src.core.logger import get_logger, TextToMQLLogger
from src.core.config import config
from src.core.exceptions import TextToMQLError, ConfigurationError


# Setup logging
TextToMQLLogger.configure_root_logger("INFO")
logger = get_logger(__name__)

# Global processor instances
hybrid_processor: Optional[HybridTextToMQL] = None
legacy_processor: Optional[SimpleTextToMQL] = None


def clean_for_json(obj):
    """Clean object for JSON serialization."""
    if isinstance(obj, dict):
        return {key: clean_for_json(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [clean_for_json(item) for item in obj]
    else:
        # Convert non-serializable objects to strings
        try:
            json.dumps(obj)
            return obj
        except (TypeError, ValueError):
            return str(obj)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events."""
    global hybrid_processor, legacy_processor
    
    # Startup
    try:
        # Validate configuration
        config.validate()
        
        # Initialize hybrid processor (supports both MCP and legacy)
        hybrid_processor = HybridTextToMQL()
        
        # Initialize legacy processor for fallback
        legacy_processor = SimpleTextToMQL()
        
        # Test connections
        test_result = hybrid_processor.test_connection()
        
        if not all(conn["connected"] for conn in test_result.values() if isinstance(conn, dict) and "connected" in conn):
            logger.error("Some connections failed during startup")
            for service, result in test_result.items():
                if isinstance(result, dict) and not result.get("connected", True):
                    logger.error(f"{service}: {result.get('error', 'Unknown error')}")
        else:
            logger.info("✅ All connections successful - API server ready")
            
        # Log engine configuration
        engine_stats = hybrid_processor.get_engine_stats()
        logger.info(f"Engine configuration: MCP={engine_stats['mcp_enabled']}, A/B ratio={engine_stats['ab_testing_ratio']}")
            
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
    if hybrid_processor:
        try:
            hybrid_processor.close_sync()
            logger.info("✅ Hybrid processor connections closed")
        except Exception as e:
            logger.error(f"Error during hybrid processor shutdown: {e}")
    
    if legacy_processor:
        try:
            legacy_processor.close()
            logger.info("✅ Legacy processor connections closed")
        except Exception as e:
            logger.error(f"Error during legacy processor shutdown: {e}")


# Initialize FastAPI app
app = FastAPI(
    title="Text-to-MQL API",
    description="Convert natural language queries to MongoDB queries and results with hybrid MCP/legacy support",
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
    engine: Literal["hybrid", "legacy", "mcp_only"] = Field(default="hybrid", description="Engine to use: 'hybrid' for A/B testing, 'legacy' for legacy only, 'mcp_only' for MCP only")


class MQLRequest(BaseModel):
    """Request model for /generate-mql endpoint."""
    natural_language: str = Field(..., description="Natural language query", min_length=1)
    engine: Literal["hybrid", "legacy", "mcp_only"] = Field(default="hybrid", description="Engine to use")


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
    """Health check endpoint."""
    if not hybrid_processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        test_result = hybrid_processor.test_connection()
        return {
            "status": "healthy" if all(conn.get("connected", False) for conn in test_result.values() if isinstance(conn, dict) and "connected" in conn) else "degraded",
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
    
    Supports hybrid engine with A/B testing between MCP and legacy implementations.
    """
    if not hybrid_processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        # Determine which engine to use based on request
        if request.engine == "legacy":
            # Use legacy processor only
            result = legacy_processor.query(request.natural_language)
            result["engine_used"] = "legacy"
        elif request.engine == "mcp_only":
            # Use MCP only (if available)
            if config.MCP_ENABLED:
                result = await hybrid_processor.query_async(request.natural_language)
                result["engine_used"] = "mcp_only"
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="MCP is not enabled in configuration"
                )
        else:
            # Use hybrid engine (default)
            result = await hybrid_processor.query_async(request.natural_language)
        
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
                    result_count=result.get("result_count"),
                    mql_query=result["mql_query"],
                    results=result.get("results", []),
                    engine_used=result.get("engine_used")
                )
            else:
                return ErrorResponse(
                    error=result["error"],
                    query=result["query"],
                    database=result.get("database"),
                    engine_used=result.get("engine_used")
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
                    result_count=result.get("result_count"),
                    mql_query=result["mql_query"],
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
        logger.error(f"Query processing failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query processing failed: {str(e)}"
        )


@app.post("/generate-mql")
async def generate_mql_endpoint(request: MQLRequest):
    """
    Convert natural language to MQL query only.
    
    Supports hybrid engine with A/B testing between MCP and legacy implementations.
    """
    if not hybrid_processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        # Determine which engine to use based on request
        if request.engine == "legacy":
            # Use legacy processor only
            result = legacy_processor.query(request.natural_language)
            result["engine_used"] = "legacy"
        elif request.engine == "mcp_only":
            # Use MCP only (if available)
            if config.MCP_ENABLED:
                result = await hybrid_processor.query_async(request.natural_language)
                result["engine_used"] = "mcp_only"
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="MCP is not enabled in configuration"
                )
        else:
            # Use hybrid engine (default)
            result = await hybrid_processor.query_async(request.natural_language)
        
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
    if not hybrid_processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        db_info = hybrid_processor.get_database_info()
        return clean_for_json(db_info)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get database info: {str(e)}"
        )


@app.get("/engine-stats")
async def engine_stats():
    """Get engine statistics and configuration."""
    if not hybrid_processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        stats = hybrid_processor.get_engine_stats()
        return clean_for_json(stats)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get engine stats: {str(e)}"
        )


@app.get("/cache-stats")
async def cache_stats():
    """Get cache statistics."""
    if not hybrid_processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        cache_info = hybrid_processor.get_cache_stats()
        return clean_for_json(cache_info)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get cache stats: {str(e)}"
        )


@app.delete("/cache")
async def clear_cache(pattern: Optional[str] = Query(None, description="Cache key pattern to match")):
    """Clear schema cache."""
    if not hybrid_processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        result = hybrid_processor.clear_cache(pattern)
        return clean_for_json(result)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear cache: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 