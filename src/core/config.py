"""Configuration module for text-to-MQL implementation."""

import os
from typing import List, Optional
from dotenv import load_dotenv
from .logger import get_logger
from .exceptions import ConfigurationError

# Load environment variables
load_dotenv()

logger = get_logger(__name__)

class Config:
    """Configuration settings for the text-to-MQL application.
    
    This class loads various application settings from environment variables,
    providing default values where environment variables are not set. It includes
    configurations for MongoDB connection, OpenAI API, Redis caching, and general
    application behavior. It also provides a validation method to ensure critical
    settings are properly configured before application startup.
    """
    
    # MongoDB settings
    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "demo_database")
    
    # OpenAI settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4.1-nano")
    
    # Application settings
    SCHEMA_CACHE_TTL: int = int(os.getenv("SCHEMA_CACHE_TTL", "3600"))  # 1 hour
    MAX_SAMPLE_SIZE: int = int(os.getenv("MAX_SAMPLE_SIZE", "100"))
    QUERY_TIMEOUT: int = int(os.getenv("QUERY_TIMEOUT", "30"))  # seconds
    MAX_RESULTS: int = int(os.getenv("MAX_RESULTS", "50"))
    
    # Redis cache settings
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")
    REDIS_ENABLED: bool = os.getenv("REDIS_ENABLED", "true").lower() == "true"
    REDIS_KEY_PREFIX: str = os.getenv("REDIS_KEY_PREFIX", "texttomql:")
    REDIS_CACHE_TTL: int = int(os.getenv("REDIS_CACHE_TTL", "3600"))  # Cache TTL in seconds
    
    # API security settings
    API_KEY: str = os.getenv("API_KEY", "")
    API_AUTH_DISABLED: bool = os.getenv("API_AUTH_DISABLED", "false").lower() == "true"
    CORS_ALLOWED_ORIGINS: List[str] = [
        o.strip() for o in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()
    ]
    
    # LangSmith settings (optional) - removed agent-specific settings
    # LANGCHAIN_TRACING_V2: str = os.getenv("LANGCHAIN_TRACING_V2", "false")
    # LANGCHAIN_API_KEY: str = os.getenv("LANGCHAIN_API_KEY", "")
    # LANGCHAIN_PROJECT: str = os.getenv("LANGCHAIN_PROJECT", "text-to-mql")
    
    @classmethod
    def validate(cls) -> bool:
        """
        Validates the presence and correctness of critical configuration settings.
        
        This class method checks if essential environment variables like `OPENAI_API_KEY`
        and `MONGODB_URI` are set. It also verifies that numerical configuration values
        such as `SCHEMA_CACHE_TTL`, `MAX_SAMPLE_SIZE`, `QUERY_TIMEOUT`, and `MAX_RESULTS`
        are positive integers. If any validation fails, a `ConfigurationError` is raised.
        
        Returns:
            True if all required configurations are present and valid.
            
        Raises:
            ConfigurationError: If any mandatory configuration setting is missing or invalid.
        """
        logger.info("Validating configuration...")
        
        try:
            if not cls.OPENAI_API_KEY:
                raise ConfigurationError("OPENAI_API_KEY is required")
            if not cls.MONGODB_URI:
                raise ConfigurationError("MONGODB_URI is required")
            
            # Validate integer fields
            if cls.SCHEMA_CACHE_TTL <= 0:
                raise ConfigurationError("SCHEMA_CACHE_TTL must be positive")
            if cls.MAX_SAMPLE_SIZE <= 0:
                raise ConfigurationError("MAX_SAMPLE_SIZE must be positive")
            if cls.QUERY_TIMEOUT <= 0:
                raise ConfigurationError("QUERY_TIMEOUT must be positive")
            if cls.MAX_RESULTS <= 0:
                raise ConfigurationError("MAX_RESULTS must be positive")
            
            logger.info("Configuration validation successful")
            return True
            
        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            raise

# Global config instance
config = Config() 