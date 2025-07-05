"""MCP (Model Context Protocol) adapter for MongoDB integration.

This module provides an adapter layer that integrates with the existing MongoDB MCP server
to replace custom MongoDB tools with standardized MCP tool calls. It maintains compatibility
with the existing query engine while providing a path for gradual migration.
"""

import asyncio
import json
import time
from typing import Dict, List, Any, Optional, Union
from contextlib import asynccontextmanager

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False

from .config import config
from .logger import get_logger
from .exceptions import QueryExecutionError, DatabaseConnectionError

logger = get_logger(__name__)


class MongoDBMCPAdapter:
    """
    Adapter for MongoDB MCP Server integration.
    
    This class provides a bridge between the existing Text-to-MQL system and the
    MongoDB MCP Server, allowing for gradual migration from custom MongoDB tools
    to standardized MCP tool calls.
    """
    
    def __init__(self, mongodb_uri: str, database_name: str):
        """
        Initialize the MongoDB MCP adapter.
        
        Args:
            mongodb_uri: MongoDB connection string
            database_name: Target database name
        """
        self.mongodb_uri = mongodb_uri
        self.database_name = database_name
        self.session: Optional[ClientSession] = None
        self._initialized = False
        
        if not MCP_AVAILABLE:
            logger.warning("MCP not available - adapter will use fallback mode")
    
    async def initialize(self) -> bool:
        """
        Initialize connection to MongoDB MCP server.
        
        Returns:
            True if initialization successful, False otherwise
        """
        if not MCP_AVAILABLE:
            logger.warning("MCP not available - skipping initialization")
            return False
        
        try:
            # Initialize MCP client session
            # Note: This assumes the MongoDB MCP server is running locally
            # In production, this would connect to a managed MCP server
            server_params = StdioServerParameters(
                command="mongodb-mcp-server",
                args=["--uri", self.mongodb_uri, "--database", self.database_name]
            )
            
            async with stdio_client(server_params) as (read, write):
                self.session = ClientSession(read, write)
                await self.session.initialize()
                
                # Test connection by listing tools
                tools = await self.session.list_tools()
                logger.info(f"MCP adapter initialized with {len(tools.tools)} tools")
                
                self._initialized = True
                return True
                
        except Exception as e:
            logger.error(f"Failed to initialize MCP adapter: {e}")
            return False
    
    async def query(self, natural_language: str, response_format: str = "json") -> Dict[str, Any]:
        """
        Execute a natural language query through MCP.
        
        Args:
            natural_language: Natural language query
            response_format: Desired response format ("json" or "natural")
            
        Returns:
            Query results in standardized format
        """
        if not self._initialized:
            logger.warning("MCP adapter not initialized - using fallback")
            return self._fallback_query(natural_language)
        
        try:
            start_time = time.time()
            
            # Call MCP tool for MongoDB query
            result = await self.session.call_tool("mongodb_query", {
                "query": natural_language,
                "database": self.database_name,
                "response_format": response_format
            })
            
            execution_time = time.time() - start_time
            
            # Parse and standardize response
            return self._standardize_response(
                natural_language, result, execution_time
            )
            
        except Exception as e:
            logger.error(f"MCP query failed: {e}")
            return self._fallback_query(natural_language)
    
    async def explore_schema(self, collection_name: str) -> Dict[str, Any]:
        """
        Explore collection schema through MCP.
        
        Args:
            collection_name: Name of collection to explore
            
        Returns:
            Schema information
        """
        if not self._initialized:
            logger.warning("MCP adapter not initialized - using fallback")
            return self._fallback_schema_exploration(collection_name)
        
        try:
            result = await self.session.call_tool("mongodb_explore", {
                "collection": collection_name,
                "database": self.database_name
            })
            
            return self._parse_schema_result(result)
            
        except Exception as e:
            logger.error(f"MCP schema exploration failed: {e}")
            return self._fallback_schema_exploration(collection_name)
    
    async def list_collections(self) -> List[str]:
        """
        List collections through MCP.
        
        Returns:
            List of collection names
        """
        if not self._initialized:
            logger.warning("MCP adapter not initialized - using fallback")
            return self._fallback_list_collections()
        
        try:
            result = await self.session.call_tool("mongodb_list_collections", {
                "database": self.database_name
            })
            
            return self._parse_collections_result(result)
            
        except Exception as e:
            logger.error(f"MCP list collections failed: {e}")
            return self._fallback_list_collections()
    
    def _standardize_response(self, query: str, mcp_result: Any, execution_time: float) -> Dict[str, Any]:
        """
        Standardize MCP response to match existing API format.
        
        Args:
            query: Original natural language query
            mcp_result: Raw MCP tool result
            execution_time: Query execution time
            
        Returns:
            Standardized response dictionary
        """
        try:
            # Parse MCP result content
            if hasattr(mcp_result, 'content'):
                content = mcp_result.content
            else:
                content = mcp_result
            
            # Handle different response formats
            if isinstance(content, str):
                try:
                    parsed_content = json.loads(content)
                except json.JSONDecodeError:
                    parsed_content = {"results": content}
            else:
                parsed_content = content
            
            # Build standardized response
            response = {
                "success": True,
                "query": query,
                "mql_query": parsed_content.get("mql_query", "N/A"),
                "collection": parsed_content.get("collection", "N/A"),
                "results": parsed_content.get("results", []),
                "execution_time": f"{execution_time:.2f}s",
                "database": self.database_name,
                "result_count": len(parsed_content.get("results", [])),
                "mcp_used": True
            }
            
            # Add natural response if available
            if "natural_response" in parsed_content:
                response["natural_response"] = parsed_content["natural_response"]
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to standardize MCP response: {e}")
            return self._build_error_response(query, str(e), execution_time)
    
    def _parse_schema_result(self, mcp_result: Any) -> Dict[str, Any]:
        """Parse MCP schema exploration result."""
        try:
            if hasattr(mcp_result, 'content'):
                content = mcp_result.content
            else:
                content = mcp_result
            
            if isinstance(content, str):
                return json.loads(content)
            else:
                return content
                
        except Exception as e:
            logger.error(f"Failed to parse schema result: {e}")
            return {"error": str(e)}
    
    def _parse_collections_result(self, mcp_result: Any) -> List[str]:
        """Parse MCP list collections result."""
        try:
            if hasattr(mcp_result, 'content'):
                content = mcp_result.content
            else:
                content = mcp_result
            
            if isinstance(content, str):
                parsed = json.loads(content)
            else:
                parsed = content
            
            return parsed.get("collections", [])
            
        except Exception as e:
            logger.error(f"Failed to parse collections result: {e}")
            return []
    
    def _fallback_query(self, natural_language: str) -> Dict[str, Any]:
        """Fallback query implementation when MCP is not available."""
        logger.warning("Using fallback query implementation")
        return {
            "success": False,
            "query": natural_language,
            "error": "MCP not available - using fallback mode",
            "execution_time": "0.00s",
            "database": self.database_name,
            "mcp_used": False
        }
    
    def _fallback_schema_exploration(self, collection_name: str) -> Dict[str, Any]:
        """Fallback schema exploration when MCP is not available."""
        return {
            "error": "MCP not available for schema exploration",
            "collection": collection_name
        }
    
    def _fallback_list_collections(self) -> List[str]:
        """Fallback list collections when MCP is not available."""
        return []
    
    def _build_error_response(self, query: str, error: str, execution_time: float) -> Dict[str, Any]:
        """Build error response with consistent structure."""
        return {
            "success": False,
            "query": query,
            "error": error,
            "execution_time": f"{execution_time:.2f}s",
            "database": self.database_name,
            "mcp_used": True
        }
    
    async def close(self):
        """Close MCP session."""
        if self.session:
            try:
                await self.session.close()
                logger.info("MCP session closed")
            except Exception as e:
                logger.error(f"Error closing MCP session: {e}")
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()


class HybridQueryEngine:
    """
    Hybrid query engine that supports both MCP and legacy implementations.
    
    This class provides A/B testing capability and gradual migration from
    the existing query engine to MCP-based implementation.
    """
    
    def __init__(self, mongodb_uri: str, database_name: str, use_mcp: bool = None):
        """
        Initialize hybrid query engine.
        
        Args:
            mongodb_uri: MongoDB connection string
            database_name: Target database name
            use_mcp: Whether to use MCP (None for auto-detection)
        """
        self.mongodb_uri = mongodb_uri
        self.database_name = database_name
        
        # Determine MCP usage
        if use_mcp is None:
            self.use_mcp = config.MCP_ENABLED
        else:
            self.use_mcp = use_mcp
        
        # Initialize MCP adapter if enabled
        self.mcp_adapter = None
        if self.use_mcp:
            self.mcp_adapter = MongoDBMCPAdapter(mongodb_uri, database_name)
        
        # Legacy engine will be initialized on demand
        self.legacy_engine = None
        
        logger.info(f"Hybrid query engine initialized (MCP: {self.use_mcp})")
    
    def _should_use_mcp(self) -> bool:
        """
        Determine if this query should use MCP based on A/B testing ratio.
        
        Returns:
            True if query should use MCP, False otherwise
        """
        if not self.use_mcp:
            return False
        
        # Apply A/B testing ratio
        import random
        return random.random() < config.MCP_AB_TESTING_RATIO
    
    async def process_query(self, natural_language_query: str, 
                          include_natural_response: bool = True) -> Dict[str, Any]:
        """
        Process query using hybrid approach.
        
        Args:
            natural_language_query: Natural language query
            include_natural_response: Whether to include natural language response
            
        Returns:
            Query results
        """
        # Determine which engine to use
        use_mcp_for_this_query = self._should_use_mcp()
        
        if use_mcp_for_this_query and self.mcp_adapter:
            logger.info("Using MCP for query processing")
            return await self._process_with_mcp(natural_language_query, include_natural_response)
        else:
            logger.info("Using legacy engine for query processing")
            return await self._process_with_legacy(natural_language_query, include_natural_response)
    
    async def _process_with_mcp(self, query: str, include_natural_response: bool) -> Dict[str, Any]:
        """Process query using MCP adapter."""
        try:
            response_format = "natural" if include_natural_response else "json"
            result = await self.mcp_adapter.query(query, response_format)
            result["engine_used"] = "mcp"
            return result
        except Exception as e:
            logger.error(f"MCP processing failed: {e}")
            # Fallback to legacy engine
            return await self._process_with_legacy(query, include_natural_response)
    
    async def _process_with_legacy(self, query: str, include_natural_response: bool) -> Dict[str, Any]:
        """Process query using legacy engine."""
        # Import here to avoid circular imports
        from .query_engine import SimpleQueryEngine
        
        if not self.legacy_engine:
            self.legacy_engine = SimpleQueryEngine(
                self.mongodb_uri, 
                self.database_name
            )
        
        result = self.legacy_engine.process_query(query, include_natural_response)
        result["engine_used"] = "legacy"
        return result
    
    async def close(self):
        """Close all connections."""
        if self.mcp_adapter:
            await self.mcp_adapter.close()
        
        if self.legacy_engine:
            self.legacy_engine.close()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close() 