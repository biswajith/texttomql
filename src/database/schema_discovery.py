"""Schema discovery module for analyzing MongoDB collections dynamically."""

from typing import Dict, List, Any
from datetime import datetime, timezone
from bson import ObjectId
from pymongo import MongoClient
from pymongo.collection import Collection

from ..core.config import config
from ..core.logger import get_logger, log_performance
from ..core.exceptions import SchemaDiscoveryError, DatabaseConnectionError, handle_exceptions
from ..core.redis_cache import RedisCache

logger = get_logger(__name__)


class SchemaDiscoverer:
    """
    Discovers and caches MongoDB collection schemas using Redis for persistence.
    This class provides methods to connect to MongoDB, sample documents from collections,
    analyze their structure, and store the resulting schema in a Redis cache for
    efficient retrieval. It handles various BSON types and provides a summary
    of field types, nullability, and frequency.
    """
    
    def __init__(self, client: MongoClient):
        """
        Initializes the SchemaDiscoverer with a MongoDB client and sets up the Redis cache.
        
        Args:
            client: An initialized `pymongo.MongoClient` instance connected to the MongoDB server.
        """
        self.client = client
        self.cache = RedisCache()
        logger.info("SchemaDiscoverer initialized with Redis cache")
    
    def get_collection_schema(self, db_name: str, collection_name: str, 
                            sample_size: int = 100, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Retrieves the schema for a specified MongoDB collection. This method first attempts
        to retrieve the schema from a Redis cache. If the schema is not found in the cache
        (or `force_refresh` is True), it discovers the schema by sampling documents from the
        MongoDB collection and then caches the result in Redis.
        
        Args:
            db_name: The name of the database containing the collection.
            collection_name: The name of the collection for which to retrieve the schema.
            sample_size: The number of documents to sample from the collection for schema
                         discovery. Defaults to 100. A larger sample size provides a more
                         accurate schema but takes longer.
            force_refresh: If True, bypasses the cache and forces a fresh schema discovery
                           from the database. Defaults to False.
            
        Returns:
            A dictionary containing the discovered or cached schema information for the collection.
            The schema includes details about fields, their types, nullability, frequency, and sample values.
        """
        cache_key = f"schema:{db_name}:{collection_name}"
        
        # Check cache first (unless force refresh)
        if not force_refresh:
            cached_schema = self.cache.get(cache_key)
            if cached_schema:
                logger.info(f"Schema cache hit for {db_name}.{collection_name}")
                return cached_schema
        
        logger.info(f"Discovering schema for {db_name}.{collection_name} (cache miss)")
        
        # Discover schema from database
        schema = self._discover_schema(db_name, collection_name, sample_size)
        
        # Cache the result
        cache_ttl = getattr(config, 'REDIS_CACHE_TTL', 3600)
        self.cache.set(cache_key, schema, ttl=cache_ttl)
        
        return schema
    
    def _discover_schema(self, db_name: str, collection_name: str, sample_size: int) -> Dict[str, Any]:
        """
        Discovers the schema of a MongoDB collection by sampling a specified number of documents.
        This is an internal helper method used by `get_collection_schema`.
        
        Args:
            db_name: The name of the database where the collection resides.
            collection_name: The name of the collection to discover the schema for.
            sample_size: The number of documents to sample from the collection. If the collection
                         has fewer documents than `sample_size`, all documents will be sampled.
            
        Returns:
            A dictionary representing the discovered schema, including field analysis,
            total document count, actual sample size, and discovery timestamp.
            
        Raises:
            SchemaDiscoveryError: If an error occurs during the schema discovery process,
                                  such as issues with database access or aggregation.
        """
        try:
            db = self.client[db_name]
            collection: Collection = db[collection_name]
            
            # Get collection stats
            total_docs = collection.count_documents({})
            
            if total_docs == 0:
                return {
                    'fields': {},
                    'total_documents': 0,
                    'sample_size': 0,
                    'discovered_at': datetime.now(timezone.utc).isoformat()
                }
            
            # Sample documents
            actual_sample_size = min(sample_size, total_docs)
            pipeline = [{'$sample': {'size': actual_sample_size}}]
            sample_docs = list(collection.aggregate(pipeline))
            
            # Analyze schema
            field_analysis = {}
            
            for doc in sample_docs:
                self._analyze_document(doc, field_analysis, "")
            
            # Convert to final schema format
            schema = {
                'fields': self._finalize_field_analysis(field_analysis, len(sample_docs)),
                'total_documents': total_docs,
                'sample_size': actual_sample_size,
                'discovered_at': datetime.now(timezone.utc).isoformat()
            }
            
            logger.info(f"Schema discovered for {db_name}.{collection_name}: "
                       f"{len(schema['fields'])} fields from {actual_sample_size} documents")
            
            return schema
            
        except Exception as e:
            logger.error(f"Error discovering schema for {db_name}.{collection_name}: {e}")
            raise SchemaDiscoveryError(f"Schema discovery failed: {e}")
    
    def _analyze_document(self, doc: Dict[str, Any], field_analysis: Dict[str, Dict], prefix: str):
        """
        Recursively analyzes a single document to extract and accumulate field information.
        This method traverses nested documents and arrays to identify field paths,
        determine their types, count null occurrences, and store sample values.
        
        Args:
            doc: The document (or sub-document) to analyze.
            field_analysis: A dictionary accumulating the analysis for all fields encountered so far.
                            Keys are field paths (e.g., 'address.street'), and values are dictionaries
                            containing 'types' (set of encountered types), 'null_count', 'total_count',
                            and 'sample_values'.
            prefix: A string representing the current field path prefix for nested documents.
                    Used to construct full field paths (e.g., 'parent_field.current_field').
        """
        for field, value in doc.items():
            field_path = f"{prefix}.{field}" if prefix else field
            
            if field_path not in field_analysis:
                field_analysis[field_path] = {
                    'types': set(),
                    'null_count': 0,
                    'total_count': 0,
                    'sample_values': []
                }
            
            analysis = field_analysis[field_path]
            analysis['total_count'] += 1
            
            if value is None:
                analysis['null_count'] += 1
                analysis['types'].add('null')
            else:
                value_type = self._get_value_type(value)
                analysis['types'].add(value_type)
                
                # Store sample values (limit to 5)
                if len(analysis['sample_values']) < 5:
                    if isinstance(value, ObjectId):
                        analysis['sample_values'].append(str(value))
                    elif isinstance(value, (dict, list)):
                        # For complex types, store a string representation
                        analysis['sample_values'].append(str(type(value).__name__))
                    else:
                        analysis['sample_values'].append(value)
                
                # Recursively analyze nested documents
                if isinstance(value, dict):
                    self._analyze_document(value, field_analysis, field_path)
                elif isinstance(value, list) and value and isinstance(value[0], dict):
                    # Analyze first element of array if it's a document
                    self._analyze_document(value[0], field_analysis, field_path)
    
    def _get_value_type(self, value: Any) -> str:
        """Get the MongoDB-style type name for a value."""
        if isinstance(value, bool):
            return 'bool'
        elif isinstance(value, int):
            return 'int'
        elif isinstance(value, float):
            return 'double'
        elif isinstance(value, str):
            return 'string'
        elif isinstance(value, ObjectId):
            return 'objectId'
        elif isinstance(value, datetime):
            return 'date'
        elif isinstance(value, list):
            return 'array'
        elif isinstance(value, dict):
            return 'object'
        else:
            return 'unknown'
    
    def _finalize_field_analysis(self, field_analysis: Dict[str, Dict], total_docs: int) -> Dict[str, Dict]:
        """
        Convert field analysis to final schema format.
        
        Args:
            field_analysis: Raw field analysis data
            total_docs: Total number of documents analyzed
            
        Returns:
            Finalized field schema
        """
        finalized = {}
        
        for field_path, analysis in field_analysis.items():
            # Convert sets to lists for JSON serialization
            types_list = list(analysis['types'])
            
            finalized[field_path] = {
                'types': types_list,
                'primary_type': types_list[0] if len(types_list) == 1 else 'mixed',
                'nullable': analysis['null_count'] > 0,
                'frequency': analysis['total_count'] / total_docs,
                'sample_values': analysis['sample_values']
            }
        
        return finalized
    
    @handle_exceptions
    @log_performance("Get all collections")
    def get_all_collections(self, db_name: str) -> List[str]:
        """Get list of all collections in the database."""
        try:
            db = self.client[db_name]
            collections = db.list_collection_names()
            # Filter out system collections
            filtered_collections = [col for col in collections if not col.startswith('system.')]
            logger.info(f"Found {len(filtered_collections)} collections in {db_name}")
            return filtered_collections
        except Exception as e:
            logger.error(f"Error getting collections: {e}")
            raise DatabaseConnectionError(f"Failed to get collections: {str(e)}")
    
    def invalidate_schema_cache(self, db_name: str, collection_name: str) -> bool:
        """
        Invalidate cached schema for a specific collection.
        
        Args:
            db_name: Database name
            collection_name: Collection name
            
        Returns:
            True if cache was invalidated, False otherwise
        """
        cache_key = f"schema:{db_name}:{collection_name}"
        result = self.cache.delete(cache_key)
        
        if result:
            logger.info(f"Invalidated schema cache for {db_name}.{collection_name}")
        else:
            logger.warning(f"Failed to invalidate schema cache for {db_name}.{collection_name}")
        
        return result
    
    def clear_all_schema_cache(self) -> int:
        """
        Clear all schema cache entries.
        
        Returns:
            Number of cache entries cleared
        """
        pattern = "schema:*"
        cleared_count = self.cache.clear_all(pattern)
        logger.info(f"Cleared {cleared_count} schema cache entries")
        return cleared_count
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get Redis cache statistics."""
        return self.cache.get_cache_info() 