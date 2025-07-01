"""Schema discovery module for analyzing MongoDB collections dynamically."""

import time
from typing import Dict, List, Any, Optional, Union
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import pymongo
from pymongo import MongoClient
from config import config


class SchemaDiscoverer:
    """Discovers and analyzes MongoDB collection schemas dynamically."""
    
    def __init__(self, db_connection: pymongo.database.Database):
        """Initialize the schema discoverer.
        
        Args:
            db_connection: MongoDB database connection
        """
        self.db = db_connection
        self.cache = {}
        
    def get_all_collections(self) -> List[str]:
        """Get list of all collections in the database."""
        try:
            collections = self.db.list_collection_names()
            # Filter out system collections
            return [col for col in collections if not col.startswith('system.')]
        except Exception as e:
            print(f"Error listing collections: {e}")
            return []
    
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
            
        cache_key = f"{collection_name}_{sample_size}"
        
        # Check cache first
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            if time.time() - cached_data['timestamp'] < config.SCHEMA_CACHE_TTL:
                return cached_data['schema']
        
        try:
            collection = self.db[collection_name]
            
            # Get basic collection stats
            doc_count = collection.count_documents({})
            if doc_count == 0:
                return self._empty_collection_schema(collection_name)
            
            # Sample documents for analysis
            actual_sample_size = min(sample_size, doc_count)
            samples = list(collection.aggregate([
                {"$sample": {"size": actual_sample_size}}
            ]))
            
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
                "estimated_size": self._estimate_collection_size(collection)
            }
            
            # Cache the results
            self.cache[cache_key] = {
                'schema': schema_info,
                'timestamp': time.time()
            }
            
            return schema_info
            
        except Exception as e:
            print(f"Error analyzing collection {collection_name}: {e}")
            return self._error_collection_schema(collection_name, str(e))
    
    def _analyze_documents(self, documents: List[Dict]) -> Dict[str, Any]:
        """Analyze a list of documents to extract schema information."""
        field_types = defaultdict(Counter)
        nested_fields = set()
        array_fields = set()
        sample_values = defaultdict(list)
        patterns = defaultdict(int)
        
        for doc in documents:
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
    
    def _analyze_document_recursive(self, obj: Any, prefix: str, field_types: defaultdict, 
                                  nested_fields: set, array_fields: set, 
                                  sample_values: defaultdict, patterns: defaultdict):
        """Recursively analyze document structure."""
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
            return str(type(value).__name__)
    
    def _is_date_string(self, value: str) -> bool:
        """Check if string looks like a date."""
        if not isinstance(value, str) or len(value) < 8:
            return False
        
        # Common date patterns
        date_patterns = [
            "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S",
            "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"
        ]
        
        for pattern in date_patterns:
            try:
                datetime.strptime(value[:len(pattern)], pattern)
                return True
            except ValueError:
                continue
        return False
    
    def _is_objectid_string(self, value: str) -> bool:
        """Check if string looks like an ObjectId."""
        return isinstance(value, str) and len(value) == 24 and all(c in '0123456789abcdef' for c in value.lower())
    
    def _is_email_string(self, value: str) -> bool:
        """Check if string looks like an email."""
        return isinstance(value, str) and '@' in value and '.' in value.split('@')[-1]
    
    def _get_collection_indexes(self, collection) -> List[Dict]:
        """Get information about collection indexes."""
        try:
            indexes = []
            for index_info in collection.list_indexes():
                indexes.append({
                    "name": index_info.get("name"),
                    "key": index_info.get("key"),
                    "unique": index_info.get("unique", False),
                    "sparse": index_info.get("sparse", False)
                })
            return indexes
        except Exception as e:
            print(f"Error getting indexes: {e}")
            return []
    
    def _estimate_collection_size(self, collection) -> Dict[str, Any]:
        """Estimate collection size and storage info."""
        try:
            stats = self.db.command("collStats", collection.name)
            return {
                "size_bytes": stats.get("size", 0),
                "storage_size_bytes": stats.get("storageSize", 0),
                "avg_document_size": stats.get("avgObjSize", 0),
                "total_indexes": stats.get("nindexes", 0)
            }
        except Exception as e:
            print(f"Error getting collection stats: {e}")
            return {"error": str(e)}
    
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
            "estimated_size": {},
            "status": "empty_collection"
        }
    
    def _error_collection_schema(self, collection_name: str, error: str) -> Dict[str, Any]:
        """Return schema info for error case."""
        return {
            "collection": collection_name,
            "error": error,
            "status": "error"
        }
    
    def get_schema_summary(self, collection_name: str) -> str:
        """Get a human-readable summary of the collection schema."""
        schema = self.analyze_collection(collection_name)
        
        if schema.get("status") == "error":
            return f"Error analyzing collection '{collection_name}': {schema.get('error')}"
        
        if schema.get("status") == "empty_collection":
            return f"Collection '{collection_name}' is empty."
        
        summary_parts = [
            f"Collection: {collection_name}",
            f"Documents: {schema['document_count']:,}",
            f"Fields analyzed: {len(schema['field_types'])}"
        ]
        
        # Add field information
        if schema['field_types']:
            summary_parts.append("\nMain fields:")
            for field, type_info in list(schema['field_types'].items())[:10]:  # Show first 10 fields
                primary_type = type_info['primary_type']
                consistency = type_info['type_consistency']
                summary_parts.append(f"  - {field}: {primary_type} ({consistency:.1%} consistent)")
        
        # Add special field types
        if schema['nested_fields']:
            summary_parts.append(f"\nNested objects: {len(schema['nested_fields'])}")
        
        if schema['array_fields']:
            summary_parts.append(f"Array fields: {len(schema['array_fields'])}")
        
        if schema['indexes']:
            summary_parts.append(f"Indexes: {len(schema['indexes'])}")
        
        return "\n".join(summary_parts) 