"""Custom exceptions for the text-to-MQL system."""

from typing import Optional, Dict, Any


class TextToMQLError(Exception):
    """Base exception for text-to-MQL system."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self):
        if self.details:
            return f"{self.message} - Details: {self.details}"
        return self.message


class DatabaseConnectionError(TextToMQLError):
    """Exception raised when database connection fails."""
    pass


class SchemaDiscoveryError(TextToMQLError):
    """Exception raised during schema discovery operations."""
    pass


class QueryGenerationError(TextToMQLError):
    """Exception raised during query generation."""
    pass


class QueryValidationError(TextToMQLError):
    """Exception raised during query validation."""
    pass


class QueryExecutionError(TextToMQLError):
    """Exception raised during query execution."""
    pass


class ConfigurationError(TextToMQLError):
    """Exception raised for configuration issues."""
    pass


class DataImportError(TextToMQLError):
    """Exception raised during data import operations."""
    pass


class LLMError(TextToMQLError):
    """Exception raised for LLM-related issues."""
    pass


# Removed agent-specific exceptions as part of simplification
# class ToolCreationError(TextToMQLError):
#     """Exception raised during tool creation."""
#     pass
# 
# class AgentInitializationError(TextToMQLError):
#     """Exception raised during agent initialization."""
#     pass


def handle_exceptions(func):
    """Decorator to handle and log exceptions with context."""
    
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except TextToMQLError:
            # Re-raise our custom exceptions as-is
            raise
        except Exception as e:
            # Wrap other exceptions in our base exception
            raise TextToMQLError(
                f"Unexpected error in {func.__name__}: {str(e)}",
                details={
                    "function": func.__name__,
                    "args": str(args)[:200],  # Truncate for logging
                    "kwargs": str(kwargs)[:200],
                    "original_exception_type": type(e).__name__
                }
            )
    
    return wrapper 