"""Text-to-MQL package - Convert natural language to MongoDB queries using LangChain and OpenAI."""

__version__ = "1.0.0"
__author__ = "Text-to-MQL Team"
__description__ = "Convert natural language to MongoDB queries using LangChain and OpenAI"

# Simplified imports for text-to-MQL without agent complexity
from .core import (
    config,
    TextToMQLError, ConfigurationError, DatabaseConnectionError,
    get_logger
)
from .database import (
    SchemaDiscoverer
)
from .core.simple_text_to_mql import (
    SimpleTextToMQL, create_simple_text_to_mql
)

# Public API (simplified)
__all__ = [
    # Core
    'config', 'TextToMQLError', 'ConfigurationError', 
    'DatabaseConnectionError', 'get_logger',
    # Database
    'SchemaDiscoverer',
    # Simplified Text-to-MQL
    'SimpleTextToMQL', 'create_simple_text_to_mql'
] 