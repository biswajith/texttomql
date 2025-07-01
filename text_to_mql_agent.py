"""Text-to-MQL Agent implementation using LangChain."""

from typing import Dict, List, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.messages import BaseMessage, HumanMessage
from pymongo import MongoClient
from pymongo.database import Database

from config import config
from mongodb_tools import MongoDBTools
from schema_discovery import SchemaDiscoverer


class TextToMQLAgent:
    """Main agent for converting natural language to MongoDB queries."""
    
    def __init__(self, mongodb_uri: str, database_name: str, openai_api_key: str = None):
        """Initialize the text-to-MQL agent.
        
        Args:
            mongodb_uri: MongoDB connection string
            database_name: Name of the database to work with
            openai_api_key: OpenAI API key (optional, can use from config)
        """
        self.mongodb_uri = mongodb_uri
        self.database_name = database_name
        
        # Initialize MongoDB connection
        self.client = MongoClient(mongodb_uri)
        self.db = self.client[database_name]
        
        # Initialize components
        self.schema_discoverer = SchemaDiscoverer(self.db)
        self.mongodb_tools = MongoDBTools(self.db)
        
        # Initialize LLM
        api_key = openai_api_key or config.OPENAI_API_KEY
        if not api_key:
            raise ValueError("OpenAI API key is required")
            
        self.llm = ChatOpenAI(
            api_key=api_key,
            model=config.OPENAI_MODEL,
            temperature=0
        )
        
        # Create agent
        self.agent_executor = self._create_agent()
    
    def _create_agent(self) -> AgentExecutor:
        """Create the LangChain agent with MongoDB tools."""
        
        # Get tools from MongoDB tools
        tools = self.mongodb_tools.create_tools()
        
        # Create system prompt
        system_prompt = """You are a helpful MongoDB query assistant that can work with any database schema.

Your capabilities:
1. Discover and list collections in the database
2. Analyze collection schemas dynamically
3. Generate MongoDB queries from natural language
4. Validate and execute queries safely

Your workflow should be:
1. First, discover available collections if you don't know them
2. Analyze the schema of relevant collections to understand their structure
3. Generate appropriate MongoDB queries based on the natural language request
4. Always validate queries before execution when possible
5. Execute queries and format results in a user-friendly way

Guidelines:
- Always adapt to the specific schema you discover
- Be precise with field names and data types
- Use appropriate MongoDB operators and syntax
- Provide clear explanations of what you're doing
- Handle errors gracefully and suggest alternatives

Remember: You're working with real data, so be careful and always validate before executing queries."""

        # Create prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad")
        ])
        
        # Create agent
        agent = create_tool_calling_agent(self.llm, tools, prompt)
        
        # Create agent executor
        return AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=10
        )
    
    def query(self, natural_language_query: str) -> Dict[str, Any]:
        """Process a natural language query and return results.
        
        Args:
            natural_language_query: User's natural language query
            
        Returns:
            Dictionary containing the response and metadata
        """
        try:
            # Execute the agent
            result = self.agent_executor.invoke({
                "input": natural_language_query
            })
            
            return {
                "success": True,
                "query": natural_language_query,
                "response": result["output"],
                "database": self.database_name
            }
            
        except Exception as e:
            return {
                "success": False,
                "query": natural_language_query,
                "error": str(e),
                "database": self.database_name
            }
    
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