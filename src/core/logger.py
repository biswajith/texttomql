"""Centralized logging configuration for text-to-MQL system."""

import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


class TextToMQLLogger:
    """Centralized logger for the text-to-MQL system.

    This class manages the creation and configuration of loggers across the application.
    It supports logging to both console and file, with configurable logging levels
    and detailed formatting that includes filename, line number, and function name.
    It also ensures that loggers are cached and reused to prevent duplicate handlers.
    """
    
    _loggers = {}
    
    @classmethod
    def get_logger(
        cls, 
        name: str, 
        level: str = "INFO",
        log_to_file: bool = True,
        log_to_console: bool = True
    ) -> logging.Logger:
        """
        Retrieves an existing logger or creates a new one with the specified configuration.
        
        This class method is the primary way to obtain a logger instance. It ensures that
        only one logger instance exists per name, preventing redundant log handlers.
        Log output can be directed to the console, to a daily rotating file, or both.
        Error-level messages are also separately logged to a dedicated error file.
        
        Args:
            name: The name of the logger to retrieve or create (typically `__name__` of the module).
            level: The minimum logging level to capture (e.g., "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL").
                   Defaults to "INFO".
            log_to_file: If True, logs will be written to daily log files in the 'logs' directory.
                         Defaults to True.
            log_to_console: If True, logs will be printed to the standard output (console).
                            Defaults to True.
            
        Returns:
            A configured `logging.Logger` instance.
        """
        
        if name in cls._loggers:
            return cls._loggers[name]
        
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, level.upper()))
        
        # Clear any existing handlers
        logger.handlers.clear()
        
        # Create formatters with filename and line number
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(filename)s:%(lineno)d - %(funcName)s - %(levelname)s - %(message)s'
        )
        console_formatter = logging.Formatter(
            '%(asctime)s - %(filename)s:%(lineno)d - %(levelname)s - %(message)s'
        )
        
        # Console handler
        if log_to_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(console_formatter)
            console_handler.setLevel(getattr(logging, level.upper()))
            logger.addHandler(console_handler)
        
        # File handler
        if log_to_file:
            log_dir = Path("logs")
            log_dir.mkdir(exist_ok=True)
            
            # Main log file
            log_file = log_dir / f"text_to_mql_{datetime.now().strftime('%Y%m%d')}.log"
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(detailed_formatter)
            file_handler.setLevel(logging.DEBUG)  # Always capture debug in files
            logger.addHandler(file_handler)
            
            # Error log file
            error_log_file = log_dir / f"text_to_mql_errors_{datetime.now().strftime('%Y%m%d')}.log"
            error_handler = logging.FileHandler(error_log_file)
            error_handler.setFormatter(detailed_formatter)
            error_handler.setLevel(logging.ERROR)
            logger.addHandler(error_handler)
        
        # Prevent propagation to root logger
        logger.propagate = False
        
        cls._loggers[name] = logger
        return logger
    
    @classmethod
    def configure_root_logger(cls, level: str = "INFO"):
        """Configure the root logger."""
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, level.upper()))
        
        # Remove default handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Add our custom handler
        cls.get_logger("root", level)


def get_logger(name: str, level: str = "INFO") -> logging.Logger:
    """Convenience function to get a logger.
    
    Args:
        name: Logger name (usually __name__)
        level: Logging level
        
    Returns:
        Configured logger instance
    """
    # Get level from environment variable if not specified
    env_level = os.getenv("LOG_LEVEL", level).upper()
    
    return TextToMQLLogger.get_logger(
        name=name,
        level=env_level,
        log_to_file=os.getenv("LOG_TO_FILE", "true").lower() == "true",
        log_to_console=os.getenv("LOG_TO_CONSOLE", "true").lower() == "true"
    )


def log_function_call(func):
    """Decorator to log function calls and their duration."""
    
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        start_time = datetime.now()
        
        logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        
        try:
            result = func(*args, **kwargs)
            duration = (datetime.now() - start_time).total_seconds()
            logger.debug(f"{func.__name__} completed successfully in {duration:.2f}s")
            return result
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            logger.error(f"{func.__name__} failed after {duration:.2f}s: {str(e)}")
            raise
    
    return wrapper


def log_performance(operation_name: str):
    """Decorator to log performance metrics for operations."""
    
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)
            start_time = datetime.now()
            
            logger.info(f"Starting {operation_name}")
            
            try:
                result = func(*args, **kwargs)
                duration = (datetime.now() - start_time).total_seconds()
                logger.info(f"{operation_name} completed in {duration:.2f}s")
                return result
                
            except Exception as e:
                duration = (datetime.now() - start_time).total_seconds()
                logger.error(f"{operation_name} failed after {duration:.2f}s: {str(e)}")
                raise
        
        return wrapper
    return decorator 