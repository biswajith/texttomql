"""Text-to-MQL package - Convert natural language to MongoDB queries using LangChain and Claude."""

__version__ = "1.0.0"
__author__ = "Text-to-MQL Team"
__description__ = "Convert natural language to MongoDB queries using LangChain and Claude"

# Simplified imports for text-to-MQL without agent complexity
from .core import ConfigurationError, DatabaseConnectionError, TextToMQLError, config, get_logger
from .core.simple_text_to_mql import SimpleTextToMQL, create_simple_text_to_mql
from .database import SchemaDiscoverer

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
