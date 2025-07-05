"""Hybrid text-to-MQL processor with MCP and legacy engine support.

This module provides a hybrid implementation that can use both the MongoDB MCP Server
and the legacy query engine, allowing for gradual migration and A/B testing.
"""

import asyncio
from typing import Dict, Any, Optional
from .config import config
from .query_engine import SimpleQueryEngine
from .mcp_adapter import HybridQueryEngine
from .logger import get_logger
from .exceptions import handle_exceptions, TextToMQLError


logger = get_logger(__name__)


class HybridTextToMQL:
    """
    Hybrid text-to-MQL processor that supports both MCP and legacy engines.
    
    This class provides A/B testing capability and gradual migration from
    the existing query engine to MCP-based implementation while maintaining
    full backward compatibility.
    """
    
    def __init__(self, mongodb_uri: str = None, database_name: str = None, 
                 openai_api_key: str = None, use_mcp: bool = None):
        """
        Initialize the hybrid text-to-MQL processor.
        
        Args:
            mongodb_uri: MongoDB connection string (defaults to config)
            database_name: Database name (defaults to config)
            openai_api_key: OpenAI API key (defaults to config)
            use_mcp: Whether to use MCP (None for auto-detection)
        """
        self.mongodb_uri = mongodb_uri or config.MONGODB_URI
        self.database_name = database_name or config.DATABASE_NAME
        self.openai_api_key = openai_api_key or config.OPENAI_API_KEY
        
        # Initialize hybrid query engine
        self.hybrid_engine = HybridQueryEngine(
            mongodb_uri=self.mongodb_uri,
            database_name=self.database_name,
            use_mcp=use_mcp
        )
        
        # Initialize legacy engine for fallback and direct access
        self.legacy_engine = SimpleQueryEngine(
            mongodb_uri=self.mongodb_uri,
            database_name=self.database_name,
            openai_api_key=self.openai_api_key
        )
        
        logger.info(f"HybridTextToMQL initialized for database: {self.database_name}")
        logger.info(f"MCP enabled: {self.hybrid_engine.use_mcp}")
    
    @handle_exceptions
    async def query_async(self, natural_language: str) -> Dict[str, Any]:
        """
        Process a natural language query asynchronously using hybrid engine.
        
        Args:
            natural_language: User's natural language query
            
        Returns:
            Dictionary containing query results and metadata
        """
        if not natural_language or not natural_language.strip():
            return {
                "success": False,
                "error": "Empty query provided",
                "query": natural_language
            }
        
        logger.info(f"Processing query (async): {natural_language}")
        
        try:
            # Process the query using the hybrid engine
            result = await self.hybrid_engine.process_query(natural_language.strip())
            
            logger.info(f"Query processed successfully in {result.get('execution_time', 'unknown')}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to process query (async): {e}")
            return {
                "success": False,
                "query": natural_language,
                "error": str(e),
                "database": self.database_name
            }
    
    @handle_exceptions
    def query(self, natural_language: str) -> Dict[str, Any]:
        """
        Process a natural language query synchronously.
        
        This method provides backward compatibility by running the async
        query in an event loop.
        
        Args:
            natural_language: User's natural language query
            
        Returns:
            Dictionary containing query results and metadata
        """
        if not natural_language or not natural_language.strip():
            return {
                "success": False,
                "error": "Empty query provided",
                "query": natural_language
            }
        
        logger.info(f"Processing query (sync): {natural_language}")
        
        try:
            # Run async query in event loop
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If we're already in an async context, create a new task
                task = asyncio.create_task(self.query_async(natural_language.strip()))
                # This is a simplified approach - in production you'd want proper async handling
                return {
                    "success": False,
                    "error": "Async query called from sync context - use query_async()",
                    "query": natural_language
                }
            else:
                # Run in event loop
                result = loop.run_until_complete(self.query_async(natural_language.strip()))
                return result
                
        except Exception as e:
            logger.error(f"Failed to process query (sync): {e}")
            # Fallback to legacy engine
            return self._fallback_to_legacy(natural_language)
    
    def _fallback_to_legacy(self, natural_language: str) -> Dict[str, Any]:
        """
        Fallback to legacy engine when hybrid engine fails.
        
        Args:
            natural_language: User's natural language query
            
        Returns:
            Dictionary containing query results and metadata
        """
        logger.info("Falling back to legacy engine")
        
        try:
            result = self.legacy_engine.process_query(natural_language.strip())
            result["engine_used"] = "legacy_fallback"
            return result
            
        except Exception as e:
            logger.error(f"Legacy engine also failed: {e}")
            return {
                "success": False,
                "query": natural_language,
                "error": str(e),
                "database": self.database_name,
                "engine_used": "legacy_fallback"
            }
    
    def query_legacy_only(self, natural_language: str) -> Dict[str, Any]:
        """
        Process query using only the legacy engine (for testing).
        
        Args:
            natural_language: User's natural language query
            
        Returns:
            Dictionary containing query results and metadata
        """
        if not natural_language or not natural_language.strip():
            return {
                "success": False,
                "error": "Empty query provided",
                "query": natural_language
            }
        
        logger.info(f"Processing query (legacy only): {natural_language}")
        
        try:
            result = self.legacy_engine.process_query(natural_language.strip())
            result["engine_used"] = "legacy_only"
            return result
            
        except Exception as e:
            logger.error(f"Legacy engine failed: {e}")
            return {
                "success": False,
                "query": natural_language,
                "error": str(e),
                "database": self.database_name,
                "engine_used": "legacy_only"
            }
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        Get information about the database and its collections.
        
        Returns:
            Dictionary with database information
        """
        try:
            collections = self.legacy_engine.db.list_collection_names()
            
            db_info = {
                "database_name": self.database_name,
                "total_collections": len(collections),
                "collections": collections,
                "mongodb_uri_host": self.mongodb_uri.split('@')[-1].split('/')[0] if '@' in self.mongodb_uri else self.mongodb_uri.split('//')[1].split('/')[0],
                "mcp_enabled": self.hybrid_engine.use_mcp
            }
            
            # Get basic stats for each collection
            collection_stats = []
            for col_name in collections[:5]:  # Limit to first 5 for performance
                try:
                    collection = self.legacy_engine.db[col_name]
                    doc_count = collection.count_documents({})
                    collection_stats.append({
                        "name": col_name,
                        "document_count": doc_count
                    })
                except Exception as e:
                    collection_stats.append({
                        "name": col_name,
                        "error": str(e)
                    })
            
            db_info["collection_stats"] = collection_stats
            
            return db_info
            
        except Exception as e:
            return {
                "database_name": self.database_name,
                "error": str(e),
                "mcp_enabled": self.hybrid_engine.use_mcp
            }
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get Redis cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        try:
            return self.legacy_engine.cache.get_cache_info()
        except Exception as e:
            return {
                "error": str(e),
                "cache_enabled": False
            }
    
    def clear_cache(self, pattern: Optional[str] = None) -> Dict[str, Any]:
        """
        Clear schema cache.
        
        Args:
            pattern: Optional pattern to match specific cache keys
            
        Returns:
            Dictionary with operation result
        """
        try:
            cleared_count = self.legacy_engine.cache.clear_all(pattern)
            return {
                "success": True,
                "cleared_count": cleared_count,
                "pattern": pattern or "all"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test database and cache connections.
        
        Returns:
            Dictionary with connection test results
        """
        results = {
            "mongodb": {"connected": False},
            "openai": {"connected": False},
            "redis_cache": {"connected": False},
            "mcp": {"enabled": self.hybrid_engine.use_mcp, "connected": False}
        }
        
        # Test MongoDB
        try:
            self.legacy_engine.client.server_info()
            results["mongodb"] = {
                "connected": True,
                "database": self.database_name,
                "collections_count": len(self.legacy_engine.db.list_collection_names())
            }
        except Exception as e:
            results["mongodb"] = {
                "connected": False,
                "error": str(e)
            }
        
        # Test OpenAI
        try:
            response = self.legacy_engine.llm.invoke("Test connection")
            results["openai"] = {
                "connected": True,
                "model": config.OPENAI_MODEL
            }
        except Exception as e:
            results["openai"] = {
                "connected": False,
                "error": str(e)
            }
        
        # Test Redis Cache
        try:
            cache_info = self.legacy_engine.cache.get_cache_info()
            results["redis_cache"] = {
                "connected": True,
                "info": cache_info
            }
        except Exception as e:
            results["redis_cache"] = {
                "connected": False,
                "error": str(e)
            }
        
        # Test MCP (if enabled)
        if self.hybrid_engine.use_mcp:
            try:
                # Simple MCP test - try to initialize
                loop = asyncio.get_event_loop()
                if not loop.is_running():
                    mcp_initialized = loop.run_until_complete(
                        self.hybrid_engine.mcp_adapter.initialize()
                    )
                    results["mcp"] = {
                        "enabled": True,
                        "connected": mcp_initialized
                    }
                else:
                    results["mcp"] = {
                        "enabled": True,
                        "connected": "unknown (async context)"
                    }
            except Exception as e:
                results["mcp"] = {
                    "enabled": True,
                    "connected": False,
                    "error": str(e)
                }
        
        return results
    
    def get_engine_stats(self) -> Dict[str, Any]:
        """
        Get statistics about engine usage and performance.
        
        Returns:
            Dictionary with engine statistics
        """
        return {
            "mcp_enabled": self.hybrid_engine.use_mcp,
            "ab_testing_ratio": config.MCP_AB_TESTING_RATIO,
            "fallback_enabled": config.MCP_FALLBACK_ENABLED,
            "legacy_engine_available": self.legacy_engine is not None,
            "mcp_adapter_available": self.hybrid_engine.mcp_adapter is not None
        }
    
    async def close(self):
        """Close all connections."""
        await self.hybrid_engine.close()
        self.legacy_engine.close()
    
    def close_sync(self):
        """Close connections synchronously."""
        self.legacy_engine.close()
        # Note: MCP adapter close is async, so we can't call it here
        # In a real implementation, you'd want to handle this properly
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close_sync()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()


def create_hybrid_text_to_mql(mongodb_uri: str = None, database_name: str = None, 
                             openai_api_key: str = None, use_mcp: bool = None) -> HybridTextToMQL:
    """
    Factory function to create a HybridTextToMQL instance.
    
    Args:
        mongodb_uri: MongoDB connection string
        database_name: Database name
        openai_api_key: OpenAI API key
        use_mcp: Whether to use MCP
        
    Returns:
        HybridTextToMQL instance
    """
    return HybridTextToMQL(
        mongodb_uri=mongodb_uri,
        database_name=database_name,
        openai_api_key=openai_api_key,
        use_mcp=use_mcp
    ) 