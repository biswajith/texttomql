"""Enhanced demo script showcasing MongoDB's text-to-MQL patterns."""

import os
import sys
from typing import List, Dict, Any
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.core.config import config
from src.agents.text_to_mql_agent import TextToMQLAgent
from src.tools.demo_data_generator import DemoDataGenerator
from src.core.logger import get_logger
from src.core.exceptions import TextToMQLError, ConfigurationError, DatabaseConnectionError

logger = get_logger(__name__)


class TextToMQLDemo:
    """Demo class for showcasing text-to-MQL functionality."""
    
    def __init__(self):
        """Initialize the demo."""
        self.agent = None
        self.setup_demo()
    
    def setup_demo(self):
        """Set up the demo environment."""
        logger.info("🚀 Setting up Text-to-MQL Demo...")
        print("🚀 Setting up Text-to-MQL Demo...")
        
        # Validate configuration
        try:
            config.validate()
            logger.info("Configuration validation successful")
        except ConfigurationError as e:
            logger.error(f"Configuration error: {e}")
            print(f"❌ Configuration error: {e}")
            print("Please set your environment variables:")
            print("- MONGODB_URI: Your MongoDB connection string")
            print("- OPENAI_API_KEY: Your OpenAI API key")
            raise
        
        # Initialize agent with MongoDB's recommended patterns
        try:
            logger.info("Initializing Enhanced Text-to-MQL Agent...")
            print("🤖 Initializing Enhanced Text-to-MQL Agent...")
            print("   Following MongoDB's official patterns from:")
            print("   https://www.mongodb.com/company/blog/technical/natural-language-agents-mongodb-text-mql-langchain")
            
            self.agent = TextToMQLAgent(
                mongodb_uri=config.MONGODB_URI,
                database_name=config.DATABASE_NAME,
                agent_type="react",  # MongoDB's recommended ReAct pattern
                enable_memory=True   # Conversational capability
            )
            logger.info("Enhanced agent initialized successfully")
            print("✅ Enhanced agent initialized successfully!")
        except Exception as e:
            logger.error(f"Failed to initialize agent: {e}")
            print(f"❌ Failed to initialize agent: {e}")
            raise
    
    def setup_demo_data(self):
        """Set up demo data if needed."""
        logger.info("Setting up demo data...")
        print("\n📊 Setting up demo data...")
        
        try:
            # Generate demo data
            client = MongoClient(config.MONGODB_URI)
            db = client[config.DATABASE_NAME]
            generator = DemoDataGenerator(db)
            generator.generate_all_demo_data()
            client.close()
            
            logger.info("Demo data generation completed successfully")
            print("✅ Demo data generated!")
                
        except PyMongoError as e:
            logger.error(f"Database error setting up demo data: {e}")
            print(f"❌ Database error setting up demo data: {e}")
            raise DatabaseConnectionError(f"Failed to setup demo data: {e}")
        except Exception as e:
            logger.error(f"Error setting up demo data: {e}")
            print(f"❌ Error setting up demo data: {e}")
            raise
    
    def run_mongodb_workflow_demo(self):
        """Demonstrate MongoDB's official text-to-MQL workflow."""
        logger.info("Starting MongoDB workflow demo")
        print("\n🎯 MongoDB's Official Text-to-MQL Workflow Demo")
        print("Following the 5-step process:")
        print("1. Discovery → 2. Schema Understanding → 3. Query Generation → 4. Validation → 5. Execution")
        print("=" * 70)
        
        # Workflow queries that demonstrate the 5-step process
        workflow_queries = [
            "What data do we have? List all collections.",
            "Analyze the structure of the users collection",
            "Show me the top 3 users with highest salaries",
            "Find all users in the Engineering department",
            "Group users by department and show average salaries"
        ]
        
        # Conversational thread to show memory capability
        thread_id = "workflow_demo"
        
        for i, query in enumerate(workflow_queries, 1):
            print(f"\n🔍 Step {i}: {query}")
            print("-" * 50)
            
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
    
    def run_complex_queries_demo(self):
        """Run advanced query demonstrations."""
        logger.info("Starting advanced queries demo")
        print("\n🚀 Advanced Query Capabilities Demo")
        print("Showcasing complex operations from MongoDB blog examples")
        print("=" * 60)
        
        advanced_queries = [
            "What's the salary distribution across departments?",
            "Find users hired in the last 6 months", 
            "Show me users whose names start with 'A' or 'B'",
            "Calculate the average age of users by department",
            "Find the department with the highest average salary"
        ]
        
        thread_id = "advanced_demo"
        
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
    
    def cleanup(self):
        """Clean up resources."""
        if self.agent:
            self.agent.close()
    
    def run_full_demo(self):
        """Run the complete enhanced demo."""
        logger.info("Starting full demo execution")
        
        try:
            self.setup_demo_data()
            self.run_mongodb_workflow_demo()
            self.run_complex_queries_demo()
            
            logger.info("Demo completed successfully")
            print("\n🎉 Demo completed successfully!")
            print("Your implementation follows MongoDB's official text-to-MQL patterns!")
                
        except Exception as e:
            logger.error(f"Demo error: {e}")
            print(f"\n❌ Demo error: {e}")
            raise
        finally:
            self.cleanup()


def main():
    """Main function to run the demo."""
    print("🎉 Welcome to Text-to-MQL Demo!")
    print("This demo showcases natural language to MongoDB query conversion.")
    print("=" * 60)
    
    demo = TextToMQLDemo()
    demo.run_full_demo()


if __name__ == "__main__":
    main() 