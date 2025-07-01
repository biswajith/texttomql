"""Demo script for text-to-MQL functionality."""

import os
import sys
from typing import List, Dict, Any
from pymongo import MongoClient

from config import config
from text_to_mql_agent import TextToMQLAgent
from demo_data_generator import DemoDataGenerator


class TextToMQLDemo:
    """Demo class for showcasing text-to-MQL functionality."""
    
    def __init__(self):
        """Initialize the demo."""
        self.agent = None
        self.setup_demo()
    
    def setup_demo(self):
        """Set up the demo environment."""
        print("🚀 Setting up Text-to-MQL Demo...")
        
        # Validate configuration
        try:
            config.validate()
        except ValueError as e:
            print(f"❌ Configuration error: {e}")
            print("Please set your environment variables:")
            print("- MONGODB_URI: Your MongoDB connection string")
            print("- OPENAI_API_KEY: Your OpenAI API key")
            sys.exit(1)
        
        # Initialize agent
        try:
            print("🤖 Initializing Text-to-MQL Agent...")
            self.agent = TextToMQLAgent(
                mongodb_uri=config.MONGODB_URI,
                database_name=config.DATABASE_NAME
            )
            print("✅ Agent initialized successfully!")
        except Exception as e:
            print(f"❌ Failed to initialize agent: {e}")
            sys.exit(1)
    
    def setup_demo_data(self):
        """Set up demo data if needed."""
        print("\n📊 Setting up demo data...")
        
        try:
            # Generate demo data
            client = MongoClient(config.MONGODB_URI)
            db = client[config.DATABASE_NAME]
            generator = DemoDataGenerator(db)
            generator.generate_all_demo_data()
            client.close()
            
            print("✅ Demo data generated!")
                
        except Exception as e:
            print(f"❌ Error setting up demo data: {e}")
    
    def run_basic_tests(self):
        """Run basic functionality tests."""
        print("\n🧪 Running Basic Tests...")
        
        test_queries = [
            "What collections are available in this database?",
            "Show me information about the users collection",
            "List the first 5 users"
        ]
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n📝 Test {i}: {query}")
            print("-" * 50)
            
            try:
                result = self.agent.query(query)
                
                if result["success"]:
                    print(f"✅ Success:")
                    print(result["response"])
                else:
                    print(f"❌ Error: {result['error']}")
                    
            except Exception as e:
                print(f"❌ Exception: {e}")
    
    def cleanup(self):
        """Clean up resources."""
        if self.agent:
            self.agent.close()
    
    def run_full_demo(self):
        """Run the complete demo."""
        try:
            self.setup_demo_data()
            self.run_basic_tests()
                
        except Exception as e:
            print(f"\n❌ Demo error: {e}")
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