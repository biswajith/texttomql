#!/usr/bin/env python3
"""
Main application entry point for Text-to-MQL system.

This module provides the main CLI interface for the text-to-MQL system,
handling configuration, logging setup, and application lifecycle.
"""

import sys
import os
import argparse
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from src.core.logger import get_logger, TextToMQLLogger
from src.core.config import Config
from src.core.exceptions import TextToMQLError, ConfigurationError, DatabaseConnectionError
from src.agents.text_to_mql_agent import TextToMQLAgent
from src.tools.demo_data_generator import DemoDataGenerator
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError, ConnectionFailure


def setup_logging(log_level: str = "INFO"):
    """Setup application logging."""
    # Configure the root logger first
    TextToMQLLogger.configure_root_logger(log_level)
    return get_logger(__name__)


def validate_environment():
    """Validate environment and configuration."""
    logger = get_logger(__name__)
    
    try:
        # Validate configuration
        Config.validate()
        logger.info("✅ Configuration validation passed")
        
        # Test MongoDB connection
        client = MongoClient(Config.MONGODB_URI, serverSelectionTimeoutMS=5000)
        client.server_info()
        logger.info("✅ MongoDB connection successful")
        client.close()
        
        return True
        
    except ConfigurationError as e:
        logger.error(f"❌ Configuration error: {e}")
        return False
    except (ServerSelectionTimeoutError, ConnectionFailure) as e:
        logger.error(f"❌ MongoDB connection failed: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Environment validation failed: {e}")
        return False


def run_demo_mode(args):
    """Run the system in demo mode."""
    logger = get_logger(__name__)
    
    try:
        logger.info("🎮 Starting demo mode...")
        
        # Import and run demo
        from demo import TextToMQLDemo
        demo = TextToMQLDemo()
        demo.run_full_demo()
        
        logger.info("✅ Demo completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")
        return False


def run_data_import_mode(args):
    """Run data import mode."""
    logger = get_logger(__name__)
    
    try:
        logger.info("📊 Starting data import mode...")
        
        # Connect to MongoDB
        client = MongoClient(Config.MONGODB_URI)
        db = client[Config.DATABASE_NAME]
        
        # Initialize data generator
        generator = DemoDataGenerator(db)
        
        if args.bank_failures_only:
            logger.info("📈 Importing bank failures data only...")
            generator.load_bank_failures_from_csv()
        else:
            logger.info("🚀 Importing all demo data...")
            generator.generate_all_demo_data()
        
        # Print summary
        summary = generator.get_collections_summary()
        logger.info(f"✅ Data import completed. Database: {summary['database_name']}, Collections: {summary['total_collections']}")
        
        client.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ Data import failed: {e}")
        return False


def run_interactive_mode(args):
    """Run the system in interactive mode."""
    logger = get_logger(__name__)
    
    try:
        logger.info("🤖 Starting interactive mode...")
        
        # Initialize the agent
        agent = TextToMQLAgent(
            mongodb_uri=Config.MONGODB_URI,
            database_name=Config.DATABASE_NAME
        )
        
        logger.info("✅ Agent initialized. Type 'exit' or 'quit' to stop.")
        print("\n" + "="*60)
        print("🚀 Welcome to Text-to-MQL Interactive Mode!")
        print("="*60)
        print("💡 Ask natural language questions about your MongoDB data.")
        print("📋 Examples:")
        print("   - 'What collections are available?'")
        print("   - 'Show me the first 5 users'")
        print("   - 'Find all bank failures in California'")
        print("   - 'Count orders by status'")
        print("⌨️  Type 'exit' or 'quit' to stop.")
        print("="*60 + "\n")
        
        while True:
            try:
                # Get user input
                query = input("🔍 Your question: ").strip()
                
                if query.lower() in ['exit', 'quit', 'bye']:
                    print("👋 Goodbye!")
                    break
                
                if not query:
                    continue
                
                # Process the query
                print("🤔 Processing your request...")
                result = agent.query(query)
                
                # Display results
                if result["success"]:
                    print("✅ Success!")
                    print(f"📄 Response: {result['response']}")
                else:
                    print("❌ Error occurred!")
                    print(f"🔴 Error: {result['error']}")
                
                print("-" * 60)
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                logger.error(f"Error processing query: {e}")
                print(f"❌ An error occurred: {e}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Interactive mode failed: {e}")
        return False


def run_test_mode(args):
    """Run the system in test mode."""
    logger = get_logger(__name__)
    
    try:
        logger.info("🧪 Running test mode...")
        
        # Run unit tests
        import unittest
        
        # Discover and run tests
        test_loader = unittest.TestLoader()
        test_suite = test_loader.discover('tests', pattern='test_*.py')
        
        # Run tests with detailed output
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(test_suite)
        
        if result.wasSuccessful():
            logger.info("✅ All tests passed!")
            return True
        else:
            logger.error(f"❌ Tests failed: {len(result.failures)} failures, {len(result.errors)} errors")
            return False
            
    except Exception as e:
        logger.error(f"❌ Test mode failed: {e}")
        return False


def main():
    """Main application entry point."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Text-to-MQL: Convert natural language to MongoDB queries",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --mode interactive          # Start interactive mode
  python main.py --mode demo                 # Run full demo
  python main.py --mode import               # Import demo data
  python main.py --mode import --bank-failures-only  # Import only bank failures
  python main.py --mode test                 # Run test suite
  python main.py --validate                  # Validate environment only
        """
    )
    
    parser.add_argument(
        "--mode",
        choices=["interactive", "demo", "import", "test"],
        default="interactive",
        help="Application mode to run (default: interactive)"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Logging level (default: INFO)"
    )
    
    parser.add_argument(
        "--bank-failures-only",
        action="store_true",
        help="Import only bank failures data (for import mode)"
    )
    
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate environment and exit"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Text-to-MQL 1.0.0"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging(args.log_level)
    
    try:
        logger.info("🚀 Starting Text-to-MQL System")
        logger.info(f"📋 Mode: {args.mode}, Log Level: {args.log_level}")
        
        # Validate environment
        if not validate_environment():
            logger.error("❌ Environment validation failed. Exiting.")
            return 1
        
        # If just validating, exit here
        if args.validate:
            logger.info("✅ Environment validation successful")
            return 0
        
        # Run the appropriate mode
        success = False
        
        if args.mode == "interactive":
            success = run_interactive_mode(args)
        elif args.mode == "demo":
            success = run_demo_mode(args)
        elif args.mode == "import":
            success = run_data_import_mode(args)
        elif args.mode == "test":
            success = run_test_mode(args)
        else:
            logger.error(f"❌ Unknown mode: {args.mode}")
            return 1
        
        if success:
            logger.info("✅ Application completed successfully")
            return 0
        else:
            logger.error("❌ Application failed")
            return 1
            
    except KeyboardInterrupt:
        logger.info("👋 Application interrupted by user")
        return 0
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code) 