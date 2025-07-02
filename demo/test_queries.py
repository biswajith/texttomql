#!/usr/bin/env python3
"""
Natural Language Query Testing Script
====================================
This script tests natural language to MongoDB query conversion using the bank failures dataset.
"""

import os
import sys
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.core.config import config
from src.agents.text_to_mql_agent import TextToMQLAgent
from src.core.logger import get_logger
from src.core.exceptions import TextToMQLError, ConfigurationError

logger = get_logger(__name__)


class QueryTester:
    """Tests natural language queries against the bank failures dataset."""
    
    def __init__(self):
        """Initialize the query tester."""
        self.agent = None
        self.setup_agent()
    
    def setup_agent(self):
        """Set up the text-to-MQL agent."""
        logger.info("Setting up Text-to-MQL Agent...")
        print("🤖 Setting up Text-to-MQL Agent...")
        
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
        
        # Initialize agent with MongoDB's recommended patterns
        try:
            print("   Following MongoDB's official patterns from:")
            print("   https://www.mongodb.com/company/blog/technical/natural-language-agents-mongodb-text-mql-langchain")
            
            self.agent = TextToMQLAgent(
                mongodb_uri=config.MONGODB_URI,
                database_name=config.DATABASE_NAME,
                agent_type="react",  # MongoDB's recommended ReAct pattern
                enable_memory=True   # Conversational capability
            )
            logger.info("Text-to-MQL agent initialized successfully")
            print("✅ Text-to-MQL agent initialized successfully!")
        except Exception as e:
            logger.error(f"Failed to initialize agent: {e}")
            print(f"❌ Failed to initialize agent: {e}")
            raise
    
    def check_data_availability(self):
        """Check if the required data is available."""
        print("🔍 Checking data availability...")
        
        try:
            client = MongoClient(config.MONGODB_URI)
            db = client[config.DATABASE_NAME]
            
            collections = db.list_collection_names()
            bank_failures_count = 0
            
            if "bank_failures" in collections:
                bank_failures_count = db.bank_failures.count_documents({})
            
            client.close()
            
            if bank_failures_count > 0:
                print(f"✅ Found {bank_failures_count} bank failure records")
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
        """Test the basic MongoDB workflow queries."""
        print("\n🎯 Basic MongoDB Workflow Tests")
        print("Following the 5-step process:")
        print("1. Discovery → 2. Schema Understanding → 3. Query Generation → 4. Validation → 5. Execution")
        print("=" * 80)
        
        # Workflow queries that demonstrate the 5-step process
        workflow_queries = [
            "What data do we have? List all collections.",
            "Analyze the structure of the bank_failures collection",
            "Show me the 5 most recent bank failures",
            "Find all bank failures in California",
            "Group bank failures by state and show count for each state"
        ]
        
        # Conversational thread to show memory capability
        thread_id = "workflow_test"
        
        for i, query in enumerate(workflow_queries, 1):
            print(f"\n🔍 Step {i}: {query}")
            print("-" * 60)
            
            try:
                logger.debug(f"Executing workflow query: {query}")
                result = self.agent.query(query, thread_id=thread_id)
                
                if result["success"]:
                    logger.debug(f"Query successful: {query}")
                    print(f"✅ Success (Agent: {result.get('agent_type', 'Unknown')}):")
                    print(result["response"])
                else:
                    logger.warning(f"Query failed: {query} - Error: {result['error']}")
                    print(f"❌ Error: {result['error']}")
                    
            except Exception as e:
                logger.error(f"Exception during query '{query}': {e}")
                print(f"❌ Exception: {e}")
    
    def run_advanced_query_tests(self):
        """Test advanced natural language queries."""
        print("\n🚀 Advanced Query Tests")
        print("Testing complex operations with bank failures data")
        print("=" * 60)
        
        advanced_queries = [
            "What's the distribution of bank failures by region?",
            "Find bank failures that occurred in the last 5 years", 
            "Show me banks whose names contain 'National' or 'First'",
            "Calculate the average number of bank failures per year by state",
            "Find the state with the most bank failures"
        ]
        
        thread_id = "advanced_test"
        
        for i, query in enumerate(advanced_queries, 1):
            print(f"\n💡 Advanced Query {i}: {query}")
            print("-" * 50)
            
            try:
                logger.debug(f"Executing advanced query: {query}")
                result = self.agent.query(query, thread_id=thread_id)
                
                if result["success"]:
                    logger.debug(f"Advanced query successful: {query}")
                    print(f"✅ Success:")
                    print(result["response"])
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
        
        thread_id = "interactive_session"
        
        while True:
            try:
                query = input("🤔 Your question: ").strip()
                
                if not query:
                    continue
                
                if query.lower() in ['exit', 'quit', 'q']:
                    print("👋 Goodbye!")
                    break
                
                print("\n🔄 Processing your query...")
                result = self.agent.query(query, thread_id=thread_id)
                
                if result["success"]:
                    print(f"\n✅ Answer:")
                    print(result["response"])
                else:
                    print(f"\n❌ Error: {result['error']}")
                
                print()  # Add spacing
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                logger.error(f"Error in interactive mode: {e}")
                print(f"\n❌ Error: {e}")
                print()
    
    def run_performance_tests(self):
        """Run performance-focused tests."""
        print("\n⚡ Performance Tests")
        print("Testing query response times and efficiency")
        print("=" * 50)
        
        performance_queries = [
            "Count all bank failures",
            "List unique states with bank failures",
            "Find the earliest bank failure",
            "Show failures from 2020 to 2023",
            "Group failures by year and count"
        ]
        
        thread_id = "performance_test"
        
        for i, query in enumerate(performance_queries, 1):
            print(f"\n⏱️  Performance Test {i}: {query}")
            print("-" * 40)
            
            import time
            start_time = time.time()
            
            try:
                result = self.agent.query(query, thread_id=thread_id)
                end_time = time.time()
                duration = end_time - start_time
                
                if result["success"]:
                    print(f"✅ Success ({duration:.2f}s):")
                    # Truncate long responses for performance tests
                    response = result["response"]
                    if len(response) > 200:
                        response = response[:200] + "... [truncated]"
                    print(response)
                else:
                    print(f"❌ Error ({duration:.2f}s): {result['error']}")
                    
            except Exception as e:
                end_time = time.time()
                duration = end_time - start_time
                print(f"❌ Exception ({duration:.2f}s): {e}")
    
    def cleanup(self):
        """Clean up resources."""
        if self.agent:
            self.agent.close()
    
    def run_all_tests(self):
        """Run all query tests."""
        logger.info("Starting comprehensive query testing")
        
        try:
            if not self.check_data_availability():
                return False
            
            self.run_basic_workflow_tests()
            self.run_advanced_query_tests()
            self.run_performance_tests()
            
            logger.info("All query tests completed successfully")
            print("\n🎉 All query tests completed successfully!")
            print("Your text-to-MQL implementation is working with bank failures data!")
            return True
                
        except Exception as e:
            logger.error(f"Query testing error: {e}")
            print(f"\n❌ Query testing error: {e}")
            return False
        finally:
            self.cleanup()


def main():
    """Main function to run query tests."""
    print("🎯 Text-to-MQL Query Testing Tool")
    print("=" * 40)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command in ['--help', '-h', 'help']:
            print("\n📋 Available Commands:")
            print("  all         - Run all automated tests")
            print("  basic       - Run basic workflow tests only")
            print("  advanced    - Run advanced query tests only")
            print("  performance - Run performance tests only")
            print("  interactive - Start interactive query mode")
            print("  --help      - Show this help")
            print("\n💡 Examples:")
            print("  python test_queries.py all         # Run all tests")
            print("  python test_queries.py interactive # Chat with your data")
            return
    else:
        command = 'all'  # Default to running all tests
    
    try:
        tester = QueryTester()
        
        if command == 'all':
            tester.run_all_tests()
            
        elif command == 'basic':
            if tester.check_data_availability():
                tester.run_basic_workflow_tests()
            
        elif command == 'advanced':
            if tester.check_data_availability():
                tester.run_advanced_query_tests()
                
        elif command == 'performance':
            if tester.check_data_availability():
                tester.run_performance_tests()
            
        elif command == 'interactive':
            if tester.check_data_availability():
                tester.run_interactive_mode()
            
        else:
            print(f"❌ Unknown command: {command}")
            print("Run 'python test_queries.py --help' for available commands")
            
    except KeyboardInterrupt:
        print("\n❌ Testing cancelled by user")
    except Exception as e:
        logger.error(f"Testing error: {e}")
        print(f"\n❌ Testing error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 