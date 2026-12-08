"""Simple query engine for text-to-MQL conversion without agent complexity."""

import time
from typing import Dict, List, Any, Optional
from pymongo import MongoClient
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage

from .config import config
from .logger import get_logger
from .exceptions import (
    DatabaseConnectionError, QueryGenerationError, QueryExecutionError,
    SchemaDiscoveryError, handle_exceptions
)
from .query_safety import QuerySpec, parse_llm_json, validate_query, render_query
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
    BANK_FIELDS = ["bank_name", "city", "state", "closing_date"]
    
    def __init__(self, mongodb_uri: str, database_name: str, llm_api_key: str = None):
        """
        Initializes the SimpleQueryEngine with MongoDB connection details and an LLM API key.
        
        This constructor sets up the connection to MongoDB, initializes the Language Model (LLM)
        for query generation, and instantiates a `SchemaDiscoverer` to work with collection schemas.
        It ensures that all necessary components are ready for processing natural language queries.
        
        Args:
            mongodb_uri: The connection string for the MongoDB instance (e.g., "mongodb://localhost:27017/").
            database_name: The name of the specific database to interact with (e.g., "bank_data").
            llm_api_key: An optional LLM API key. If not provided, the engine uses the
                            configured provider's own environment variable (e.g. ANTHROPIC_API_KEY).
        """
        self.mongodb_uri = mongodb_uri
        self.database_name = database_name
        
        # Initialize MongoDB connection
        self._initialize_mongodb()
        
        # Initialize LLM client
        self._initialize_llm(llm_api_key)
        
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
    
    def _initialize_llm(self, llm_api_key: str = None) -> None:
        """Build the chat model once via LangChain (provider/model come from config)."""
        try:
            kwargs = {"api_key": llm_api_key} if llm_api_key else {}
            self.llm = init_chat_model(
                config.LLM_MODEL,
                model_provider=config.LLM_PROVIDER,
                max_tokens=config.LLM_MAX_TOKENS,
                **kwargs,
            )
            logger.info(f"LLM initialized: {config.LLM_PROVIDER}/{config.LLM_MODEL}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")
            raise QueryGenerationError(f"Failed to initialize LLM: {e}")
    
    def _complete(self, system: str, user: str) -> str:
        """
        Call the model once and return its text.
        
        Text is read with the message's `.text` property, which keeps only text blocks
        (content can be a list that starts with a thinking block). The SDK retries on its own.
        """
        try:
            response = self.llm.invoke([SystemMessage(system), HumanMessage(user)])
        except Exception as e:
            raise QueryGenerationError(f"LLM call failed: {e}")
        
        stop_reason = (response.response_metadata or {}).get("stop_reason")
        if stop_reason == "refusal":
            raise QueryGenerationError("The model declined this request")
        
        text = response.text.strip()
        if not text:
            detail = f" (stop reason: {stop_reason})" if stop_reason else ""
            raise QueryGenerationError(f"The model returned no text{detail}")
        return text
    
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
            spec = self._generate_mql_query(natural_language_query, schemas)
            mql_query, collection_used = render_query(spec), spec.collection
            
            # Step 4: Execute query
            results = self._execute_query(spec)
            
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
    
    def _generate_mql_query(self, natural_language: str, schemas: Dict[str, Dict[str, Any]]) -> QuerySpec:
        """
        Generate and validate a MongoDB query using the LLM.
        
        Args:
            natural_language: User's natural language query
            schemas: Dictionary of collection schemas
            
        Returns:
            Validated QuerySpec
            
        Raises:
            QueryGenerationError: If the LLM output cannot be parsed
            QueryValidationError: If the query is unsafe or malformed
        """
        try:
            system = self._build_query_generation_prompt(schemas)
            
            logger.debug("Calling LLM for query generation")
            text = self._complete(system, natural_language)
            raw = parse_llm_json(text)
        except QueryGenerationError:
            raise
        except Exception as e:
            logger.error(f"Failed to generate MQL query: {e}")
            raise QueryGenerationError(f"Failed to generate MQL query: {e}")
        
        spec = validate_query(raw, schemas.keys(), config.MAX_RESULTS)
        logger.info(f"Generated MQL query for collection {spec.collection}: {render_query(spec)}")
        return spec
    
    def _build_query_generation_prompt(self, schemas: Dict[str, Dict[str, Any]]) -> str:
        """Build the system prompt (rules, response shapes, schemas) for MQL query generation."""
        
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

Convert the user's natural language query to a MongoDB query.

IMPORTANT RULES:
1. Choose the most appropriate collection based on the query intent
2. Respond with exactly ONE JSON object and nothing else (no prose, no code, no markdown)
3. "operation" must be "find", "count" or "aggregate"
4. For counting queries, use "count" (or "aggregate" with a $count stage for grouped counts)
5. For finding records, use "find" with an appropriate filter
6. For grouping/aggregation, use "aggregate" with a pipeline
7. Include reasonable limits (max {config.MAX_RESULTS} results) for find queries
8. Use proper MongoDB operators ($eq, $gt, $lt, $in, etc.)
9. Use MongoDB Extended JSON for special types: dates as {{"$date": "2020-01-31T00:00:00Z"}}, ObjectIds as {{"$oid": "..."}}
10. Never use $where, $function, $accumulator, $out or $merge

Response shapes:
{{"collection": "...", "operation": "find", "filter": {{...}}, "projection": {{...}} or null, "sort": {{"field": 1 or -1}} or null, "limit": integer or null}}
{{"collection": "...", "operation": "count", "filter": {{...}}}}
{{"collection": "...", "operation": "aggregate", "pipeline": [{{...}}, ...]}}

Example responses:
{{"collection": "users", "operation": "find", "filter": {{"status": "active"}}, "projection": null, "sort": {{"age": -1}}, "limit": 10}}
{{"collection": "bank_failures", "operation": "count", "filter": {{"state": "TX"}}}}
{{"collection": "bank_failures", "operation": "aggregate", "pipeline": [{{"$match": {{"closing_date": {{"$gte": {{"$date": "2010-01-01T00:00:00Z"}}}}}}}}, {{"$group": {{"_id": "$state", "total": {{"$sum": 1}}}}}}, {{"$sort": {{"total": -1}}}}]}}
"""
        return prompt
    
    def _execute_query(self, spec: QuerySpec) -> List[Dict[str, Any]]:
        """
        Execute a validated query with a server-side time limit.
        
        Args:
            spec: Validated query specification
            
        Returns:
            Query results
        """
        max_time_ms = config.QUERY_TIMEOUT * 1000
        try:
            collection = self.db[spec.collection]
            logger.debug(f"Executing {spec.operation} on collection: {spec.collection}")
            
            if spec.operation == "count":
                count = collection.count_documents(spec.filter, maxTimeMS=max_time_ms)
                return [{"count": count}]
            if spec.operation == "aggregate":
                return list(collection.aggregate(spec.pipeline, maxTimeMS=max_time_ms))
            
            cursor = collection.find(spec.filter, spec.projection, max_time_ms=max_time_ms)
            if spec.sort:
                cursor = cursor.sort(list(spec.sort.items()))
            return list(cursor.limit(spec.limit))
            
        except Exception as e:
            logger.error(f"Failed to execute query: {e}")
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
            results_summary = self._summarize_results(results, original_query)
            
            system = """CRITICAL INSTRUCTIONS:
- You MUST use the specific bank names, cities, and details provided in the results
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
5. If comprehensive summary is provided, include those statistics in your response"""
            user = f"""Original question: "{original_query}"
MongoDB query executed: {mql_query}
Query results: {results_summary}"""
            
            logger.debug("Calling LLM for natural response generation")
            return self._complete(system, user)
            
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
            spec = self._generate_mql_query(natural_language_query, schemas)
            mql_query, collection_used = render_query(spec), spec.collection
            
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