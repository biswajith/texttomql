"""Text-to-MQL package - Convert natural language to MongoDB queries using LangChain and OpenAI."""

__version__ = "1.0.0"
__author__ = "Text-to-MQL Team"
__description__ = "Convert natural language to MongoDB queries using LangChain and OpenAI"

# Import key components for easy access
from .core import (
    Config, config,
    TextToMQLError, ConfigurationError, DatabaseConnectionError,
    get_logger
)
from .database import (
    SchemaDiscoverer,
    EnhancedMongoDBTools, MongoDBTools
)
from .agents import (
    TextToMQLAgent, create_text_to_mql_agent
)
from .tools import (
    DemoDataGenerator
)

# Public API
__all__ = [
    # Core
    'Config', 'config', 'TextToMQLError', 'ConfigurationError', 
    'DatabaseConnectionError', 'get_logger',
    # Database
    'SchemaDiscoverer', 'EnhancedMongoDBTools', 'MongoDBTools',
    # Agents
    'TextToMQLAgent', 'create_text_to_mql_agent',
    # Tools
    'DemoDataGenerator'
] 