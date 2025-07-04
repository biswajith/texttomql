"""Simple query engine for text-to-MQL conversion without agent complexity."""

import time
import re
from typing import Dict, List, Any, Optional, Tuple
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

    This class provides an end-to-end pipeline for processing natural language queries,
    identifying relevant MongoDB collections, discovering and utilizing schema information,
    generating appropriate MongoDB Query Language (MQL) queries using an LLM, executing
    these queries against a MongoDB database, and optionally generating a natural language
    response summarizing the results. It is designed for straightforward query processing
    and direct interaction with MongoDB.
    """
    
    # Constants for configuration
    DEFAULT_SAMPLE_SIZE = 10
    ALL_QUERY_SAMPLE_SIZE = 50
    MAX_RESULTS_LIMIT = 50
    BANK_FIELDS = ["bank_name", "city", "state", "closing_date"]
    
    def __init__(self, mongodb_uri: str, database_name: str, openai_api_key: str = None):
        """
        Initializes the SimpleQueryEngine with MongoDB connection details and an OpenAI API key.
        
        This constructor sets up the connection to MongoDB, initializes the Language Model (LLM)
        for query generation, and instantiates a `SchemaDiscoverer` to work with collection schemas.
        It ensures that all necessary components are ready for processing natural language queries.
        
        Args:
            mongodb_uri: The connection string for the MongoDB instance (e.g., "mongodb://localhost:27017/").
            database_name: The name of the specific database to interact with (e.g., "bank_data").
            openai_api_key: An optional OpenAI API key. If not provided, the engine will attempt
                            to retrieve it from the application's configuration.
        """
        self.mongodb_uri = mongodb_uri
        self.database_name = database_name
        
        # Initialize MongoDB connection
        self._initialize_mongodb()
        
        # Initialize LLM
        self._initialize_llm(openai_api_key)
        
        # Initialize schema discoverer with caching
        self.schema_discoverer = SchemaDiscoverer(self.client)
        self.cache = RedisCache()
        
        logger.info("SimpleQueryEngine initialized successfully")
    
    def _initialize_mongodb(self) -> None:
        """
        Initializes the connection to the MongoDB database.
        
        This private method establishes a connection to the MongoDB server using the provided
        URI and selects the target database. It includes error handling to catch `PyMongoError`
        or any other exceptions that may occur during the connection attempt, raising a
        `DatabaseConnectionError` if the connection fails.
        
        Raises:
            DatabaseConnectionError: If there is an issue connecting to the MongoDB database.
        """
        try:
            self.client = MongoClient(self.mongodb_uri)
            self.db = self.client[self.database_name]
            # Test connection
            self.client.server_info()
            logger.info(f"Connected to MongoDB database: {self.database_name}")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise DatabaseConnectionError(f"Failed to connect to MongoDB: {e}")
    
    def _initialize_llm(self, openai_api_key: str = None) -> None:
        """Initialize LLM with proper error handling."""
        try:
            api_key = openai_api_key or config.OPENAI_API_KEY
            if not api_key:
                raise ValueError("OpenAI API key is required")
            
            self.llm = ChatOpenAI(
                api_key=api_key,
                model=config.OPENAI_MODEL,
                temperature=0
            )
            logger.info(f"LLM initialized with model: {config.OPENAI_MODEL}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")
            raise QueryGenerationError(f"Failed to initialize LLM: {e}")
    
    @handle_exceptions
    def process_query(self, natural_language_query: str, include_natural_response: bool = True) -> Dict[str, Any]:
        """
        Process a natural language query and return results.
        
        Args:
            natural_language_query: User's natural language query
            include_natural_response: Whether to generate natural language response (LLM call)
            
        Returns:
            Dictionary containing query results and metadata
        """
        start_time = time.time()
        logger.info(f"Processing query: {natural_language_query[:100]}...")
        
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
            
            # Step 5: Generate natural language response (only if requested)
            natural_response = None
            if include_natural_response:
                natural_response = self._generate_natural_response(
                    natural_language_query, mql_query, results
                )
            
            execution_time = time.time() - start_time
            logger.info(f"Query processed successfully in {execution_time:.2f}s")
            
            return self._build_response(
                natural_language_query, mql_query, collection_used, 
                results, natural_response, execution_time
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Query processing failed after {execution_time:.2f}s: {e}")
            
            return self._build_error_response(
                natural_language_query, str(e), execution_time
            )
    
    def _build_response(self, query: str, mql_query: str, collection: str, 
                       results: List[Dict[str, Any]], natural_response: Optional[str], 
                       execution_time: float) -> Dict[str, Any]:
        """Build successful response with consistent structure."""
        response = {
            "success": True,
            "query": query,
            "mql_query": mql_query,
            "collection": collection,
            "results": results,
            "execution_time": f"{execution_time:.2f}s",
            "database": self.database_name,
            "result_count": len(results) if isinstance(results, list) else 1
        }
        
        if natural_response is not None:
            response["natural_response"] = natural_response
        
        return response
    
    def _build_error_response(self, query: str, error: str, execution_time: float) -> Dict[str, Any]:
        """Build error response with consistent structure."""
        return {
            "success": False,
            "query": query,
            "error": error,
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
            all_collections = self.db.list_collection_names()
            
            if not all_collections:
                logger.error("No collections found in database")
                raise SchemaDiscoveryError("No collections found in database")
            
            # Simple heuristic: if query mentions collection name, use it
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
            logger.error(f"Failed to identify target collections: {e}")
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
        
        if not schemas:
            logger.error("No schemas could be loaded for any collection")
            raise SchemaDiscoveryError("No schemas could be loaded for any collection")
        
        return schemas
    
    def _generate_mql_query(self, natural_language: str, schemas: Dict[str, Dict[str, Any]]) -> Tuple[str, str]:
        """
        Generate MongoDB query using LLM.
        
        Args:
            natural_language: User's natural language query
            schemas: Dictionary of collection schemas
            
        Returns:
            Tuple of (mql_query_string, collection_used)
        """
        try:
            prompt = self._build_query_generation_prompt(natural_language, schemas)
            
            logger.debug("Calling LLM for query generation")
            response = self.llm.invoke(prompt)
            query_response = response.content.strip()
            
            mql_query, collection_used = self._parse_llm_response(query_response, schemas)
            
            logger.info(f"Generated MQL query for collection {collection_used}: {mql_query}")
            return mql_query, collection_used
            
        except Exception as e:
            logger.error(f"Failed to generate MQL query: {e}")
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
6. Include reasonable limits (max {self.MAX_RESULTS_LIMIT} results) for find queries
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
    
    def _parse_llm_response(self, response: str, schemas: Dict[str, Dict[str, Any]]) -> Tuple[str, str]:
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
                logger.error(f"Could not parse collection and query from LLM response: {response}")
                raise QueryGenerationError("Could not parse collection and query from LLM response")
            
            # Validate collection exists
            if collection_used not in schemas:
                # Fall back to first available collection
                collection_used = list(schemas.keys())[0]
                logger.warning(f"Collection not found in schemas, using {collection_used}")
            
            return query, collection_used
            
        except Exception as e:
            logger.error(f"Failed to parse LLM response: {e}")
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
            logger.debug(f"Executing query: {mql_query} on collection: {collection_name}")
            
            if 'countDocuments' in mql_query:
                return self._execute_count_query(mql_query, collection)
            elif 'aggregate' in mql_query:
                return self._execute_aggregate_query(mql_query, collection)
            else:
                return self._execute_find_query(mql_query, collection)
            
        except Exception as e:
            logger.error(f"Failed to execute query: {e}")
            raise QueryExecutionError(f"Failed to execute query: {e}")
    
    def _execute_count_query(self, mql_query: str, collection) -> List[Dict[str, Any]]:
        """Execute countDocuments query."""
        match = re.search(r'countDocuments\(([^)]*)\)', mql_query)
        if match:
            filter_str = match.group(1)
            if filter_str.strip() and filter_str != '{}':
                try:
                    filter_dict = eval(filter_str) if filter_str else {}
                except (NameError, SyntaxError):
                    filter_dict = self._parse_mongodb_filter(filter_str)
            else:
                filter_dict = {}
            count = collection.count_documents(filter_dict)
            return [{"count": count}]
        else:
            count = collection.count_documents({})
            return [{"count": count}]
    
    def _execute_aggregate_query(self, mql_query: str, collection) -> List[Dict[str, Any]]:
        """Execute aggregate query."""
        match = re.search(r'aggregate\((\[.*\])\)', mql_query, re.DOTALL)
        if match:
            pipeline_str = match.group(1)
            try:
                pipeline = eval(pipeline_str)
            except (NameError, SyntaxError):
                logger.warning(f"Failed to parse aggregation pipeline: {pipeline_str}")
                return []
            results = list(collection.aggregate(pipeline))
            return results[:config.MAX_RESULTS]
        else:
            return []
    
    def _execute_find_query(self, mql_query: str, collection) -> List[Dict[str, Any]]:
        """Execute find query."""
        # Extract filter and options
        find_match = re.search(r'find\(([^)]*)\)', mql_query)
        if find_match:
            filter_str = find_match.group(1)
            if filter_str.strip() and filter_str != '{}':
                try:
                    filter_dict = eval(filter_str)
                except (NameError, SyntaxError):
                    filter_dict = self._parse_mongodb_filter(filter_str)
            else:
                filter_dict = {}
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
                try:
                    sort_spec = eval(sort_str)
                except (NameError, SyntaxError):
                    sort_spec = self._parse_mongodb_sort(sort_str)
                cursor = cursor.sort(list(sort_spec.items()))
        
        results = list(cursor)
        return results[:config.MAX_RESULTS]
    
    def _parse_mongodb_sort(self, sort_str: str) -> Dict[str, int]:
        """
        Parse MongoDB-style sort syntax like {closing_date: -1} where field names are not quoted.
        
        Args:
            sort_str: String representing the sort specification
            
        Returns:
            Dictionary with field names and sort directions
        """
        try:
            # Remove outer braces and whitespace
            sort_str = sort_str.strip().strip('{}')
            
            # Split by comma for multiple fields
            sort_parts = [part.strip() for part in sort_str.split(',')]
            
            sort_spec = {}
            for part in sort_parts:
                if ':' in part:
                    field, direction = part.split(':', 1)
                    field = field.strip()
                    direction = direction.strip()
                    
                    # Convert direction to integer
                    if direction == '-1':
                        sort_spec[field] = -1
                    elif direction == '1':
                        sort_spec[field] = 1
                    else:
                        # Default to ascending if unclear
                        sort_spec[field] = 1
            
            return sort_spec if sort_spec else {"_id": 1}  # Default sort if parsing fails
            
        except Exception as e:
            logger.warning(f"Failed to parse MongoDB sort syntax '{sort_str}': {e}")
            return {"_id": 1}  # Default sort
    
    def _parse_mongodb_filter(self, filter_str: str) -> Dict[str, Any]:
        """
        Parse MongoDB-style filter syntax where field names may not be quoted.
        
        Args:
            filter_str: String representing the filter
            
        Returns:
            Dictionary representing the filter
        """
        try:
            # For simple filters, try to fix common MongoDB syntax issues
            # Replace unquoted field names with quoted ones
            filter_str = re.sub(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'"\1":', filter_str)
            
            # Try to evaluate the corrected string
            return eval(filter_str) if filter_str.strip() else {}
            
        except Exception as e:
            logger.warning(f"Failed to parse MongoDB filter syntax '{filter_str}': {e}")
            return {}  # Empty filter as fallback
    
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
            results_summary = self._summarize_results(results, original_query)
            
            prompt = f"""Original question: "{original_query}"
MongoDB query executed: {mql_query}
Query results: {results_summary}

CRITICAL INSTRUCTIONS:
- You MUST use the specific bank names, cities, and details provided in the results above
- Do NOT make generic statements like "some notable banks include" without naming them
- If specific banks are listed in the results, mention them by name
- Include actual numbers, dates, and locations from the data
- Be specific and factual based on the provided data
- If the user asks for "all" banks, provide comprehensive information about ALL banks listed
- Use the comprehensive summary statistics provided in the results

Provide a clear, user-friendly explanation that includes:
1. The exact count of results found
2. Specific bank names and locations from the data (when available)
3. Notable patterns or insights from the actual data
4. Answer the user's original question with concrete information
5. If comprehensive summary is provided, include those statistics in your response

Response:"""
            
            logger.debug("Calling LLM for natural response generation")
            response = self.llm.invoke(prompt)
            return response.content.strip()
            
        except Exception as e:
            logger.warning(f"Failed to generate natural response: {e}")
            # Fallback to simple response
            result_count = len(results) if isinstance(results, list) else 1
            return f"Found {result_count} result(s) for your query."
    
    def _summarize_results(self, results: List[Dict[str, Any]], original_query: str = "") -> str:
        """Summarize results for response generation."""
        if not results:
            return "No results found"
        
        result_count = len(results)
        
        if result_count == 1 and "count" in results[0]:
            return f"Count result: {results[0]['count']}"
        
        # Check if query asks for "all" or comprehensive information
        wants_all = self._is_all_query(original_query)
        
        if result_count <= self.DEFAULT_SAMPLE_SIZE:
            return self._format_small_result_set(results, result_count)
        elif wants_all:
            return self._format_all_query_results(results, result_count)
        else:
            return self._format_large_result_set(results, result_count)
    
    def _is_all_query(self, query: str) -> bool:
        """Check if query asks for comprehensive information."""
        if not query:
            return False
        query_lower = query.lower()
        return any(word in query_lower for word in ["all", "every", "complete", "full list", "entire"])
    
    def _format_small_result_set(self, results: List[Dict[str, Any]], result_count: int) -> str:
        """Format small result sets (≤10 results)."""
        summary = f"Found {result_count} results:\n"
        for i, result in enumerate(results, 1):
            summary += self._format_single_result(i, result)
        return summary
    
    def _format_all_query_results(self, results: List[Dict[str, Any]], result_count: int) -> str:
        """Format results for 'all' queries."""
        sample_size = min(self.ALL_QUERY_SAMPLE_SIZE, result_count)
        sample_results = results[:sample_size]
        summary = f"Found {result_count} results. Here are the first {sample_size} banks:\n"
        
        for i, result in enumerate(sample_results, 1):
            summary += self._format_single_result(i, result)
        
        return summary
    
    def _format_large_result_set(self, results: List[Dict[str, Any]], result_count: int) -> str:
        """Format large result sets with comprehensive statistics."""
        sample_size = min(self.DEFAULT_SAMPLE_SIZE, result_count)
        sample_results = results[:sample_size]
        summary = f"Found {result_count} results. Here are the first {sample_size} results:\n"
        
        for i, result in enumerate(sample_results, 1):
            summary += self._format_single_result(i, result)
        
        # Add comprehensive statistical information
        if "bank_name" in results[0]:
            summary += self._add_comprehensive_statistics(results, sample_size)
        
        summary += f"\nTotal: {result_count} bank failures found."
        return summary
    
    def _format_single_result(self, index: int, result: Dict[str, Any]) -> str:
        """Format a single result entry."""
        if "bank_name" in result:
            bank_name = result.get("bank_name", "Unknown Bank")
            city = result.get("city", "Unknown City")
            state = result.get("state", "Unknown State")
            closing_date = result.get("closing_date", "Unknown Date")
            return f"{index}. {bank_name} in {city}, {state} (closed: {closing_date})\n"
        elif "name" in result:
            name = result.get("name", "Unknown")
            return f"{index}. {name}\n"
        else:
            return f"{index}. {str(result)[:100]}...\n"
    
    def _add_comprehensive_statistics(self, results: List[Dict[str, Any]], sample_size: int) -> str:
        """Add comprehensive statistics to the summary."""
        # Get unique cities and years
        cities = list(set(r.get("city", "") for r in results))
        years = list(set(r.get("closure_year", "") for r in results if r.get("closure_year")))
        
        # Sort for better presentation
        cities.sort()
        years.sort()
        
        # Create comprehensive summary
        stats = f"\nComprehensive summary:\n"
        stats += f"- Total banks: {len(results)}\n"
        stats += f"- Cities represented: {len(cities)} (including {', '.join(cities[:8])}{' and more' if len(cities) > 8 else ''})\n"
        
        if years:
            stats += f"- Years of closure: {len(years)} (from {min(years)} to {max(years)})\n"
        
        # Add recent closures info
        recent_banks = [r for r in results if r.get("closure_year", 0) >= 2020]
        if recent_banks:
            stats += f"- Recent closures (2020+): {len(recent_banks)} banks\n"
        
        stats += f"- Remaining banks not shown: {len(results) - sample_size}"
        
        return stats
    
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
        logger.info(f"Generating MQL only for: {natural_language_query[:100]}...")
        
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
            logger.info(f"MQL generation completed in {execution_time:.2f}s")
            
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
            logger.error(f"MQL generation failed after {execution_time:.2f}s: {e}")
            
            return {
                "success": False,
                "query": natural_language_query,
                "error": str(e),
                "execution_time": f"{execution_time:.2f}s",
                "database": self.database_name
            }

    def close(self):
        """Close database connections."""
        try:
            if hasattr(self, 'client'):
                self.client.close()
                logger.info("Database connection closed")
        except Exception as e:
            logger.warning(f"Error closing database connection: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()