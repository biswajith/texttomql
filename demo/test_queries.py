#!/usr/bin/env python3
"""
Natural Language Query Testing Script - SIMPLIFIED VERSION
==========================================================

This script tests natural language to MongoDB query conversion using the 
simplified text-to-MQL system (no longer using complex agents).

NOTE: This file has been updated as part of the simplification plan.
The complex TextToMQLAgent has been replaced with SimpleTextToMQL.
"""

import os
import sys
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.core.config import config
from src.core.simple_text_to_mql import SimpleTextToMQL
from src.core.logger import get_logger
from src.core.exceptions import TextToMQLError, ConfigurationError

logger = get_logger(__name__)


class SimplifiedQueryTester:
    """Tests natural language queries using the simplified text-to-MQL system."""
    
    def __init__(self):
        """Initialize the simplified query tester."""
        self.processor = None
        self.setup_processor()
    
    def setup_processor(self):
        """Set up the simplified text-to-MQL processor."""
        logger.info("Setting up Simplified Text-to-MQL Processor...")
        print("🤖 Setting up Simplified Text-to-MQL Processor...")
        
        # Validate configuration
        try:
            config.validate()
            logger.info("Configuration validation successful")
            print("✅ Configuration validated")
        except ConfigurationError as e:
            logger.error(f"Configuration error: {e}")
            print(f"❌ Configuration error: {e}")
            print("Please set your environment variables:")
            print("- MONGODB_URI: Your MongoDB connection string")
            print("- OPENAI_API_KEY: Your OpenAI API key")
            raise
        
        # Initialize simplified processor
        try:
            print("   Using simplified architecture without agent complexity")
            
            self.processor = SimpleTextToMQL(
                mongodb_uri=config.MONGODB_URI,
                database_name=config.DATABASE_NAME,
                openai_api_key=config.OPENAI_API_KEY
            )
            logger.info("Simplified text-to-MQL processor initialized successfully")
            print("✅ Simplified processor initialized successfully!")
        except Exception as e:
            logger.error(f"Failed to initialize processor: {e}")
            print(f"❌ Failed to initialize processor: {e}")
            raise
    
    def check_data_availability(self):
        """Check if the required data is available."""
        print("🔍 Checking data availability...")
        
        try:
            db_info = self.processor.get_database_info()
            
            if "error" in db_info:
                print(f"❌ Error checking data: {db_info['error']}")
                return False
            
            total_collections = db_info.get("total_collections", 0)
            bank_failures_count = 0
            
            # Look for bank failures in collection stats
            for col_stat in db_info.get("collection_stats", []):
                if col_stat["name"] == "bank_failures":
                    bank_failures_count = col_stat.get("document_count", 0)
                    break
            
            if bank_failures_count > 0:
                print(f"✅ Found {bank_failures_count} bank failure records")
                print(f"📊 Total collections: {total_collections}")
                return True
            else:
                print("❌ No bank failures data found!")
                print("💡 Please run data setup first:")
                print("   python setup_data.py setup")
                return False
                
        except Exception as e:
            logger.error(f"Error checking data: {e}")
            print(f"❌ Error checking data: {e}")
            return False
    
    def run_basic_workflow_tests(self):
        """Test basic text-to-MQL workflow."""
        print("\n🎯 Basic Text-to-MQL Workflow Tests")
        print("Simplified single-turn query processing")
        print("=" * 80)
        
        # Basic workflow queries
        basic_queries = [
            "How many bank failures are in the database?",
            "Show me 3 bank failures",
            "Find bank failures in Texas",
            "Count bank failures by state",
            "Show me the most recent bank failure"
        ]
        
        for i, query in enumerate(basic_queries, 1):
            print(f"\n🔍 Query {i}: {query}")
            print("-" * 60)
            
            try:
                logger.debug(f"Executing basic query: {query}")
                result = self.processor.query(query)
                
                if result["success"]:
                    logger.debug(f"Query successful: {query}")
                    print(f"✅ Success:")
                    print(f"💬 {result['natural_response']}")
                    print(f"⚡ Execution time: {result.get('execution_time', 'unknown')}")
                    print(f"📊 Results: {result.get('result_count', 0)}")
                else:
                    logger.warning(f"Query failed: {query} - Error: {result['error']}")
                    print(f"❌ Error: {result['error']}")
                    
            except Exception as e:
                logger.error(f"Exception during query '{query}': {e}")
                print(f"❌ Exception: {e}")
    
    def run_advanced_query_tests(self):
        """Test advanced natural language queries."""
        print("\n🚀 Advanced Query Tests")
        print("Testing complex operations with simplified architecture")
        print("=" * 60)
        
        advanced_queries = [
            "Find all bank failures in California ordered by closing date",
            "Show me banks that failed in 2023", 
            "Which state has the most bank failures?",
            "Find banks with 'First' in their name",
            "Count bank failures by year"
        ]
        
        for i, query in enumerate(advanced_queries, 1):
            print(f"\n💡 Advanced Query {i}: {query}")
            print("-" * 50)
            
            try:
                logger.debug(f"Executing advanced query: {query}")
                result = self.processor.query(query)
                
                if result["success"]:
                    logger.debug(f"Advanced query successful: {query}")
                    print(f"✅ Success:")
                    print(f"💬 {result['natural_response']}")
                    print(f"🔍 MongoDB Query: {result.get('mql_query', 'N/A')}")
                    print(f"⚡ Execution time: {result.get('execution_time', 'unknown')}")
                else:
                    logger.warning(f"Advanced query failed: {query} - Error: {result['error']}")
                    print(f"❌ Error: {result['error']}")
                    
            except Exception as e:
                logger.error(f"Exception during advanced query '{query}': {e}")
                print(f"❌ Exception: {e}")
    
    def run_interactive_mode(self):
        """Run interactive query testing mode."""
        print("\n💬 Interactive Query Testing Mode")
        print("=" * 40)
        print("Ask questions about the bank failures data in natural language.")
        print("Type 'exit', 'quit', or 'q' to stop.")
        print("\n💡 Example queries:")
        print("  - How many banks failed in 2023?")
        print("  - Which banks failed in Texas?")
        print("  - Show me failures by year")
        print("  - What regions have the most failures?")
        print()
        
        while True:
            try:
                query = input("🤔 Your question: ").strip()
                
                if not query:
                    continue
                
                if query.lower() in ['exit', 'quit', 'q']:
                    print("👋 Goodbye!")
                    break
                
                print("\n🔄 Processing your query...")
                result = self.processor.query(query)
                
                if result["success"]:
                    print(f"\n✅ Answer:")
                    print(f"💬 {result['natural_response']}")
                    print(f"⚡ Execution time: {result.get('execution_time', 'unknown')}")
                    if result.get('result_count', 0) > 0:
                        print(f"📊 Found {result['result_count']} results")
                else:
                    print(f"\n❌ Error: {result['error']}")
                
                print()  # Add spacing
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                logger.error(f"Error in interactive mode: {e}")
                print(f"❌ An error occurred: {e}")
    
    def run_performance_tests(self):
        """Test performance with schema caching."""
        print("\n⚡ Performance Tests")
        print("Testing schema caching performance")
        print("=" * 40)
        
        # Test queries to measure performance
        test_queries = [
            "Count all bank failures",  # First query (cache miss)
            "Count all bank failures",  # Second query (cache hit)
            "Show me 5 bank failures",  # Third query (cache hit)
        ]
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n🔍 Performance Test {i}: {query}")
            
            try:
                result = self.processor.query(query)
                
                if result["success"]:
                    execution_time = result.get('execution_time', 'unknown')
                    print(f"✅ Success - Execution time: {execution_time}")
                    if i > 1:
                        print("   (Should be faster due to schema caching)")
                else:
                    print(f"❌ Error: {result['error']}")
                    
            except Exception as e:
                print(f"❌ Exception: {e}")
        
        # Show cache statistics
        try:
            cache_stats = self.processor.get_cache_stats()
            print(f"\n📊 Cache Statistics:")
            print(f"   Connected: {cache_stats.get('connected', False)}")
            print(f"   Enabled: {cache_stats.get('enabled', False)}")
            if cache_stats.get('cached_keys_count'):
                print(f"   Cached keys: {cache_stats['cached_keys_count']}")
        except Exception as e:
            print(f"⚠️  Could not get cache stats: {e}")
    
    def cleanup(self):
        """Clean up resources."""
        if self.processor:
            self.processor.close()
    
    def run_all_tests(self):
        """Run all test scenarios."""
        print("\n🚀 Running All Simplified Text-to-MQL Tests")
        print("=" * 60)
        
        try:
            # Check data availability
            if not self.check_data_availability():
                print("❌ Cannot run tests without data. Please set up demo data first.")
                return False
            
            # Run test suites
            self.run_basic_workflow_tests()
            self.run_advanced_query_tests()
            self.run_performance_tests()
            
            print("\n✅ All tests completed!")
            print("\n💬 To run interactive mode:")
            print("   python test_queries.py interactive")
            
            return True
            
        except Exception as e:
            logger.error(f"Test suite failed: {e}")
            print(f"❌ Test suite failed: {e}")
            return False
        finally:
            self.cleanup()


def main():
    """Main entry point for query testing."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test simplified text-to-MQL queries")
    parser.add_argument(
        "mode",
        choices=["all", "basic", "advanced", "interactive", "performance"],
        default="all",
        nargs="?",
        help="Test mode to run"
    )
    
    args = parser.parse_args()
    
    # Create tester
    tester = SimplifiedQueryTester()
    
    try:
        if args.mode == "all":
            success = tester.run_all_tests()
        elif args.mode == "basic":
            if tester.check_data_availability():
                tester.run_basic_workflow_tests()
                success = True
            else:
                success = False
        elif args.mode == "advanced":
            if tester.check_data_availability():
                tester.run_advanced_query_tests()
                success = True
            else:
                success = False
        elif args.mode == "interactive":
            if tester.check_data_availability():
                tester.run_interactive_mode()
                success = True
            else:
                success = False
        elif args.mode == "performance":
            if tester.check_data_availability():
                tester.run_performance_tests()
                success = True
            else:
                success = False
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n👋 Interrupted by user")
        return 0
    except Exception as e:
        logger.error(f"Test runner failed: {e}")
        print(f"❌ Test runner failed: {e}")
        return 1
    finally:
        tester.cleanup()


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code) 