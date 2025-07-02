"""Simple query engine for text-to-MQL conversion without agent complexity."""

import time
from typing import Dict, List, Any, Optional
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from langchain_openai import ChatOpenAI

from .config import config
from .logger import get_logger
from .exceptions import (
    DatabaseConnectionError, QueryGenerationError, QueryExecutionError,
    SchemaDiscoveryError, handle_exceptions
)
from .redis_cache import RedisCache
from ..database.schema_discovery import SchemaDiscoverer


logger = get_logger(__name__)


class SimpleQueryEngine:
    """
    Simplified query engine that converts natural language to MongoDB queries
    without complex agent architecture or conversation management.
    """
    
    def __init__(self, mongodb_uri: str, database_name: str, openai_api_key: str = None):
        """
        Initialize the simple query engine.
        
        Args:
            mongodb_uri: MongoDB connection string
            database_name: Database name to work with
            openai_api_key: OpenAI API key (optional, uses config if not provided)
        """
        self.mongodb_uri = mongodb_uri
        self.database_name = database_name
        
        # Initialize MongoDB connection
        try:
            self.client = MongoClient(mongodb_uri)
            self.db = self.client[database_name]
            # Test connection
            self.client.server_info()
            logger.info(f"Connected to MongoDB database: {database_name}")
        except Exception as e:
            raise DatabaseConnectionError(f"Failed to connect to MongoDB: {e}")
        
        # Initialize LLM
        api_key = openai_api_key or config.OPENAI_API_KEY
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        self.llm = ChatOpenAI(
            api_key=api_key,
            model=config.OPENAI_MODEL,
            temperature=0
        )
        
        # Initialize schema discoverer with caching
        self.schema_discoverer = SchemaDiscoverer(self.client)
        self.cache = RedisCache()
        
        logger.info("SimpleQueryEngine initialized successfully")
    
    @handle_exceptions
    def process_query(self, natural_language_query: str) -> Dict[str, Any]:
        """
        Process a natural language query and return results.
        
        Args:
            natural_language_query: User's natural language query
            
        Returns:
            Dictionary containing query results and metadata
        """
        start_time = time.time()
        
        try:
            # Step 1: Identify target collections
            collections = self._identify_target_collections(natural_language_query)
            
            # Step 2: Get schema information (cached or fresh)
            schemas = self._get_schemas_for_collections(collections)
            
            # Step 3: Generate MQL query using LLM
            mql_query, collection_used = self._generate_mql_query(
                natural_language_query, schemas
            )
            
            # Step 4: Execute query
            results = self._execute_query(mql_query, collection_used)
            
            # Step 5: Generate natural language response
            natural_response = self._generate_natural_response(
                natural_language_query, mql_query, results
            )
            
            execution_time = time.time() - start_time
            
            return {
                "success": True,
                "query": natural_language_query,
                "mql_query": mql_query,
                "collection": collection_used,
                "natural_response": natural_response,
                "results": results,
                "execution_time": f"{execution_time:.2f}s",
                "database": self.database_name,
                "result_count": len(results) if isinstance(results, list) else 1
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Query processing failed: {e}")
            
            return {
                "success": False,
                "query": natural_language_query,
                "error": str(e),
                "execution_time": f"{execution_time:.2f}s",
                "database": self.database_name
            }
    
    def _identify_target_collections(self, query: str) -> List[str]:
        """
        Identify which collections are likely relevant for the query.
        
        Args:
            query: Natural language query
            
        Returns:
            List of collection names
        """
        try:
            # Get all available collections
            all_collections = self.db.list_collection_names()
            
            if not all_collections:
                raise SchemaDiscoveryError("No collections found in database")
            
            # Simple heuristic: if query mentions collection name, use it
            # Otherwise, return all collections for LLM to decide
            query_lower = query.lower()
            
            mentioned_collections = [
                col for col in all_collections 
                if col.lower() in query_lower or query_lower in col.lower()
            ]
            
            if mentioned_collections:
                logger.info(f"Found mentioned collections: {mentioned_collections}")
                return mentioned_collections
            
            # If no specific collection mentioned, return all (LLM will choose)
            logger.info(f"No specific collections mentioned, using all: {all_collections}")
            return all_collections
            
        except Exception as e:
            raise SchemaDiscoveryError(f"Failed to identify target collections: {e}")
    
    def _get_schemas_for_collections(self, collections: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Get schema information for specified collections using cache.
        
        Args:
            collections: List of collection names
            
        Returns:
            Dictionary mapping collection names to their schemas
        """
        schemas = {}
        
        for collection_name in collections:
            try:
                schema = self.schema_discoverer.get_collection_schema(
                    self.database_name, collection_name
                )
                schemas[collection_name] = schema
                logger.info(f"Schema loaded for {collection_name}: {len(schema.get('fields', {}))} fields")
                
            except Exception as e:
                logger.warning(f"Failed to get schema for {collection_name}: {e}")
                # Continue with other collections
                continue
        
        return schemas
    
    def _generate_mql_query(self, natural_language: str, schemas: Dict[str, Dict[str, Any]]) -> tuple[str, str]:
        """
        Generate MongoDB query using LLM.
        
        Args:
            natural_language: User's natural language query
            schemas: Dictionary of collection schemas
            
        Returns:
            Tuple of (mql_query_string, collection_used)
        """
        try:
            # Build prompt with schema context
            prompt = self._build_query_generation_prompt(natural_language, schemas)
            
            # Call LLM
            response = self.llm.invoke(prompt)
            query_response = response.content.strip()
            
            # Parse response to extract query and collection
            mql_query, collection_used = self._parse_llm_response(query_response, schemas)
            
            logger.info(f"Generated MQL query for collection {collection_used}: {mql_query}")
            return mql_query, collection_used
            
        except Exception as e:
            raise QueryGenerationError(f"Failed to generate MQL query: {e}")
    
    def _build_query_generation_prompt(self, natural_language: str, schemas: Dict[str, Dict[str, Any]]) -> str:
        """Build the prompt for MQL query generation."""
        
        schema_info = ""
        for collection_name, schema in schemas.items():
            field_descriptions = []
            for field_name, field_info in schema.get('fields', {}).items():
                types = list(field_info.get('types', []))
                sample_values = field_info.get('sample_values', [])
                field_descriptions.append(
                    f"  - {field_name}: {', '.join(types)} "
                    f"(samples: {sample_values[:3]})"
                )
            
            schema_info += f"\nCollection: {collection_name}\n"
            schema_info += f"Total documents: {schema.get('total_documents', 'unknown')}\n"
            schema_info += "Fields:\n" + "\n".join(field_descriptions) + "\n"
        
        prompt = f"""Given these MongoDB collection schemas:
{schema_info}

Convert this natural language query to MongoDB MQL:
"{natural_language}"

IMPORTANT RULES:
1. Choose the most appropriate collection based on the query intent
2. Return ONLY the collection name and MongoDB query
3. For counting queries, use countDocuments() or aggregation with $count
4. For finding records, use find() with appropriate filters
5. For grouping/aggregation, use aggregate() pipeline
6. Include reasonable limits (max 50 results) for find queries
7. Use proper MongoDB operators ($eq, $gt, $lt, $in, etc.)

Response format:
COLLECTION: [collection_name]
QUERY: [valid_mongodb_query_or_operation]

Example responses:
COLLECTION: users
QUERY: db.users.find({{"status": "active"}}).limit(10)

COLLECTION: bank_failures  
QUERY: db.bank_failures.countDocuments({{"state": "TX"}})

Now convert: "{natural_language}"
"""
        return prompt
    
    def _parse_llm_response(self, response: str, schemas: Dict[str, Dict[str, Any]]) -> tuple[str, str]:
        """
        Parse LLM response to extract collection and query.
        
        Args:
            response: LLM response string
            schemas: Available schemas for validation
            
        Returns:
            Tuple of (query, collection)
        """
        try:
            lines = response.strip().split('\n')
            collection_used = None
            query = None
            
            for line in lines:
                line = line.strip()
                if line.startswith('COLLECTION:'):
                    collection_used = line.replace('COLLECTION:', '').strip()
                elif line.startswith('QUERY:'):
                    query = line.replace('QUERY:', '').strip()
            
            if not collection_used or not query:
                raise QueryGenerationError("Could not parse collection and query from LLM response")
            
            # Validate collection exists
            if collection_used not in schemas:
                # Fall back to first available collection
                collection_used = list(schemas.keys())[0]
                logger.warning(f"Collection not found in schemas, using {collection_used}")
            
            return query, collection_used
            
        except Exception as e:
            raise QueryGenerationError(f"Failed to parse LLM response: {e}")
    
    def _execute_query(self, mql_query: str, collection_name: str) -> List[Dict[str, Any]]:
        """
        Execute the MongoDB query.
        
        Args:
            mql_query: MongoDB query string
            collection_name: Collection to query
            
        Returns:
            Query results
        """
        try:
            collection = self.db[collection_name]
            
            # Simple query execution based on query type
            if 'countDocuments' in mql_query:
                # Extract filter from countDocuments query
                import re
                match = re.search(r'countDocuments\(([^)]*)\)', mql_query)
                if match:
                    filter_str = match.group(1)
                    if filter_str.strip() and filter_str != '{}':
                        # Parse the filter (simplified)
                        filter_dict = eval(filter_str) if filter_str else {}
                    else:
                        filter_dict = {}
                    count = collection.count_documents(filter_dict)
                    return [{"count": count}]
                else:
                    count = collection.count_documents({})
                    return [{"count": count}]
            
            elif 'aggregate' in mql_query:
                # Extract aggregation pipeline (simplified)
                import re
                match = re.search(r'aggregate\((\[.*\])\)', mql_query, re.DOTALL)
                if match:
                    pipeline_str = match.group(1)
                    pipeline = eval(pipeline_str)
                    results = list(collection.aggregate(pipeline))
                    return results[:config.MAX_RESULTS]
                else:
                    return []
            
            else:
                # Standard find query
                import re
                # Extract filter and options
                find_match = re.search(r'find\(([^)]*)\)', mql_query)
                if find_match:
                    filter_str = find_match.group(1)
                    filter_dict = eval(filter_str) if filter_str.strip() and filter_str != '{}' else {}
                else:
                    filter_dict = {}
                
                cursor = collection.find(filter_dict)
                
                # Apply limit
                if '.limit(' in mql_query:
                    limit_match = re.search(r'\.limit\((\d+)\)', mql_query)
                    if limit_match:
                        limit = int(limit_match.group(1))
                        cursor = cursor.limit(min(limit, config.MAX_RESULTS))
                
                # Apply sort
                if '.sort(' in mql_query:
                    sort_match = re.search(r'\.sort\(([^)]*)\)', mql_query)
                    if sort_match:
                        sort_str = sort_match.group(1)
                        sort_spec = eval(sort_str)
                        cursor = cursor.sort(list(sort_spec.items()))
                
                results = list(cursor)
                return results[:config.MAX_RESULTS]
            
        except Exception as e:
            raise QueryExecutionError(f"Failed to execute query: {e}")
    
    def _generate_natural_response(self, original_query: str, mql_query: str, results: List[Dict[str, Any]]) -> str:
        """
        Generate a natural language response explaining the results.
        
        Args:
            original_query: User's original question
            mql_query: MongoDB query that was executed
            results: Query results
            
        Returns:
            Natural language explanation
        """
        try:
            # Build response generation prompt
            results_summary = self._summarize_results(results)
            
            prompt = f"""Original question: "{original_query}"
MongoDB query executed: {mql_query}
Query results summary: {results_summary}

Provide a clear, user-friendly explanation of the results in natural language.
Include:
1. A summary of what was found (count, key insights)
2. Brief description of the data returned
3. Any notable patterns or highlights

Keep the response concise and helpful. Focus on answering the user's original question.

Response:"""
            
            response = self.llm.invoke(prompt)
            return response.content.strip()
            
        except Exception as e:
            logger.warning(f"Failed to generate natural response: {e}")
            # Fallback to simple response
            result_count = len(results) if isinstance(results, list) else 1
            return f"Found {result_count} result(s) for your query."
    
    def _summarize_results(self, results: List[Dict[str, Any]]) -> str:
        """Summarize results for response generation."""
        if not results:
            return "No results found"
        
        result_count = len(results)
        
        if result_count == 1 and "count" in results[0]:
            return f"Count result: {results[0]['count']}"
        
        # Sample first few results
        sample_results = results[:3]
        summary = f"Found {result_count} results. "
        
        if sample_results:
            sample_keys = list(sample_results[0].keys())[:5]  # First 5 fields
            summary += f"Sample fields: {', '.join(sample_keys)}"
        
        return summary
    
    @handle_exceptions
    def generate_mql_only(self, natural_language_query: str) -> Dict[str, Any]:
        """
        Generate MQL query without executing it (for API 2).
        
        Args:
            natural_language_query: User's natural language query
            
        Returns:
            Dictionary containing generated MQL query and metadata
        """
        start_time = time.time()
        
        try:
            # Step 1: Identify target collections
            collections = self._identify_target_collections(natural_language_query)
            
            # Step 2: Get schema information (cached or fresh)
            schemas = self._get_schemas_for_collections(collections)
            
            # Step 3: Generate MQL query using LLM (without execution)
            mql_query, collection_used = self._generate_mql_query(
                natural_language_query, schemas
            )
            
            execution_time = time.time() - start_time
            
            return {
                "success": True,
                "query": natural_language_query,
                "mql_query": mql_query,
                "collection": collection_used,
                "execution_time": f"{execution_time:.2f}s",
                "database": self.database_name
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"MQL generation failed: {e}")
            
            return {
                "success": False,
                "query": natural_language_query,
                "error": str(e),
                "execution_time": f"{execution_time:.2f}s",
                "database": self.database_name
            }

    def close(self):
        """Close database connections."""
        if hasattr(self, 'client'):
            self.client.close()
            logger.info("Database connection closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()