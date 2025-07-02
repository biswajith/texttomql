"""Text-to-MQL Agent implementation following MongoDB's official patterns."""

from typing import Dict, List, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from pymongo import MongoClient
from pymongo.database import Database

# Import both enhanced tools and potential official components  
from ..database.mongodb_tools import EnhancedMongoDBTools, MongoDBTools

# Try to import MongoDB's official checkpointing for conversation memory
try:
    from langgraph.checkpoint.mongodb import MongoDBSaver
    MONGODB_CHECKPOINTING_AVAILABLE = True
except ImportError:
    MONGODB_CHECKPOINTING_AVAILABLE = False
    print("Note: langgraph-checkpoint-mongodb not available. Using in-memory conversation history.")

# Try to import LangGraph for structured workflows
try:
    from langgraph.prebuilt import create_react_agent
    from langgraph.graph import StateGraph, START, END
    from langgraph.graph.message import MessagesState
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    print("Note: langgraph not available. Using standard LangChain agents.")

from ..core.config import config
from ..database.schema_discovery import SchemaDiscoverer
from ..core.logger import get_logger, log_performance
from ..core.exceptions import TextToMQLError, AgentInitializationError, QueryGenerationError, handle_exceptions

logger = get_logger(__name__)


class TextToMQLAgent:
    """Enhanced text-to-MQL agent following MongoDB's official patterns."""
    
    def __init__(self, mongodb_uri: str, database_name: str, openai_api_key: str = None,
                 agent_type: str = "react", enable_memory: bool = True):
        """Initialize the text-to-MQL agent.
        
        Args:
            mongodb_uri: MongoDB connection string
            database_name: Name of the database to work with
            openai_api_key: OpenAI API key (optional, can use from config)
            agent_type: Type of agent ("react" for flexible, "structured" for predictable)
            enable_memory: Whether to enable conversation memory
        """
        self.mongodb_uri = mongodb_uri
        self.database_name = database_name
        self.agent_type = agent_type
        self.enable_memory = enable_memory
        
        # Initialize MongoDB connection
        self.client = MongoClient(mongodb_uri)
        self.db = self.client[database_name]
        
        # Initialize LLM
        api_key = openai_api_key or config.OPENAI_API_KEY
        if not api_key:
            raise ValueError("OpenAI API key is required")
            
        self.llm = ChatOpenAI(
            api_key=api_key,
            model=config.OPENAI_MODEL,
            temperature=0
        )
        
        # Initialize components with LLM for official toolkit integration
        self.schema_discoverer = SchemaDiscoverer(self.client)
        self.mongodb_tools = EnhancedMongoDBTools(self.db, self.llm)
        
        # Initialize conversation memory if enabled
        self.memory = None
        if enable_memory:
            self._setup_memory()
        
        # Create agent based on type
        self.agent_executor = self._create_agent()
    
    def _setup_memory(self):
        """Setup conversation memory using MongoDB checkpointing if available."""
        if MONGODB_CHECKPOINTING_AVAILABLE:
            try:
                # Use MongoDB's official checkpointing for persistent memory
                self.memory = MongoDBSaver(self.client)
                print("✅ Using MongoDB checkpointing for conversation memory")
            except Exception as e:
                print(f"⚠️  MongoDB checkpointing failed: {e}. Using in-memory storage.")
                self.memory = "in_memory"
        else:
            self.memory = "in_memory"
            print("📝 Using in-memory conversation storage")
    
    def _create_agent(self) -> AgentExecutor:
        """Create the appropriate agent based on configuration."""
        if self.agent_type == "react" and LANGGRAPH_AVAILABLE:
            return self._create_react_agent()
        elif self.agent_type == "structured" and LANGGRAPH_AVAILABLE:
            return self._create_structured_agent()
        else:
            return self._create_standard_agent()
    
    def _create_react_agent(self) -> AgentExecutor:
        """Create ReAct agent for dynamic text-to-MQL processing (MongoDB's Pattern 1)."""
        tools = self.mongodb_tools.create_tools()
        
        # Use MongoDB's recommended ReAct pattern with proper recursion limits
        if self.memory and isinstance(self.memory, MongoDBSaver):
            agent = create_react_agent(
                self.llm, 
                tools, 
                checkpointer=self.memory
            )
            print("✅ Created ReAct agent with MongoDB checkpointing")
        else:
            agent = create_react_agent(
                self.llm, 
                tools
            )
            print("📝 Created ReAct agent with in-memory state")
        
        return agent
    
    def _create_structured_agent(self):
        """Create structured workflow agent for predictable text-to-MQL operations (MongoDB's Pattern 2)."""
        # This would implement MongoDB's structured workflow pattern
        # For now, fall back to standard agent
        print("⚠️  Structured agent pattern not yet implemented. Using standard agent.")
        return self._create_standard_agent()
    
    def _create_standard_agent(self) -> AgentExecutor:
        """Create standard LangChain agent as fallback."""
        tools = self.mongodb_tools.create_tools()
        
        # Enhanced system prompt following MongoDB's text-to-MQL workflow
        system_prompt = """You are a MongoDB text-to-MQL specialist following the official MongoDB workflow.

🎯 TEXT-TO-MQL WORKFLOW (from MongoDB's official documentation):
1. Discovery: Use mongodb_list_collections to identify available data
2. Schema Understanding: Use mongodb_schema tools to examine collection structure  
3. Query Generation: Convert natural language to precise MongoDB syntax
4. Validation: Use mongodb_query_checker to verify query correctness
5. Execution: Use mongodb_query to run validated queries

🚀 EFFICIENCY GUIDELINES:
- For analytical queries (counts, breakdowns, aggregations): Use aggregation syntax
- For yearly/temporal analysis: Use aggregation with date operators
- For simple record retrieval: Use find() with sort() and limit()
- Minimize API calls: Think through the full workflow before executing tools

🔧 YOUR CAPABILITIES:
- Dynamic schema discovery for ANY database
- Adaptive query generation based on discovered field types
- Complex query support: aggregations, geospatial, temporal
- Safety validation before execution

💡 QUERY PATTERNS FOR DIFFERENT INTENTS:
- "breakdown by year/month" → Use aggregation queries with date grouping
- "count by category" → Use aggregation queries with grouping
- "last N records" → Use find queries with sorting and limits
- "top N values" → Use aggregation with sorting

📋 PROCESS:
1. Identify query intent (analytical vs retrieval)
2. Choose appropriate query type (aggregate vs find)
3. Generate precise MongoDB syntax
4. Execute efficiently

For yearly analysis of bank failures, use aggregation syntax like:
bank_failures.aggregate with year grouping by closing_date field

Remember: You're schema-agnostic and work with ANY MongoDB database structure!"""

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad")
        ])
        
        agent = create_tool_calling_agent(self.llm, tools, prompt)
        
        return AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=15,  # Increased for complex workflows
            return_intermediate_steps=True
        )
    
    def query(self, natural_language_query: str, thread_id: str = "default") -> Dict[str, Any]:
        """Process a natural language query with conversational context.
        
        Args:
            natural_language_query: User's natural language query
            thread_id: Conversation thread ID for memory management
            
        Returns:
            Dictionary containing the response and metadata
        """
        try:
            # Execute based on agent type
            if self.agent_type == "react" and LANGGRAPH_AVAILABLE:
                # ReAct agent with conversation memory and proper recursion limits
                config = {
                    "configurable": {"thread_id": thread_id},
                    "recursion_limit": 20  # Increase limit for complex queries
                }
                
                result = self.agent_executor.invoke(
                    {"messages": [HumanMessage(content=natural_language_query)]}, 
                    config=config
                )
                response = result["messages"][-1].content if result.get("messages") else str(result)
            else:
                # Standard agent
                result = self.agent_executor.invoke({
                    "input": natural_language_query
                })
                response = result["output"]
            
            return {
                "success": True,
                "query": natural_language_query,
                "response": response,
                "database": self.database_name,
                "thread_id": thread_id,
                "agent_type": self.agent_type
            }
            
        except Exception as e:
            return {
                "success": False,
                "query": natural_language_query,
                "error": str(e),
                "database": self.database_name,
                "thread_id": thread_id,
                "agent_type": self.agent_type
            }
    
    def continue_conversation(self, message: str, thread_id: str) -> Dict[str, Any]:
        """Continue an existing conversation thread."""
        return self.query(message, thread_id)
    
    def get_database_info(self) -> Dict[str, Any]:
        """Get information about the database and its collections."""
        try:
            collections = self.schema_discoverer.get_all_collections()
            
            db_info = {
                "database_name": self.database_name,
                "total_collections": len(collections),
                "collections": []
            }
            
            for col_name in collections[:10]:  # Limit to first 10 for overview
                try:
                    schema_summary = self.schema_discoverer.get_schema_summary(col_name)
                    db_info["collections"].append({
                        "name": col_name,
                        "summary": schema_summary
                    })
                except Exception as e:
                    db_info["collections"].append({
                        "name": col_name,
                        "error": str(e)
                    })
            
            return db_info
            
        except Exception as e:
            return {
                "database_name": self.database_name,
                "error": str(e)
            }
    
    def analyze_collection(self, collection_name: str) -> Dict[str, Any]:
        """Get detailed analysis of a specific collection.
        
        Args:
            collection_name: Name of the collection to analyze
            
        Returns:
            Detailed schema analysis
        """
        try:
            return self.schema_discoverer.analyze_collection(collection_name)
        except Exception as e:
            return {
                "collection": collection_name,
                "error": str(e)
            }
    
    def close(self):
        """Close database connections."""
        if hasattr(self, 'client'):
            self.client.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# Convenience function for quick usage
def create_text_to_mql_agent(mongodb_uri: str, database_name: str, 
                            openai_api_key: str = None) -> TextToMQLAgent:
    """Create a text-to-MQL agent with the given parameters.
    
    Args:
        mongodb_uri: MongoDB connection string
        database_name: Name of the database to work with
        openai_api_key: OpenAI API key (optional)
        
    Returns:
        Configured TextToMQLAgent instance
    """
    return TextToMQLAgent(mongodb_uri, database_name, openai_api_key) 