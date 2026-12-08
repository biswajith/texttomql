"""Simple text-to-MQL processor without agent complexity."""

from typing import Dict, Any, Optional
from .config import config
from .query_engine import SimpleQueryEngine
from .logger import get_logger
from .exceptions import handle_exceptions


logger = get_logger(__name__)


class SimpleTextToMQL:
    """
    Simplified text-to-MQL processor that replaces the complex agent architecture.
    Provides single-turn query processing without conversation state or memory.
    """
    
    def __init__(self, mongodb_uri: str = None, database_name: str = None, 
                 llm_api_key: str = None):
        """
        Initialize the simple text-to-MQL processor.
        
        Args:
            mongodb_uri: MongoDB connection string (defaults to config)
            database_name: Database name (defaults to config)
            llm_api_key: Optional LLM API key (defaults to the provider's own env var)
        """
        self.mongodb_uri = mongodb_uri or config.MONGODB_URI
        self.database_name = database_name or config.DATABASE_NAME
        self.llm_api_key = llm_api_key
        
        # Initialize the query engine
        self.query_engine = SimpleQueryEngine(
            mongodb_uri=self.mongodb_uri,
            database_name=self.database_name,
            llm_api_key=self.llm_api_key
        )
        
        logger.info(f"SimpleTextToMQL initialized for database: {self.database_name}")
    
    @handle_exceptions
    def query(self, natural_language: str) -> Dict[str, Any]:
        """
        Process a natural language query and return results.
        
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
        
        logger.info(f"Processing query: {natural_language}")
        
        try:
            # Process the query using the simple engine
            result = self.query_engine.process_query(natural_language.strip())
            
            logger.info(f"Query processed successfully in {result.get('execution_time', 'unknown')}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to process query: {e}")
            return {
                "success": False,
                "query": natural_language,
                "error": str(e),
                "database": self.database_name
            }
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        Get information about the database and its collections.
        
        Returns:
            Dictionary with database information
        """
        try:
            collections = self.query_engine.db.list_collection_names()
            
            db_info = {
                "database_name": self.database_name,
                "total_collections": len(collections),
                "collections": collections,
                "mongodb_uri_host": self.mongodb_uri.split('@')[-1].split('/')[0] if '@' in self.mongodb_uri else self.mongodb_uri.split('//')[1].split('/')[0]
            }
            
            # Get basic stats for each collection
            collection_stats = []
            for col_name in collections[:5]:  # Limit to first 5 for performance
                try:
                    collection = self.query_engine.db[col_name]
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
                "error": str(e)
            }
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get Redis cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        try:
            return self.query_engine.cache.get_cache_info()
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
            cleared_count = self.query_engine.cache.clear_all(pattern)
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
            "llm": {"connected": False},
            "redis_cache": {"connected": False}
        }
        
        # Test MongoDB
        try:
            self.query_engine.client.server_info()
            results["mongodb"] = {
                "connected": True,
                "database": self.database_name,
                "collections_count": len(self.query_engine.db.list_collection_names())
            }
        except Exception as e:
            results["mongodb"] = {
                "connected": False,
                "error": str(e)
            }
        
        # Test LLM: no model call (it would be billed and /health is polled often);
        # the model object exists once the engine has been constructed.
        try:
            if self.query_engine.llm is None:
                raise RuntimeError("LLM not initialized")
            results["llm"] = {
                "connected": True,
                "provider": config.LLM_PROVIDER,
                "model": config.LLM_MODEL,
                "probed": False
            }
        except Exception as e:
            results["llm"] = {
                "connected": False,
                "error": str(e)
            }
        
        # Test Redis Cache
        try:
            cache_info = self.query_engine.cache.get_cache_info()
            results["redis_cache"] = {
                "connected": cache_info.get("connected", False),
                "enabled": cache_info.get("enabled", False),
                "host": cache_info.get("host"),
                "cached_keys_count": cache_info.get("cached_keys_count", 0)
            }
        except Exception as e:
            results["redis_cache"] = {
                "connected": False,
                "error": str(e)
            }
        
        return results
    
    def close(self):
        """Close all connections."""
        try:
            self.query_engine.close()
            logger.info("SimpleTextToMQL connections closed")
        except Exception as e:
            logger.warning(f"Error closing connections: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# Convenience function for quick usage
def create_simple_text_to_mql(mongodb_uri: str = None, database_name: str = None, 
                             llm_api_key: str = None) -> SimpleTextToMQL:
    """
    Create a simple text-to-MQL processor with the given parameters.
    
    Args:
        mongodb_uri: MongoDB connection string (optional)
        database_name: Database name (optional)
        llm_api_key: LLM API key (optional)
        
    Returns:
        Configured SimpleTextToMQL instance
    """
    return SimpleTextToMQL(mongodb_uri, database_name, llm_api_key) 