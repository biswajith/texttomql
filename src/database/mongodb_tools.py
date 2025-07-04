"""MongoDB tools for text-to-MQL functionality following MongoDB's official patterns."""

import json
import re
from typing import Dict, List, Any, Optional, Union
from langchain_core.tools import BaseTool, tool
from pydantic import BaseModel, Field
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.collection import Collection
from pymongo.errors import PyMongoError, OperationFailure

# Import MongoDB's official toolkit components
try:
    from langchain_mongodb.agent_toolkit import MongoDBDatabase, MongoDBDatabaseToolkit
    MONGODB_TOOLKIT_AVAILABLE = True
except ImportError:
    MONGODB_TOOLKIT_AVAILABLE = False
    print("Warning: langchain-mongodb not available. Using custom implementation.")

from .schema_discovery import SchemaDiscoverer
from ..core.config import config
from ..core.logger import get_logger, log_performance
from ..core.exceptions import QueryExecutionError, handle_exceptions

logger = get_logger(__name__)


class MongoDBToolsError(Exception):
    """Custom exception for MongoDB tools errors."""
    pass


class CollectionListInput(BaseModel):
    """Input for collection list operations."""
    filter_pattern: Optional[str] = Field(
        default=None, 
        description="Optional regex pattern to filter collection names"
    )


class QueryInput(BaseModel):
    """Input for MongoDB query operations."""
    query: str = Field(description="MongoDB query string to execute")


class SchemaAnalysisInput(BaseModel):
    """Input for schema analysis operations."""
    collection_name: str = Field(description="Name of the collection to analyze")
    sample_size: Optional[int] = Field(
        default=None,
        description="Number of documents to sample for schema analysis"
    )


class QueryGenerationInput(BaseModel):
    """Input for query generation."""
    collection_name: str = Field(description="Name of the collection to query")
    natural_language_query: str = Field(description="Natural language description of the query")
    query_type: Optional[str] = Field(
        default="find", 
        description="Type of query: 'find', 'aggregate', 'count', 'distinct'"
    )


class QueryValidationInput(BaseModel):
    """Input for query validation."""
    collection_name: str = Field(description="Name of the collection")
    query: Union[Dict, List] = Field(description="MongoDB query to validate")
    query_type: Optional[str] = Field(default="find", description="Type of query")


class QueryExecutionInput(BaseModel):
    """Input for query execution."""
    collection_name: str = Field(description="Name of the collection")
    query: Union[Dict, List] = Field(description="MongoDB query to execute")
    query_type: Optional[str] = Field(default="find", description="Type of query")
    limit: Optional[int] = Field(default=None, description="Maximum number of results")


class EnhancedMongoDBTools:
    """Enhanced MongoDB tools that combine official MongoDB toolkit with schema-agnostic capabilities.
    
    This class provides a comprehensive set of tools for interacting with MongoDB, including
    listing collections, executing various types of queries (find, aggregate, count), and
    performing schema analysis. It attempts to leverage the official `langchain-mongodb`
    toolkit for certain functionalities, falling back to custom implementations if the
    official toolkit is not available or suitable for a specific operation.
    """
    
    def __init__(self, database: Database, llm=None):
        """
        Initializes the EnhancedMongoDBTools with a MongoDB database instance and an optional LLM.
        
        This constructor sets up the MongoDB client, initializes the `SchemaDiscoverer`,
        and attempts to integrate with the official `langchain-mongodb` toolkit if it's
        available and an LLM is provided. If the official toolkit cannot be used,
        the class defaults to its custom, enhanced MongoDB tool implementations.
        
        Args:
            database: An initialized `pymongo.database.Database` instance representing the
                      MongoDB database to interact with.
            llm: An optional Language Model (LLM) instance, typically from LangChain, used
                 for functionalities that require natural language processing or generation
                 (e.g., in conjunction with the official MongoDB toolkit).
        """
        self.db = database
        self.llm = llm
        # Create client from database for schema discoverer
        self.client = database.client
        self.schema_discoverer = SchemaDiscoverer(self.client)
        
        # Try to use official MongoDB toolkit if available
        if MONGODB_TOOLKIT_AVAILABLE and llm:
            try:
                # Create MongoDB database wrapper as per official blog
                # MongoDBDatabase requires client and database name (string)
                self.mongodb_db = MongoDBDatabase(client=self.client, database=database.name)
                self.official_toolkit = MongoDBDatabaseToolkit(db=self.mongodb_db, llm=llm)
                self.use_official_toolkit = True
                print("✅ Using official MongoDB LangChain toolkit")
            except Exception as e:
                print(f"⚠️  Official toolkit initialization failed: {e}. Using custom implementation.")
                self.use_official_toolkit = False
        else:
            self.use_official_toolkit = False
            print("📝 Using custom MongoDB tools implementation")
        
    def create_tools(self) -> List[BaseTool]:
        """Create MongoDB tools for text-to-MQL operations."""
        try:
            # Always try official toolkit first for discovery tools
            if MONGODB_TOOLKIT_AVAILABLE and self.llm:
                try:
                    # Use official toolkit for discovery tools (these work fine)
                    self.mongodb_db = MongoDBDatabase(client=self.client, database=self.db.name)
                    self.official_toolkit = MongoDBDatabaseToolkit(db=self.mongodb_db, llm=self.llm)
                    official_tools = self.official_toolkit.get_tools()
                    
                    # Filter to get only the working tools
                    working_tools = []
                    for tool in official_tools:
                        if tool.name in ['mongodb_list_collections', 'mongodb_schema', 'mongodb_query_checker']:
                            working_tools.append(tool)
                    
                    # Add our custom working query tool
                    working_tools.append(self._create_working_query_tool())
                    
                    print(f"✅ Using hybrid approach: {len(working_tools)} tools (official discovery + custom query)")
                    return working_tools
                    
                except Exception as e:
                    print(f"⚠️  Official toolkit initialization failed: {e}. Using custom implementation.")
            
            # Fallback to enhanced custom tools if official toolkit fails
            print("📝 Using enhanced custom MongoDB tools implementation")
            return self._create_enhanced_tools()
            
        except Exception as e:
            print(f"❌ Error creating tools: {str(e)}")
            return self._create_enhanced_tools()

    def _create_working_query_tool(self) -> BaseTool:
        """Create a working MongoDB query execution tool to replace the broken official one."""
        
        @tool("mongodb_query", args_schema=QueryInput)
        def execute_mongodb_query(query: str) -> str:
            """Execute a MongoDB query and return results. 
            
            Input should be a MongoDB query in the format:
            - collection_name.find({}).limit(5)
            - collection_name.find({field: 'value'}).sort({field: -1})
            - collection_name.aggregate([{$match: {}}, {$limit: 5}])
            """
            try:
                # Clean the query and extract collection name
                clean_query = query.strip()
                if clean_query.startswith('db.'):
                    clean_query = clean_query[3:]  # Remove 'db.' prefix
                
                # Parse collection name (everything before first dot)
                if '.' not in clean_query:
                    return json.dumps({"error": "Invalid query format. Expected: collection_name.operation()"})
                
                collection_name = clean_query.split('.')[0]
                
                # Validate collection exists
                if collection_name not in self.db.list_collection_names():
                    return json.dumps({"error": f"Collection '{collection_name}' not found"})
                
                collection = self.db[collection_name]
                
                # Handle different query patterns
                if 'find(' in clean_query:
                    return self._execute_find_query(collection, clean_query, collection_name)
                elif 'aggregate(' in clean_query:
                    return self._execute_aggregate_query(collection, clean_query, collection_name)
                elif 'count(' in clean_query or 'countDocuments(' in clean_query:
                    return self._execute_count_query(collection, clean_query, collection_name)
                else:
                    return json.dumps({"error": f"Unsupported query operation in: {clean_query}"})
                
            except Exception as e:
                return json.dumps({"error": f"Query execution failed: {str(e)}"})
        
        return execute_mongodb_query

    def _execute_find_query(self, collection, query: str, collection_name: str) -> str:
        """Execute find operations with support for sort, limit, etc."""
        try:
            # Parse query to extract filters
            find_filter = self._parse_find_query_filter(query, collection_name)
            
            # Start with find using parsed filter
            cursor = collection.find(find_filter)
            
            # Apply sort if present
            if '.sort(' in query:
                # Simple sort parser for common patterns like sort({field: -1})
                if 'closing_date' in query and '-1' in query:
                    cursor = cursor.sort("closing_date", -1)
                elif 'closing_date' in query:
                    cursor = cursor.sort("closing_date", 1)
            
            # Apply limit if present
            limit = 100  # Increased default limit to ensure we get all relevant results
            if '.limit(' in query:
                try:
                    # Extract limit number
                    limit_part = query.split('.limit(')[1].split(')')[0]
                    limit = int(limit_part)
                except:
                    limit = 100
            
            cursor = cursor.limit(limit)
            
            # Execute and format results
            results = []
            for doc in cursor:
                # Convert ObjectId to string for JSON serialization
                doc['_id'] = str(doc['_id'])
                results.append(doc)
            
            return json.dumps({
                "results": results,
                "count": len(results),
                "collection": collection_name,
                "query_type": "find",
                "filter_applied": find_filter
            }, indent=2, default=str)
            
        except Exception as e:
            return json.dumps({"error": f"Find query execution failed: {str(e)}"})
    
    def _parse_find_query_filter(self, query: str, collection_name: str) -> dict:
        """Parse query string to extract MongoDB find filter using schema discovery."""
        try:
            # Get schema information for the collection
            schema_info = self.schema_discoverer.get_collection_schema(self.db.name, collection_name)
            fields = schema_info.get("fields", {})
            
            query_lower = query.lower()
            find_filter = {}
            
            # Dynamically find year fields and handle year-based queries
            if 'year' in query_lower or re.search(r'\b(19|20)\d{2}\b', query):
                year_match = re.search(r'\b(19|20)\d{2}\b', query)
                if year_match:
                    year = int(year_match.group())
                    # Find the best year field in the schema
                    year_field = self._find_field_by_pattern(fields, ['year', 'yr', 'date'], ['closure', 'closing', 'created', 'updated'])
                    if year_field:
                        find_filter[year_field] = year
            
            # Handle state/region queries  
            if 'state' in query_lower or 'region' in query_lower:
                state_match = re.search(r'\b[A-Z]{2}\b', query)
                if state_match:
                    state_value = state_match.group()
                    # Find state or region field
                    state_field = self._find_field_by_pattern(fields, ['state', 'region', 'location'])
                    if state_field:
                        find_filter[state_field] = state_value
            
            # Handle name-based queries (dynamic field detection)
            if 'name' in query_lower:
                name_match = re.search(r'["\']([^"\']+)["\']', query)
                if name_match:
                    name_value = name_match.group(1)
                    # Find name fields
                    name_field = self._find_field_by_pattern(fields, ['name', 'title'])
                    if name_field:
                        find_filter[name_field] = {'$regex': name_value, '$options': 'i'}
            
            # Handle city/location queries
            if 'city' in query_lower or 'location' in query_lower:
                city_match = re.search(r'in\s+([A-Za-z\s]+)', query, re.IGNORECASE)
                if city_match:
                    city_value = city_match.group(1).strip()
                    if len(city_value) > 2:  # Avoid matching state codes
                        # Find city field
                        city_field = self._find_field_by_pattern(fields, ['city', 'location', 'place'])
                        if city_field:
                            find_filter[city_field] = {'$regex': city_value, '$options': 'i'}
            
            # Handle boolean field queries (like active, enabled, etc.)
            boolean_patterns = [
                ('active', ['active', 'enabled', 'status']),
                ('inactive', ['active', 'enabled', 'status']),
                ('true', ['active', 'enabled', 'verified', 'confirmed']),
                ('false', ['active', 'enabled', 'verified', 'confirmed'])
            ]
            
            for pattern, field_keywords in boolean_patterns:
                if pattern in query_lower:
                    boolean_field = self._find_field_by_pattern(fields, field_keywords)
                    if boolean_field:
                        # Determine boolean value based on pattern
                        bool_value = pattern in ['active', 'true']
                        if pattern in ['inactive']:
                            bool_value = False
                        find_filter[boolean_field] = bool_value
            
            # Handle date range queries with dynamic field detection
            if 'since' in query_lower:
                since_match = re.search(r'since\s+(\d{4})', query_lower)
                if since_match:
                    year = int(since_match.group(1))
                    # Find date or year field
                    date_field = self._find_field_by_pattern(fields, ['year', 'date', 'time'], ['created', 'updated', 'closing', 'start'])
                    if date_field:
                        # Check if it's a year field or date field
                        field_info = fields.get(date_field, {})
                        if field_info.get('primary_type') in ['date', 'timestamp']:
                            # Date field: convert to date range
                            from datetime import datetime
                            find_filter[date_field] = {'$gte': datetime(year, 1, 1)}
                        else:
                            # Year field: use numeric comparison
                            find_filter[date_field] = {'$gte': year}
            
            if 'before' in query_lower:
                before_match = re.search(r'before\s+(\d{4})', query_lower)
                if before_match:
                    year = int(before_match.group(1))
                    date_field = self._find_field_by_pattern(fields, ['year', 'date', 'time'], ['created', 'updated', 'closing', 'end'])
                    if date_field:
                        field_info = fields.get(date_field, {})
                        if field_info.get('primary_type') in ['date', 'timestamp']:
                            from datetime import datetime
                            find_filter[date_field] = {'$lt': datetime(year, 1, 1)}
                        else:
                            find_filter[date_field] = {'$lt': year}
            
            # Handle numeric queries
            numeric_patterns = [
                (r'greater than (\d+)', '$gt'),
                (r'more than (\d+)', '$gt'),
                (r'less than (\d+)', '$lt'),
                (r'below (\d+)', '$lt'),
                (r'equal to (\d+)', '$eq'),
                (r'equals (\d+)', '$eq')
            ]
            
            for pattern, operator in numeric_patterns:
                match = re.search(pattern, query_lower)
                if match:
                    value = int(match.group(1))
                    # Find numeric fields mentioned in the query
                    numeric_field = self._find_numeric_field_in_query(fields, query_lower)
                    if numeric_field:
                        find_filter[numeric_field] = {operator: value}
            
            return find_filter
            
        except Exception as e:
            # Fallback to empty filter if schema discovery fails
            return {}
    
    def _find_field_by_pattern(self, fields: dict, keywords: list, prefixes: list = None) -> str:
        """Find field name that matches keywords and optional prefixes."""
        if not fields:
            return None
        
        # First, look for exact matches with prefixes
        if prefixes:
            for prefix in prefixes:
                for keyword in keywords:
                    candidate = f"{prefix}_{keyword}"
                    if candidate in fields:
                        return candidate
                    # Also try reverse order
                    candidate = f"{keyword}_{prefix}"
                    if candidate in fields:
                        return candidate
        
        # Then look for fields containing keywords
        for field_name in fields.keys():
            field_lower = field_name.lower()
            for keyword in keywords:
                if keyword in field_lower:
                    return field_name
        
        # Finally, look for keywords in field names (partial match)
        for keyword in keywords:
            for field_name in fields.keys():
                if keyword in field_name.lower():
                    return field_name
        
        return None
    
    def _find_numeric_field_in_query(self, fields: dict, query: str) -> str:
        """Find numeric field mentioned in the query."""
        if not fields:
            return None
        
        # Look for field names mentioned in the query
        for field_name in fields.keys():
            field_info = fields[field_name]
            if field_info.get('primary_type') in ['integer', 'double', 'number']:
                if field_name.lower() in query:
                    return field_name
        
        return None
    
    def _execute_aggregate_query(self, collection, query: str, collection_name: str) -> str:
        """Execute aggregation operations with schema-agnostic approach."""
        try:
            # Parse the aggregation query to extract meaningful patterns
            query_lower = query.lower()
            
            # Handle year-based analysis for any collection
            if 'year' in query_lower and ('group' in query_lower or 'count' in query_lower):
                return self._handle_yearly_analysis(collection, query, collection_name)
            
            # Handle month-based analysis
            elif 'month' in query_lower and ('group' in query_lower or 'count' in query_lower):
                return self._handle_monthly_analysis(collection, query, collection_name)
            
            # Handle category-based grouping
            elif 'group' in query_lower and 'count' in query_lower:
                return self._handle_category_grouping(collection, query, collection_name)
            
            # Try to parse actual aggregation pipeline syntax
            elif 'aggregate(' in query and '[' in query and ']' in query:
                return self._execute_pipeline_syntax(collection, query, collection_name)
            
            else:
                # Provide helpful guidance for unsupported patterns
                return json.dumps({
                    "error": "Aggregation query pattern not recognized.",
                    "supported_patterns": [
                        "Year-based analysis: queries containing 'year' and 'group'/'count'",
                        "Month-based analysis: queries containing 'month' and 'group'/'count'", 
                        "Category grouping: queries containing 'group' and 'count'",
                        "Pipeline syntax: collection.aggregate([pipeline])"
                    ],
                    "hint": "Describe what you want to analyze and I'll generate the appropriate aggregation."
                })
                
        except Exception as e:
            return json.dumps({"error": f"Aggregate query execution failed: {str(e)}"})
    
    def _handle_yearly_analysis(self, collection, query: str, collection_name: str) -> str:
        """Handle year-based analysis for any collection using intelligent datetime detection."""
        try:
            # First, check if there are already integer year fields (most efficient)
            year_fields = self._detect_year_fields(collection, collection_name)
            
            if year_fields:
                # Use existing integer year field directly
                year_field = self._select_best_year_field(year_fields, query)
                return self._execute_year_aggregation_direct(collection, year_field, query, collection_name)
            
            # Fallback: try to detect datetime fields from actual data
            datetime_fields = self._detect_datetime_fields(collection, collection_name)
            
            if not datetime_fields:
                # Fallback: try schema-based detection
                try:
                    schema_info = self.schema_discoverer.get_collection_schema(self.db.name, collection_name)
                    for field_name, field_info in schema_info.get("fields", {}).items():
                        field_type = field_info.get("primary_type", "")
                        if field_type in ["date", "timestamp"] or "date" in field_name.lower():
                            datetime_fields.append(field_name)
                except:
                    pass
            
            if not datetime_fields:
                return json.dumps({
                    "error": f"No datetime or year fields found in collection '{collection_name}'",
                    "hint": "Year-based analysis requires at least one datetime or year field",
                    "suggestion": "Check if your collection has fields containing dates, timestamps, or years"
                })
            
            # Use datetime field and extract year
            date_field = self._select_best_datetime_field(datetime_fields, query)
            return self._execute_year_aggregation_extracted(collection, date_field, query, collection_name)
            
        except Exception as e:
            return json.dumps({"error": f"Yearly analysis failed: {str(e)}"})
    
    def _detect_year_fields(self, collection, collection_name: str) -> List[str]:
        """Detect fields that already contain year values as integers."""
        try:
            year_fields = []
            
            # Sample a few documents to check field types
            sample_docs = list(collection.find().limit(10))
            
            if not sample_docs:
                return year_fields
            
            # Analyze each field in the sample documents
            field_type_counts = {}
            
            for doc in sample_docs:
                for field_name, field_value in doc.items():
                    if field_name == '_id':  # Skip ObjectId fields
                        continue
                        
                    if field_name not in field_type_counts:
                        field_type_counts[field_name] = {
                            'year_count': 0,
                            'total_count': 0,
                            'sample_values': []
                        }
                    
                    field_info = field_type_counts[field_name]
                    field_info['total_count'] += 1
                    
                    # Check if this field value looks like a year
                    if self._is_year_value(field_value):
                        field_info['year_count'] += 1
                        if len(field_info['sample_values']) < 3:
                            field_info['sample_values'].append(field_value)
            
            # Determine which fields are consistently year values
            for field_name, counts in field_type_counts.items():
                # Consider a field as year if >80% of its values are valid years
                if counts['total_count'] > 0:
                    year_ratio = counts['year_count'] / counts['total_count']
                    if year_ratio >= 0.8:
                        year_fields.append(field_name)
            
            return year_fields
            
        except Exception as e:
            # Fallback: return empty list if detection fails
            return []
    
    def _is_year_value(self, value) -> bool:
        """Check if a value looks like a year (reasonable integer range)."""
        if isinstance(value, int):
            # Reasonable year range (1900-2100)
            return 1900 <= value <= 2100
        
        if isinstance(value, str):
            try:
                year_int = int(value)
                return 1900 <= year_int <= 2100
            except (ValueError, TypeError):
                return False
        
        return False
    
    def _select_best_year_field(self, year_fields: List[str], query: str) -> str:
        """Select the most appropriate year field based on query context and field names."""
        if not year_fields:
            return None
        
        query_lower = query.lower()
        
        # Priority order for year field patterns
        field_priorities = [
            # Event/closure years
            "closure_year", "closing_year", "year_closed", "failure_year",
            "created_year", "year_created", "updated_year", "year_updated",
            "event_year", "transaction_year", "birth_year", "year_of_birth",
            
            # Generic year fields
            "year", "yyyy", "yr"
        ]
        
        # Check if query mentions specific field names
        for field in year_fields:
            if field.lower() in query_lower:
                return field
        
        # Check priority fields
        for priority_field in field_priorities:
            if priority_field in year_fields:
                return priority_field
        
        # Look for fields containing "year" keyword
        for field in year_fields:
            field_lower = field.lower()
            if 'year' in field_lower:
                return field
        
        # Default to first available year field
        return year_fields[0]
    
    def _execute_year_aggregation_direct(self, collection, year_field: str, query: str, collection_name: str) -> str:
        """Execute year aggregation using a direct integer year field - Atlas M0 compatible."""
        try:
            # For Atlas M0, use client-side aggregation to avoid server-side restrictions
            return self._execute_atlas_friendly_year_analysis(collection, year_field, query, collection_name)
            
        except Exception as e:
            return json.dumps({"error": f"Direct year aggregation failed: {str(e)}"})
    
    def _execute_year_aggregation_extracted(self, collection, date_field: str, query: str, collection_name: str) -> str:
        """Execute year aggregation by extracting year from datetime field - Atlas M0 compatible."""
        try:
            # For Atlas M0, use client-side aggregation to avoid server-side restrictions
            return self._execute_atlas_friendly_datetime_analysis(collection, date_field, query, collection_name)
            
        except Exception as e:
            return json.dumps({"error": f"Extracted year aggregation failed: {str(e)}"})
    
    def _execute_atlas_friendly_year_analysis(self, collection, year_field: str, query: str, collection_name: str) -> str:
        """Atlas M0-friendly year analysis using simple find operations and client-side aggregation."""
        try:
            # Extract year constraint from query if specified
            year_constraint = self._extract_year_constraint(query)
            
            # Build simple find query instead of aggregation
            find_filter = {}
            if year_constraint:
                find_filter[year_field] = year_constraint
            
            # Use client-side aggregation to respect Atlas M0 limits
            # Get all unique years first (small query)
            distinct_years = collection.distinct(year_field, find_filter)
            distinct_years = [year for year in distinct_years if year is not None]
            distinct_years.sort()
            
            # Count documents for each year using separate queries (Atlas M0 friendly)
            year_counts = []
            total_count = 0
            
            for year in distinct_years:
                try:
                    # Simple count query for each year - respects Atlas M0 limits
                    count = collection.count_documents({year_field: year})
                    if count > 0:
                        year_counts.append({"year": year, "count": count})
                        total_count += count
                    
                    # Small delay to respect Atlas M0 throughput limits (100 ops/sec)
                    import time
                    time.sleep(0.02)  # 50 ops/sec to stay well under limit
                    
                except Exception as e:
                    continue
            
            return json.dumps({
                "results": year_counts,
                "total_count": total_count,
                "year_field_used": year_field,
                "field_type": "integer_year",
                "collection": collection_name,
                "query_type": "yearly_analysis",
                "analysis_method": "atlas_m0_compatible",
                "analysis_summary": f"Grouped {total_count} documents by year from {year_field} field using Atlas M0-friendly approach"
            }, indent=2, default=str)
            
        except Exception as e:
            return json.dumps({"error": f"Atlas-friendly year analysis failed: {str(e)}"})
    
    def _execute_atlas_friendly_datetime_analysis(self, collection, date_field: str, query: str, collection_name: str) -> str:
        """Atlas M0-friendly datetime analysis using simple find operations and client-side year extraction."""
        try:
            # Extract year constraint from query if specified
            year_constraint = self._extract_year_constraint(query)
            
            # Get all documents and extract years client-side (Atlas M0 friendly)
            find_filter = {date_field: {"$type": 9}}  # BSON type 9 = date
            if year_constraint:
                # Convert year constraint to date range for efficiency
                if isinstance(year_constraint, dict):
                    if "$gte" in year_constraint:
                        from datetime import datetime
                        start_year = year_constraint["$gte"]
                        find_filter[date_field] = {"$gte": datetime(start_year, 1, 1)}
                    elif "$lte" in year_constraint:
                        from datetime import datetime
                        end_year = year_constraint["$lte"]
                        find_filter[date_field] = {"$lte": datetime(end_year, 12, 31)}
            
            # Use projection to get only the date field (reduce data transfer)
            cursor = collection.find(find_filter, {date_field: 1})
            
            # Client-side year extraction and counting
            year_counts = {}
            total_count = 0
            docs_processed = 0
            
            for doc in cursor:
                try:
                    date_value = doc.get(date_field)
                    if date_value and hasattr(date_value, 'year'):
                        year = date_value.year
                        year_counts[year] = year_counts.get(year, 0) + 1
                        total_count += 1
                    
                    docs_processed += 1
                    
                    # Rate limiting for Atlas M0 (only show progress for large datasets)
                    if docs_processed % 500 == 0:  # Only show every 500 docs
                        import time
                        time.sleep(0.1)  # Rate limiting for Atlas M0
                    
                except Exception as e:
                    continue
            
            # Convert to sorted results format
            year_results = []
            for year in sorted(year_counts.keys()):
                year_results.append({"year": year, "count": year_counts[year]})
            
            return json.dumps({
                "results": year_results,
                "total_count": total_count,
                "date_field_used": date_field,
                "field_type": "datetime_extracted",
                "collection": collection_name,
                "query_type": "yearly_analysis",
                "analysis_method": "atlas_m0_compatible",
                "analysis_summary": f"Grouped {total_count} documents by year extracted from {date_field} field using Atlas M0-friendly approach"
            }, indent=2, default=str)
            
        except Exception as e:
            return json.dumps({"error": f"Atlas-friendly datetime analysis failed: {str(e)}"})
    
    def _handle_monthly_analysis(self, collection, query: str, collection_name: str) -> str:
        """Handle month-based analysis for any collection - Atlas M0 compatible."""
        try:
            # For monthly analysis, we need datetime fields (can't extract month from integer year)
            datetime_fields = self._detect_datetime_fields(collection, collection_name)
            
            if not datetime_fields:
                # Fallback to schema-based detection
                try:
                    schema_info = self.schema_discoverer.get_collection_schema(self.db.name, collection_name)
                    for field_name, field_info in schema_info.get("fields", {}).items():
                        field_type = field_info.get("primary_type", "")
                        if field_type in ["date", "timestamp"] or "date" in field_name.lower():
                            datetime_fields.append(field_name)
                except:
                    pass
            
            if not datetime_fields:
                return json.dumps({
                    "error": f"No datetime fields found in collection '{collection_name}'",
                    "hint": "Monthly analysis requires datetime fields (not just integer years)",
                    "suggestion": "Check if your collection has fields containing full dates or timestamps"
                })
            
            date_field = self._select_best_datetime_field(datetime_fields, query)
            
            # Use Atlas M0-friendly client-side approach for monthly analysis
            return self._execute_atlas_friendly_monthly_analysis(collection, date_field, query, collection_name)
            
        except Exception as e:
            return json.dumps({"error": f"Monthly analysis failed: {str(e)}"})
    
    def _execute_atlas_friendly_monthly_analysis(self, collection, date_field: str, query: str, collection_name: str) -> str:
        """Atlas M0-friendly monthly analysis using client-side aggregation."""
        try:
            # Get all documents with date field
            find_filter = {date_field: {"$type": 9}}  # BSON type 9 = date
            cursor = collection.find(find_filter, {date_field: 1})
            
            # Client-side month/year extraction and counting
            month_counts = {}
            total_count = 0
            docs_processed = 0
            
            for doc in cursor:
                try:
                    date_value = doc.get(date_field)
                    if date_value and hasattr(date_value, 'year') and hasattr(date_value, 'month'):
                        year_month_key = (date_value.year, date_value.month)
                        month_counts[year_month_key] = month_counts.get(year_month_key, 0) + 1
                        total_count += 1
                    
                    docs_processed += 1
                    
                    # Rate limiting for Atlas M0 (only show progress for large datasets)
                    if docs_processed % 500 == 0:  # Only show every 500 docs
                        import time
                        time.sleep(0.1)
                    
                except Exception as e:
                    continue
            
            # Convert to sorted results format
            month_results = []
            for (year, month) in sorted(month_counts.keys()):
                month_results.append({
                    "year": year,
                    "month": month,
                    "count": month_counts[(year, month)]
                })
            
            return json.dumps({
                "results": month_results,
                "date_field_used": date_field,
                "available_datetime_fields": datetime_fields,
                "collection": collection_name,
                "query_type": "monthly_analysis",
                "analysis_method": "atlas_m0_compatible",
                "total_count": total_count
            }, indent=2, default=str)
            
        except Exception as e:
            return json.dumps({"error": f"Atlas-friendly monthly analysis failed: {str(e)}"})
    
    def _handle_category_grouping(self, collection, query: str, collection_name: str) -> str:
        """Handle category-based grouping for any collection."""
        try:
            # Get schema to find categorical fields
            schema_info = self.schema_discoverer.get_collection_schema(self.db.name, collection_name)
            categorical_fields = []
            
            for field_name, field_info in schema_info.get("fields", {}).items():
                field_type = field_info.get("primary_type", "")
                if field_type == "string":
                    categorical_fields.append(field_name)
            
            if not categorical_fields:
                return json.dumps({
                    "error": f"No categorical (string) fields found in collection '{collection_name}'"
                })
            
            # Try to determine which field to group by from the query
            group_field = self._select_grouping_field(categorical_fields, query)
            
            pipeline = [
                {
                    "$group": {
                        "_id": f"${group_field}",
                        "count": {"$sum": 1}
                    }
                },
                {
                    "$sort": {"count": -1}
                },
                {
                    "$limit": 20  # Limit to top 20 categories
                }
            ]
            
            results = list(collection.aggregate(pipeline))
            
            formatted_results = []
            for result in results:
                if result["_id"] is not None:
                    formatted_results.append({
                        "category": result["_id"],
                        "count": result["count"]
                    })
            
            return json.dumps({
                "results": formatted_results,
                "group_field_used": group_field,
                "collection": collection_name,
                "query_type": "category_grouping"
            }, indent=2, default=str)
            
        except Exception as e:
            return json.dumps({"error": f"Category grouping failed: {str(e)}"})
    
    def _execute_pipeline_syntax(self, collection, query: str, collection_name: str) -> str:
        """Execute raw aggregation pipeline syntax."""
        try:
            # This is a simplified parser - in production you'd want more robust parsing
            return json.dumps({
                "error": "Raw aggregation pipeline parsing not yet implemented",
                "hint": "Use descriptive queries like 'group by year' or 'count by category' instead"
            })
        except Exception as e:
            return json.dumps({"error": f"Pipeline syntax execution failed: {str(e)}"})
    
    def _select_best_datetime_field(self, datetime_fields: List[str], query: str) -> str:
        """Select the most appropriate datetime field based on query context and field names."""
        if not datetime_fields:
            return None
        
        query_lower = query.lower()
        
        # Priority order for common datetime field patterns
        field_priorities = [
            # Event/transaction dates
            "created_at", "created_date", "date_created", "creation_date",
            "updated_at", "updated_date", "date_updated", "last_updated",
            "timestamp", "date_time", "datetime", "date",
            
            # Domain-specific patterns
            "closing_date", "opening_date", "start_date", "end_date",
            "event_date", "transaction_date", "order_date", "purchase_date",
            "birth_date", "hire_date", "expiry_date", "due_date",
            
            # Import/system dates
            "import_date", "import_timestamp", "processed_at", "recorded_at"
        ]
        
        # Check if query mentions specific field names
        for field in datetime_fields:
            if field.lower() in query_lower:
                return field
        
        # Check priority fields
        for priority_field in field_priorities:
            if priority_field in datetime_fields:
                return priority_field
        
        # Look for fields containing common date keywords
        for field in datetime_fields:
            field_lower = field.lower()
            if any(keyword in field_lower for keyword in ['date', 'time', 'created', 'updated']):
                return field
        
        # Default to first available datetime field
        return datetime_fields[0]
    
    def _select_grouping_field(self, categorical_fields: List[str], query: str) -> str:
        """Select the most appropriate field for grouping based on query context."""
        query_lower = query.lower()
        
        # Check if query mentions specific field names
        for field in categorical_fields:
            if field.lower() in query_lower:
                return field
        
        # Common grouping field priorities
        field_priorities = ["state", "category", "type", "status", "region", "country"]
        
        for priority_field in field_priorities:
            if priority_field in categorical_fields:
                return priority_field
        
        # Default to first available categorical field
        return categorical_fields[0]
    
    def _extract_year_constraint(self, query: str) -> Optional[dict]:
        """Extract year constraints from query (e.g., 'since 2007', 'after 2010')."""
        query_lower = query.lower()
        
        # Look for "since YYYY" pattern
        since_match = re.search(r'since\s+(\d{4})', query_lower)
        if since_match:
            year = int(since_match.group(1))
            return {"$gte": year}
        
        # Look for "after YYYY" pattern
        after_match = re.search(r'after\s+(\d{4})', query_lower)
        if after_match:
            year = int(after_match.group(1))
            return {"$gt": year}
        
        # Look for "before YYYY" pattern
        before_match = re.search(r'before\s+(\d{4})', query_lower)
        if before_match:
            year = int(before_match.group(1))
            return {"$lt": year}
        
        # Look for "in YYYY" pattern
        in_match = re.search(r'in\s+(\d{4})', query_lower)
        if in_match:
            year = int(in_match.group(1))
            return {"$eq": year}
        
        return None

    def _execute_count_query(self, collection, query: str, collection_name: str) -> str:
        """Execute count operations."""
        try:
            count = collection.count_documents({})
            return json.dumps({
                "count": count,
                "collection": collection_name,
                "query_type": "count"
            })
        except Exception as e:
            return json.dumps({"error": f"Count query execution failed: {str(e)}"})

    def _create_enhanced_tools(self) -> List[BaseTool]:
        """Create enhanced tools for schema-agnostic functionality."""
        
        @tool("mongodb_list_collections", args_schema=CollectionListInput)
        def list_collections(filter_pattern: Optional[str] = None) -> str:
            """List all collections in the MongoDB database."""
            try:
                collections = self.schema_discoverer.get_all_collections(self.db.name)
                
                if filter_pattern:
                    pattern = re.compile(filter_pattern, re.IGNORECASE)
                    collections = [col for col in collections if pattern.search(col)]
                
                # Get basic stats for each collection
                collection_info = []
                for col_name in collections:
                    try:
                        col = self.db[col_name]
                        doc_count = col.count_documents({})
                        collection_info.append({
                            "name": col_name,
                            "document_count": doc_count
                        })
                    except Exception as e:
                        collection_info.append({
                            "name": col_name,
                            "error": str(e)
                        })
                
                result = {
                    "total_collections": len(collection_info),
                    "collections": collection_info
                }
                
                return json.dumps(result, indent=2)
                
            except Exception as e:
                return json.dumps({"error": f"Failed to list collections: {str(e)}"})
        
        return [list_collections]

    def _detect_datetime_fields(self, collection, collection_name: str) -> List[str]:
        """Intelligently detect datetime fields by examining actual data in the collection."""
        try:
            datetime_fields = []
            
            # Sample a few documents to check field types
            sample_docs = list(collection.find().limit(10))
            
            if not sample_docs:
                return datetime_fields
            
            # Analyze each field in the sample documents
            field_type_counts = {}
            
            for doc in sample_docs:
                for field_name, field_value in doc.items():
                    if field_name == '_id':  # Skip ObjectId fields
                        continue
                        
                    if field_name not in field_type_counts:
                        field_type_counts[field_name] = {
                            'datetime_count': 0,
                            'total_count': 0,
                            'sample_values': []
                        }
                    
                    field_info = field_type_counts[field_name]
                    field_info['total_count'] += 1
                    
                    # Check if this field value is a datetime
                    if self._is_datetime_value(field_value):
                        field_info['datetime_count'] += 1
                        if len(field_info['sample_values']) < 3:
                            field_info['sample_values'].append(field_value)
            
            # Determine which fields are consistently datetime
            for field_name, counts in field_type_counts.items():
                # Consider a field as datetime if >80% of its values are datetime
                if counts['total_count'] > 0:
                    datetime_ratio = counts['datetime_count'] / counts['total_count']
                    if datetime_ratio >= 0.8:
                        datetime_fields.append(field_name)
            
            return datetime_fields
            
        except Exception as e:
            # Fallback: return empty list if detection fails
            return []
    
    def _is_datetime_value(self, value) -> bool:
        """Check if a value is a datetime object or can be interpreted as one."""
        from datetime import datetime
        from bson import ObjectId
        
        # Direct datetime check
        if isinstance(value, datetime):
            return True
        
        # String that might be a date
        if isinstance(value, str):
            # Common date patterns
            date_patterns = [
                '%Y-%m-%d', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M:%S.%fZ',
                '%d-%b-%y', '%d-%m-%Y', '%m/%d/%Y', '%Y/%m/%d'
            ]
            
            for pattern in date_patterns:
                try:
                    datetime.strptime(value, pattern)
                    return True
                except:
                    continue
        
        # Timestamp (integer/float)
        if isinstance(value, (int, float)):
            # Reasonable timestamp range (1970-2050)
            if 0 < value < 2524608000:  # Rough timestamp range
                return True
        
        return False


class QueryGenerator:
    """Generates MongoDB queries from natural language descriptions."""
    
    def __init__(self, schema_info: Dict[str, Any]):
        """Initialize query generator with schema information."""
        self.schema = schema_info
        self.field_types = schema_info.get("field_types", {})
        self.sample_values = schema_info.get("sample_values", {})
        
    def generate_from_text(self, text: str, query_type: str = "find") -> Dict[str, Any]:
        """Generate MongoDB query from natural language text."""
        text_lower = text.lower()
        
        if query_type == "find":
            return self._generate_find_query(text_lower)
        elif query_type == "aggregate":
            return self._generate_aggregate_query(text_lower)
        elif query_type == "count":
            return self._generate_count_query(text_lower)
        elif query_type == "distinct":
            return self._generate_distinct_query(text_lower)
        else:
            raise ValueError(f"Unsupported query type: {query_type}")
    
    def _generate_find_query(self, text: str) -> Dict[str, Any]:
        """Generate a find query."""
        query = {}
        projection = {}
        sort = {}
        limit = None
        
        # Extract field conditions
        for field_name, field_info in self.field_types.items():
            if field_name in text:
                field_type = field_info["primary_type"]
                
                # Handle different comparison operators
                if "greater than" in text or ">" in text:
                    if field_type in ["integer", "double"]:
                        value = self._extract_numeric_value(text, field_name)
                        if value is not None:
                            query[field_name] = {"$gt": value}
                
                elif "less than" in text or "<" in text:
                    if field_type in ["integer", "double"]:
                        value = self._extract_numeric_value(text, field_name)
                        if value is not None:
                            query[field_name] = {"$lt": value}
                
                elif "equals" in text or "equal to" in text or "is" in text:
                    value = self._extract_field_value(text, field_name, field_type)
                    if value is not None:
                        query[field_name] = value
        
        # Handle sorting
        if "sort" in text or "order" in text:
            if "ascending" in text or "asc" in text:
                sort_field = self._extract_sort_field(text)
                if sort_field:
                    sort[sort_field] = 1
            elif "descending" in text or "desc" in text:
                sort_field = self._extract_sort_field(text)
                if sort_field:
                    sort[sort_field] = -1
        
        # Handle limit
        limit_match = re.search(r'\b(?:limit|top|first)\s+(\d+)', text)
        if limit_match:
            limit = int(limit_match.group(1))
        
        result = {"filter": query}
        if projection:
            result["projection"] = projection
        if sort:
            result["sort"] = sort
        if limit:
            result["limit"] = limit
            
        return result
    
    def _generate_aggregate_query(self, text: str) -> List[Dict[str, Any]]:
        """Generate an aggregation pipeline."""
        pipeline = []
        
        # Add match stage if conditions are found
        match_conditions = self._extract_match_conditions(text)
        if match_conditions:
            pipeline.append({"$match": match_conditions})
        
        # Add group stage for aggregations
        if "count" in text or "sum" in text or "average" in text or "group" in text:
            group_stage = self._generate_group_stage(text)
            if group_stage:
                pipeline.append(group_stage)
        
        # Add sort stage
        sort_stage = self._generate_sort_stage(text)
        if sort_stage:
            pipeline.append(sort_stage)
        
        # Add limit stage
        limit_match = re.search(r'\b(?:limit|top|first)\s+(\d+)', text)
        if limit_match:
            pipeline.append({"$limit": int(limit_match.group(1))})
        
        return pipeline
    
    def _generate_count_query(self, text: str) -> Dict[str, Any]:
        """Generate a count query."""
        conditions = self._extract_match_conditions(text)
        return {"filter": conditions}
    
    def _generate_distinct_query(self, text: str) -> Dict[str, Any]:
        """Generate a distinct query."""
        field = self._extract_distinct_field(text)
        conditions = self._extract_match_conditions(text)
        
        return {
            "field": field,
            "filter": conditions
        }
    
    def _extract_numeric_value(self, text: str, field_name: str) -> Optional[Union[int, float]]:
        """Extract numeric value from text for a specific field."""
        # Look for numbers near the field name
        pattern = rf"{field_name}.*?(\d+(?:\.\d+)?)"
        match = re.search(pattern, text)
        if match:
            value = match.group(1)
            return float(value) if '.' in value else int(value)
        return None
    
    def _extract_field_value(self, text: str, field_name: str, field_type: str) -> Any:
        """Extract field value from text based on field type."""
        if field_name in self.sample_values:
            # Use sample values to help identify the value
            sample_vals = self.sample_values[field_name]
            for sample in sample_vals:
                if str(sample).lower() in text:
                    return sample
        
        # Fallback to pattern matching
        if field_type == "string":
            # Look for quoted strings or words after the field name
            pattern = rf"{field_name}.*?['\"]([^'\"]+)['\"]"
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        
        return None
    
    def _extract_sort_field(self, text: str) -> Optional[str]:
        """Extract field name for sorting."""
        for field_name in self.field_types.keys():
            if field_name in text:
                return field_name
        return None
    
    def _extract_match_conditions(self, text: str) -> Dict[str, Any]:
        """Extract match conditions from text."""
        conditions = {}
        # This is a simplified implementation
        # In practice, you'd want more sophisticated NLP parsing
        return conditions
    
    def _generate_group_stage(self, text: str) -> Optional[Dict[str, Any]]:
        """Generate group stage for aggregation."""
        # Simplified group stage generation
        if "count" in text:
            return {"$group": {"_id": None, "count": {"$sum": 1}}}
        return None
    
    def _generate_sort_stage(self, text: str) -> Optional[Dict[str, Any]]:
        """Generate sort stage."""
        sort_field = self._extract_sort_field(text)
        if sort_field:
            direction = -1 if "desc" in text else 1
            return {"$sort": {sort_field: direction}}
        return None
    
    def _extract_distinct_field(self, text: str) -> str:
        """Extract field name for distinct operation."""
        for field_name in self.field_types.keys():
            if field_name in text:
                return field_name
        return "_id"  # Default field
    
    def explain_query(self, query: Dict[str, Any]) -> str:
        """Generate human-readable explanation of the query."""
        explanations = []
        
        if "filter" in query and query["filter"]:
            explanations.append(f"Filtering documents with conditions: {query['filter']}")
        
        if "sort" in query:
            explanations.append(f"Sorting by: {query['sort']}")
        
        if "limit" in query:
            explanations.append(f"Limiting results to: {query['limit']} documents")
        
        if "projection" in query:
            explanations.append(f"Returning only fields: {list(query['projection'].keys())}")
        
        return "; ".join(explanations) if explanations else "Simple query with no special conditions"


class QueryValidator:
    """Validates MongoDB queries against collection schema."""
    
    def __init__(self, schema_info: Dict[str, Any]):
        """Initialize validator with schema information."""
        self.schema = schema_info
        self.field_types = schema_info.get("field_types", {})
        
    def validate_query(self, query: Union[Dict, List], query_type: str) -> Dict[str, Any]:
        """Validate a MongoDB query."""
        try:
            if query_type == "find":
                return self._validate_find_query(query)
            elif query_type == "aggregate":
                return self._validate_aggregate_query(query)
            elif query_type in ["count", "distinct"]:
                return self._validate_simple_query(query)
            else:
                return {
                    "valid": False,
                    "error": f"Unknown query type: {query_type}"
                }
        except Exception as e:
            return {
                "valid": False,
                "error": f"Validation error: {str(e)}"
            }
    
    def _validate_find_query(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a find query."""
        issues = []
        
        # Validate filter conditions
        if "filter" in query:
            filter_issues = self._validate_filter(query["filter"])
            issues.extend(filter_issues)
        
        # Validate projection
        if "projection" in query:
            proj_issues = self._validate_projection(query["projection"])
            issues.extend(proj_issues)
        
        # Validate sort
        if "sort" in query:
            sort_issues = self._validate_sort(query["sort"])
            issues.extend(sort_issues)
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "query_type": "find"
        }
    
    def _validate_aggregate_query(self, pipeline: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate an aggregation pipeline."""
        issues = []
        
        for i, stage in enumerate(pipeline):
            stage_issues = self._validate_pipeline_stage(stage, i)
            issues.extend(stage_issues)
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "query_type": "aggregate"
        }
    
    def _validate_simple_query(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Validate count or distinct query."""
        issues = []
        
        if "filter" in query:
            filter_issues = self._validate_filter(query["filter"])
            issues.extend(filter_issues)
        
        if "field" in query:
            field = query["field"]
            if field not in self.field_types and field != "_id":
                issues.append(f"Field '{field}' not found in collection schema")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues
        }
    
    def _validate_filter(self, filter_dict: Dict[str, Any]) -> List[str]:
        """Validate filter conditions."""
        issues = []
        
        for field, condition in filter_dict.items():
            if field not in self.field_types and field != "_id":
                issues.append(f"Field '{field}' not found in collection schema")
                continue
            
            # Validate condition types
            if isinstance(condition, dict):
                for operator, value in condition.items():
                    if operator.startswith("$"):
                        # Validate MongoDB operators
                        if not self._is_valid_operator(operator):
                            issues.append(f"Invalid operator '{operator}' for field '{field}'")
        
        return issues
    
    def _validate_projection(self, projection: Dict[str, Any]) -> List[str]:
        """Validate projection fields."""
        issues = []
        
        for field in projection.keys():
            if field not in self.field_types and field != "_id":
                issues.append(f"Projection field '{field}' not found in collection schema")
        
        return issues
    
    def _validate_sort(self, sort_dict: Dict[str, Any]) -> List[str]:
        """Validate sort fields."""
        issues = []
        
        for field, direction in sort_dict.items():
            if field not in self.field_types and field != "_id":
                issues.append(f"Sort field '{field}' not found in collection schema")
            
            if direction not in [1, -1]:
                issues.append(f"Invalid sort direction '{direction}' for field '{field}'. Must be 1 or -1")
        
        return issues
    
    def _validate_pipeline_stage(self, stage: Dict[str, Any], stage_index: int) -> List[str]:
        """Validate a single pipeline stage."""
        issues = []
        
        stage_type = list(stage.keys())[0] if stage else None
        
        if not stage_type:
            issues.append(f"Empty stage at index {stage_index}")
            return issues
        
        if stage_type == "$match":
            match_issues = self._validate_filter(stage["$match"])
            issues.extend([f"Stage {stage_index} ($match): {issue}" for issue in match_issues])
        
        elif stage_type == "$sort":
            sort_issues = self._validate_sort(stage["$sort"])
            issues.extend([f"Stage {stage_index} ($sort): {issue}" for issue in sort_issues])
        
        # Add more stage validations as needed
        
        return issues
    
    def _is_valid_operator(self, operator: str) -> bool:
        """Check if MongoDB operator is valid."""
        valid_operators = {
            "$eq", "$ne", "$gt", "$gte", "$lt", "$lte", "$in", "$nin",
            "$exists", "$type", "$regex", "$mod", "$text", "$where",
            "$and", "$or", "$not", "$nor", "$all", "$elemMatch", "$size"
        }
        return operator in valid_operators


class QueryExecutor:
    """Executes MongoDB queries safely."""
    
    def __init__(self, collection: Collection):
        """Initialize executor with collection."""
        self.collection = collection
        
    def execute_query(self, query: Union[Dict, List], query_type: str, 
                     limit: int = None) -> Dict[str, Any]:
        """Execute MongoDB query with safety limits."""
        try:
            if query_type == "find":
                return self._execute_find(query, limit)
            elif query_type == "aggregate":
                return self._execute_aggregate(query, limit)
            elif query_type == "count":
                return self._execute_count(query)
            elif query_type == "distinct":
                return self._execute_distinct(query)
            else:
                raise ValueError(f"Unsupported query type: {query_type}")
        
        except PyMongoError as e:
            return {"error": f"MongoDB error: {str(e)}"}
        except Exception as e:
            return {"error": f"Execution error: {str(e)}"}
    
    def _execute_find(self, query: Dict[str, Any], limit: int) -> Dict[str, Any]:
        """Execute find query."""
        filter_query = query.get("filter", {})
        projection = query.get("projection")
        sort = query.get("sort")
        query_limit = query.get("limit", limit)
        
        cursor = self.collection.find(filter_query, projection)
        
        if sort:
            cursor = cursor.sort(list(sort.items()))
        
        if query_limit:
            cursor = cursor.limit(min(query_limit, config.MAX_RESULTS))
        else:
            cursor = cursor.limit(config.MAX_RESULTS)
        
        results = list(cursor)
        
        return {
            "results": results,
            "metadata": {
                "result_count": len(results),
                "query_type": "find"
            }
        }
    
    def _execute_aggregate(self, pipeline: List[Dict[str, Any]], limit: int) -> Dict[str, Any]:
        """Execute aggregation pipeline."""
        # Add safety limit if not present
        has_limit = any("$limit" in stage for stage in pipeline)
        if not has_limit:
            pipeline.append({"$limit": limit or config.MAX_RESULTS})
        
        results = list(self.collection.aggregate(pipeline))
        
        return {
            "results": results,
            "metadata": {
                "result_count": len(results),
                "query_type": "aggregate",
                "pipeline_stages": len(pipeline)
            }
        }
    
    def _execute_count(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Execute count query."""
        filter_query = query.get("filter", {})
        count = self.collection.count_documents(filter_query)
        
        return {
            "results": {"count": count},
            "metadata": {
                "query_type": "count"
            }
        }
    
    def _execute_distinct(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Execute distinct query."""
        field = query.get("field", "_id")
        filter_query = query.get("filter", {})
        
        distinct_values = self.collection.distinct(field, filter_query)
        
        return {
            "results": {"distinct_values": distinct_values},
            "metadata": {
                "query_type": "distinct",
                "field": field,
                "unique_count": len(distinct_values)
            }
        }


# No legacy compatibility needed - simplified system only uses direct imports