#!/usr/bin/env python3
"""
FastAPI server for Text-to-MQL conversion APIs.

Provides two APIs:
1. /query - Natural language to results with format options (nl/json)
2. /generate-mql - Natural language to MQL query only
"""

import sys
import os
import json
from pathlib import Path
from typing import Optional, Literal, Dict, Any, List
import time
import secrets

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import APIKeyHeader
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


api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_key(api_key: Optional[str] = Depends(api_key_header)):
    """Require a valid X-API-Key header unless auth is explicitly disabled."""
    if config.API_AUTH_DISABLED:
        return
    if (
        not api_key
        or not config.API_KEY
        or not secrets.compare_digest(api_key.encode(), config.API_KEY.encode())
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key"
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events."""
    global processor
    
    # Fail closed: refuse to start without an API key unless auth is explicitly disabled
    if config.API_AUTH_DISABLED:
        logger.warning("API authentication is DISABLED (API_AUTH_DISABLED=true) - do not use in production")
    elif not config.API_KEY:
        logger.error("API_KEY is not set; refusing to start")
        raise RuntimeError(
            "API_KEY is not set. Set API_KEY, or set API_AUTH_DISABLED=true to run without authentication."
        )
    
    # Startup
    try:
        # Validate configuration
        config.validate()
        
        # Initialize processor
        processor = SimpleTextToMQL()
        
        # Test connections
        test_result = processor.test_connection()
        
        if not all(conn["connected"] for conn in test_result.values()):
            logger.error("Some connections failed during startup")
            for service, result in test_result.items():
                if not result["connected"]:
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
            logger.error(f"Error during shutdown: {e}")


# Initialize FastAPI app
app = FastAPI(
    title="Text-to-MQL API",
    description="Convert natural language queries to MongoDB queries and results",
    version="1.0.0",
    docs_url="/docs",

    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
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


class MQLResponse(BaseModel):
    """Response model for /generate-mql endpoint."""
    success: bool
    query: str
    mql_query: str
    database: str
    collection: Optional[str] = None
    execution_time: str


class ErrorResponse(BaseModel):
    """Error response model."""
    success: bool = False
    error: str
    query: Optional[str] = None
    database: Optional[str] = None





@app.get("/health")
async def health_check():
    """Health check endpoint."""
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        test_result = processor.test_connection()
        connections = {name: {"connected": bool(conn.get("connected"))} for name, conn in test_result.items()}
        return {
            "status": "healthy" if all(c["connected"] for c in connections.values()) else "degraded",
            "connections": connections,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Health check failed"
        )


@app.post("/query")
async def query_endpoint(request: QueryRequest, _: None = Depends(require_api_key)):
    """
    API 1: Convert natural language to MongoDB results.
    
    - type='nl': Returns natural language response with query metadata
    - type='json': Returns MongoDB query results in JSON format
    """
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        logger.info(f"Processing query: {request.natural_language} (type: {request.type})")
        
        # Process the query (optimize by skipping natural response generation for JSON type)
        include_natural_response = request.type != "json"
        result = processor.query_engine.process_query(request.natural_language, include_natural_response)
        
        if not result["success"]:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=ErrorResponse(
                    error=result["error"],
                    query=request.natural_language,
                    database=result.get("database")
                ).model_dump()
            )
        
        # Return based on requested type
        if request.type == "json":
            # Return MongoDB results in JSON format
            try:
                # Clean results for JSON serialization (handle ObjectId, datetime, etc.)
                clean_results = clean_for_json(result.get("results", []))
                
                response_data = QueryJSONResponse(
                    success=True,
                    query=request.natural_language,
                    database=result["database"],
                    collection=result.get("collection"),
                    execution_time=result["execution_time"],
                    result_count=result.get("result_count", 0),
                    mql_query=result["mql_query"],
                    results=clean_results
                )
                logger.debug(f"JSON response created successfully")
                return response_data
            except Exception as pydantic_error:
                logger.error(f"Pydantic validation error: {pydantic_error}")
                logger.error(f"Result data: {result}")
                raise
        else:
            # Return natural language response
            return QueryResponse(
                success=True,
                query=request.natural_language,
                natural_response=result["natural_response"],
                database=result["database"],
                collection=result.get("collection"),
                execution_time=result["execution_time"],
                result_count=result.get("result_count"),
                mql_query=result["mql_query"]
            )
            
    except Exception as e:
        logger.error(f"Query endpoint error: {e}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                error=f"Internal server error: {str(e)}",
                query=request.natural_language
            ).model_dump()
        )


@app.post("/generate-mql")
async def generate_mql_endpoint(request: MQLRequest, _: None = Depends(require_api_key)):
    """
    API 2: Convert natural language to MQL query only (no execution).
    
    Returns the generated MongoDB query without executing it.
    """
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        logger.info(f"Generating MQL for: {request.natural_language}")
        
        # We need to modify the query engine to just generate MQL without execution
        # For now, we'll use the existing process_query but extract just the MQL
        result = processor.query_engine.generate_mql_only(request.natural_language)
        
        if not result["success"]:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=ErrorResponse(
                    error=result["error"],
                    query=request.natural_language,
                    database=result.get("database")
                ).model_dump()
            )
        
        return MQLResponse(
            success=True,
            query=request.natural_language,
            mql_query=result["mql_query"],
            database=result["database"],
            collection=result.get("collection"),
            execution_time=result["execution_time"]
        )
        
    except Exception as e:
        logger.error(f"Generate MQL endpoint error: {e}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                error=f"Internal server error: {str(e)}",
                query=request.natural_language
            ).dict()
        )


@app.get("/database-info")
async def database_info(_: None = Depends(require_api_key)):
    """Get database information."""
    if not processor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        db_info = processor.get_database_info()
        return db_info
    except Exception as e:
        logger.error(f"Database info error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get database info: {str(e)}"
        )


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Text-to-MQL API Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    parser.add_argument("--log-level", default="info", choices=["debug", "info", "warning", "error"])
    
    args = parser.parse_args()
    
    print(f"🚀 Starting Text-to-MQL API server on {args.host}:{args.port}")
    print(f"📚 API Documentation: http://{args.host}:{args.port}/docs")

    
    uvicorn.run(
        "api_server:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level
    ) 