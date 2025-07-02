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
from ..core.exceptions import ToolCreationError, QueryExecutionError, handle_exceptions

logger = get_logger(__name__)


class MongoDBToolsError(Exception):
    """Custom exception for MongoDB tools errors."""
    pass


class CollectionListInput(BaseModel):
    """Input for listing collections."""
    filter_pattern: Optional[str] = Field(
        default=None, 
        description="Optional regex pattern to filter collection names"
    )


class SchemaAnalysisInput(BaseModel):
    """Input for schema analysis."""
    collection_name: str = Field(description="Name of the collection to analyze")
    sample_size: Optional[int] = Field(
        default=None, 
        description="Number of documents to sample for analysis"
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
    """Enhanced MongoDB tools that combine official MongoDB toolkit with schema-agnostic capabilities."""
    
    def __init__(self, database: Database, llm=None):
        """Initialize MongoDB tools with both official and custom implementations."""
        self.db = database
        self.llm = llm
        # Create client from database for schema discoverer
        self.client = database.client
        self.schema_discoverer = SchemaDiscoverer(self.client)
        
        # Try to use official MongoDB toolkit if available
        if MONGODB_TOOLKIT_AVAILABLE and llm:
            try:
                # Create MongoDB database wrapper as per official blog
                self.mongodb_db = MongoDBDatabase(database=database)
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
        """Create all MongoDB tools for the agent following MongoDB's patterns."""
        tools = []
        
        # Add official MongoDB tools if available
        if self.use_official_toolkit:
            try:
                official_tools = self.official_toolkit.get_tools()
                tools.extend(official_tools)
                print(f"✅ Added {len(official_tools)} official MongoDB tools")
            except Exception as e:
                print(f"⚠️  Error getting official tools: {e}")
        
        # Add our schema-agnostic enhancement tools
        enhanced_tools = self._create_enhanced_tools()
        tools.extend(enhanced_tools)
        print(f"📈 Added {len(enhanced_tools)} schema-agnostic enhancement tools")
        
        return tools
    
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


# Legacy class for backward compatibility
class MongoDBTools(EnhancedMongoDBTools):
    """Backward compatibility wrapper."""
    def __init__(self, database: Database):
        super().__init__(database, llm=None)