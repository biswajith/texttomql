"""Schema discovery module for analyzing MongoDB collections dynamically."""

import time
from typing import Dict, List, Any, Optional, Union
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import pymongo
from pymongo import MongoClient

from ..core.config import config
from ..core.logger import get_logger, log_performance
from ..core.exceptions import SchemaDiscoveryError, DatabaseConnectionError, handle_exceptions

logger = get_logger(__name__)


class SchemaDiscoverer:
    """Discovers and analyzes MongoDB collection schemas dynamically."""
    
    def __init__(self, db_connection: pymongo.database.Database):
        """Initialize the schema discoverer.
        
        Args:
            db_connection: MongoDB database connection
        """
        self.db = db_connection
        self.cache = {}
        logger.info(f"Initialized SchemaDiscoverer for database: {db_connection.name}")
        
    @handle_exceptions
    @log_performance("Get all collections")
    def get_all_collections(self) -> List[str]:
        """Get list of all collections in the database."""
        try:
            collections = self.db.list_collection_names()
            # Filter out system collections
            filtered_collections = [col for col in collections if not col.startswith('system.')]
            logger.info(f"Found {len(filtered_collections)} collections (filtered from {len(collections)} total)")
            return filtered_collections
        except pymongo.errors.PyMongoError as e:
            logger.error(f"MongoDB error listing collections: {e}")
            raise DatabaseConnectionError(f"Failed to list collections: {e}")
        except Exception as e:
            logger.error(f"Unexpected error listing collections: {e}")
            raise SchemaDiscoveryError(f"Error listing collections: {e}")
    
    @handle_exceptions
    @log_performance("Analyze collection")
    def analyze_collection(self, collection_name: str, sample_size: int = None) -> Dict[str, Any]:
        """Analyze collection schema dynamically.
        
        Args:
            collection_name: Name of the collection to analyze
            sample_size: Number of documents to sample (default from config)
            
        Returns:
            Dictionary containing schema analysis results
        """
        if sample_size is None:
            sample_size = config.MAX_SAMPLE_SIZE
            
        logger.info(f"Analyzing collection '{collection_name}' with sample size {sample_size}")
        
        cache_key = f"{collection_name}_{sample_size}"
        
        # Check cache first
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            if time.time() - cached_data['timestamp'] < config.SCHEMA_CACHE_TTL:
                logger.debug(f"Using cached schema for {collection_name}")
                return cached_data['schema']
        
        try:
            collection = self.db[collection_name]
            
            # Get basic collection stats
            doc_count = collection.count_documents({})
            logger.debug(f"Collection {collection_name} has {doc_count} documents")
            
            if doc_count == 0:
                logger.warning(f"Collection {collection_name} is empty")
                return self._empty_collection_schema(collection_name)
            
            # Sample documents for analysis
            actual_sample_size = min(sample_size, doc_count)
            logger.debug(f"Sampling {actual_sample_size} documents from {collection_name}")
            
            samples = list(collection.aggregate([
                {"$sample": {"size": actual_sample_size}}
            ]))
            
            if not samples:
                logger.warning(f"No samples retrieved from {collection_name}")
                return self._empty_collection_schema(collection_name)
            
            # Analyze the sampled documents
            schema_analysis = self._analyze_documents(samples)
            
            # Build comprehensive schema info
            schema_info = {
                "collection": collection_name,
                "document_count": doc_count,
                "sample_size": len(samples),
                "field_types": schema_analysis["field_types"],
                "nested_fields": schema_analysis["nested_fields"],
                "array_fields": schema_analysis["array_fields"],
                "sample_values": schema_analysis["sample_values"],
                "common_patterns": schema_analysis["patterns"],
                "indexes": self._get_collection_indexes(collection),
                "estimated_size": self._estimate_collection_size(collection),
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            # Cache the results
            self.cache[cache_key] = {
                'schema': schema_info,
                'timestamp': time.time()
            }
            
            logger.info(f"Successfully analyzed collection {collection_name}: {len(schema_analysis['field_types'])} fields found")
            return schema_info
            
        except pymongo.errors.PyMongoError as e:
            logger.error(f"MongoDB error analyzing collection {collection_name}: {e}")
            raise SchemaDiscoveryError(f"MongoDB error analyzing {collection_name}: {e}")
        except Exception as e:
            logger.error(f"Unexpected error analyzing collection {collection_name}: {e}")
            raise SchemaDiscoveryError(f"Error analyzing collection {collection_name}: {e}")
    
    def _analyze_documents(self, documents: List[Dict]) -> Dict[str, Any]:
        """Analyze a list of documents to extract schema information."""
        logger.debug(f"Analyzing {len(documents)} documents for schema patterns")
        
        field_types = defaultdict(Counter)
        nested_fields = set()
        array_fields = set()
        sample_values = defaultdict(list)
        patterns = defaultdict(int)
        
        try:
            for doc_idx, doc in enumerate(documents):
                self._analyze_document_recursive(
                    doc, "", field_types, nested_fields, 
                    array_fields, sample_values, patterns
                )
            
            # Convert counters to dictionaries and get most common types
            final_field_types = {}
            for field, type_counter in field_types.items():
                final_field_types[field] = {
                    "primary_type": type_counter.most_common(1)[0][0],
                    "all_types": dict(type_counter),
                    "type_consistency": type_counter.most_common(1)[0][1] / sum(type_counter.values())
                }
            
            # Limit sample values to avoid huge objects
            limited_sample_values = {}
            for field, values in sample_values.items():
                limited_sample_values[field] = values[:5]  # Keep only first 5 examples
            
            return {
                "field_types": final_field_types,
                "nested_fields": list(nested_fields),
                "array_fields": list(array_fields),
                "sample_values": limited_sample_values,
                "patterns": dict(patterns)
            }
            
        except Exception as e:
            logger.error(f"Error during document analysis: {e}")
            raise SchemaDiscoveryError(f"Document analysis failed: {e}")
    
    def _analyze_document_recursive(self, obj: Any, prefix: str, field_types: defaultdict, 
                                  nested_fields: set, array_fields: set, 
                                  sample_values: defaultdict, patterns: defaultdict):
        """Recursively analyze document structure."""
        try:
            if isinstance(obj, dict):
                if prefix:
                    nested_fields.add(prefix)
                    patterns["nested_objects"] += 1
                
                for key, value in obj.items():
                    field_path = f"{prefix}.{key}" if prefix else key
                    value_type = self._get_value_type(value)
                    field_types[field_path][value_type] += 1
                    
                    # Store sample values (avoid storing large objects)
                    if not isinstance(value, (dict, list)) and len(sample_values[field_path]) < 5:
                        sample_values[field_path].append(value)
                    
                    # Recurse into nested structures
                    if isinstance(value, (dict, list)):
                        self._analyze_document_recursive(
                            value, field_path, field_types, nested_fields, 
                            array_fields, sample_values, patterns
                        )
            
            elif isinstance(obj, list):
                if prefix:
                    array_fields.add(prefix)
                    patterns["arrays"] += 1
                
                # Analyze array elements
                for i, item in enumerate(obj[:10]):  # Limit to first 10 items
                    if isinstance(item, (dict, list)):
                        self._analyze_document_recursive(
                            item, prefix, field_types, nested_fields,
                            array_fields, sample_values, patterns
                        )
                    else:
                        # For primitive arrays, track the element types
                        element_type = self._get_value_type(item)
                        field_types[f"{prefix}[]"][element_type] += 1
                        
        except Exception as e:
            logger.error(f"Error analyzing document structure at {prefix}: {e}")
            # Don't re-raise here to allow analysis to continue
    
    def _get_value_type(self, value: Any) -> str:
        """Get a string representation of the value type."""
        if value is None:
            return "null"
        elif isinstance(value, bool):
            return "boolean"
        elif isinstance(value, int):
            return "integer"
        elif isinstance(value, float):
            return "double"
        elif isinstance(value, str):
            # Try to detect special string patterns
            if self._is_date_string(value):
                return "date_string"
            elif self._is_objectid_string(value):
                return "objectid_string"
            elif self._is_email_string(value):
                return "email"
            else:
                return "string"
        elif isinstance(value, datetime):
            return "date"
        elif isinstance(value, dict):
            return "object"
        elif isinstance(value, list):
            return "array"
        else:
            return "unknown"
    
    def _is_date_string(self, value: str) -> bool:
        """Check if string looks like a date."""
        try:
            # Try common date formats
            date_formats = [
                '%Y-%m-%d', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M:%S.%f',
                '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d'
            ]
            for fmt in date_formats:
                try:
                    datetime.strptime(value, fmt)
                    return True
                except ValueError:
                    continue
            return False
        except:
            return False
    
    def _is_objectid_string(self, value: str) -> bool:
        """Check if string looks like an ObjectId."""
        return len(value) == 24 and all(c in '0123456789abcdefABCDEF' for c in value)
    
    def _is_email_string(self, value: str) -> bool:
        """Check if string looks like an email."""
        return '@' in value and '.' in value.split('@')[-1]
    
    @handle_exceptions
    def _get_collection_indexes(self, collection) -> List[Dict]:
        """Get information about collection indexes."""
        try:
            indexes = []
            index_info = collection.index_information()
            for index_name, index_data in index_info.items():
                indexes.append({
                    "name": index_name,
                    "keys": index_data.get("key", []),
                    "unique": index_data.get("unique", False),
                    "sparse": index_data.get("sparse", False)
                })
            return indexes
        except Exception as e:
            logger.warning(f"Could not retrieve index information: {e}")
            return []
    
    @handle_exceptions
    def _estimate_collection_size(self, collection) -> Dict[str, Any]:
        """Estimate collection size and storage statistics."""
        try:
            stats = collection.estimated_document_count()
            # Try to get more detailed stats if possible
            try:
                detailed_stats = collection.aggregate([{"$collStats": {"storageStats": {}}}]).next()
                return {
                    "estimated_document_count": stats,
                    "storage_size": detailed_stats.get("storageStats", {}).get("size", "unknown"),
                    "total_index_size": detailed_stats.get("storageStats", {}).get("totalIndexSize", "unknown")
                }
            except:
                # Fall back to basic count
                return {
                    "estimated_document_count": stats,
                    "storage_size": "unknown",
                    "total_index_size": "unknown"
                }
        except Exception as e:
            logger.warning(f"Could not estimate collection size: {e}")
            return {
                "estimated_document_count": "unknown",
                "storage_size": "unknown",
                "total_index_size": "unknown"
            }
    
    def _empty_collection_schema(self, collection_name: str) -> Dict[str, Any]:
        """Return schema info for empty collection."""
        return {
            "collection": collection_name,
            "document_count": 0,
            "sample_size": 0,
            "field_types": {},
            "nested_fields": [],
            "array_fields": [],
            "sample_values": {},
            "common_patterns": {},
            "indexes": [],
            "estimated_size": {"estimated_document_count": 0},
            "status": "empty",
            "analysis_timestamp": datetime.now().isoformat()
        }
    
    def _error_collection_schema(self, collection_name: str, error: str) -> Dict[str, Any]:
        """Return schema info for error case."""
        return {
            "collection": collection_name,
            "status": "error",
            "error": error,
            "analysis_timestamp": datetime.now().isoformat()
        }
    
    @handle_exceptions
    def get_schema_summary(self, collection_name: str) -> str:
        """Get a human-readable summary of the collection schema."""
        try:
            schema = self.analyze_collection(collection_name)
            
            if schema.get("status") == "error":
                return f"Error analyzing {collection_name}: {schema.get('error', 'Unknown error')}"
            
            if schema.get("status") == "empty":
                return f"Collection '{collection_name}' is empty"
            
            field_count = len(schema.get("field_types", {}))
            doc_count = schema.get("document_count", 0)
            nested_count = len(schema.get("nested_fields", []))
            array_count = len(schema.get("array_fields", []))
            
            summary = f"""
Collection: {collection_name}
- Documents: {doc_count:,}
- Fields analyzed: {field_count}
- Nested objects: {nested_count}
- Array fields: {array_count}
- Sample size: {schema.get('sample_size', 0)}
            """.strip()
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating schema summary for {collection_name}: {e}")
            return f"Error generating summary for {collection_name}: {e}" 