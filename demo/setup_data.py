#!/usr/bin/env python3
"""
Data Setup Script for Text-to-MQL Demo
======================================
This script handles data injection and database setup for the text-to-MQL functionality.
"""

import os
import sys
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.core.config import config
from tools.demo_data_generator import DemoDataGenerator
from src.core.logger import get_logger
from src.core.exceptions import ConfigurationError, DatabaseConnectionError

logger = get_logger(__name__)


class DataSetup:
    """Handles data setup and injection for the text-to-MQL demo."""
    
    def __init__(self):
        """Initialize the data setup."""
        self.validate_config()
        
    def validate_config(self):
        """Validate configuration before proceeding."""
        logger.info("Validating configuration...")
        print("🔧 Validating configuration...")
        
        try:
            config.validate()
            logger.info("Configuration validation successful")
            print("✅ Configuration validation successful")
        except ConfigurationError as e:
            logger.error(f"Configuration error: {e}")
            print(f"❌ Configuration error: {e}")
            print("Please set your environment variables:")
            print("- MONGODB_URI: Your MongoDB connection string")
            print("- ANTHROPIC_API_KEY: Your Anthropic API key (for later testing)")
            raise
    
    def setup_bank_failures_data(self):
        """Set up bank failures data from CSV."""
        logger.info("Setting up bank failures data...")
        print("\n📊 Setting up bank failures data...")
        
        try:
            # Connect to MongoDB
            client = MongoClient(config.MONGODB_URI)
            db = client[config.DATABASE_NAME]
            
            # Initialize data generator
            generator = DemoDataGenerator(db)
            
            # Generate/import data
            generator.generate_all_demo_data()
            
            # Get summary
            summary = generator.get_collections_summary()
            
            print(f"\n📋 Database Summary:")
            print(f"Database: {summary['database_name']}")
            print(f"Total Collections: {summary['total_collections']}")
            
            for col_name, info in summary["collections"].items():
                if "error" not in info:
                    print(f"  ✅ {col_name}: {info['document_count']} documents")
                    if col_name == "bank_failures":
                        print(f"     📈 FDIC bank failure data imported from CSV")
                    print(f"     Fields: {', '.join(info['sample_fields'][:6])}{'...' if len(info['sample_fields']) > 6 else ''}")
                else:
                    print(f"  ❌ {col_name}: Error - {info['error']}")
            
            # Show data analysis
            analysis = generator.analyze_csv_data()
            if "error" not in analysis:
                print(f"\n📊 Data Analysis:")
                print(f"  📅 Year range: {analysis['year_range']['earliest']} - {analysis['year_range']['latest']}")
                print(f"  🗺️  Geographic coverage: {analysis['geographic_coverage']['states_count']} states")
                print(f"  🔥 Recent failures (2020+): {analysis['recent_failures']['2020_onwards']}")
                print(f"  🏢 With acquirer: {analysis['acquirer_stats']['with_acquirer']}")
                print(f"  📝 Complete records: {analysis['data_quality']['complete_records']}")
                
                print(f"\n🏆 Top 5 States by Bank Failures:")
                for state, count in analysis['geographic_coverage']['top_states'].items():
                    print(f"     {state}: {count} failures")
                
                print(f"\n🌎 Regional Distribution:")
                for region, count in analysis['geographic_coverage']['regions_distribution'].items():
                    print(f"     {region}: {count} failures")
            
            client.close()
            
            logger.info("Bank failures data setup completed successfully")
            print("\n✅ Bank failures data setup completed!")
                
        except PyMongoError as e:
            logger.error(f"Database error setting up data: {e}")
            print(f"❌ Database error: {e}")
            raise DatabaseConnectionError(f"Failed to setup data: {e}")
        except Exception as e:
            logger.error(f"Error setting up data: {e}")
            print(f"❌ Error setting up data: {e}")
            raise
    
    def check_data_status(self):
        """Check the current status of data in the database."""
        logger.info("Checking data status...")
        print("\n🔍 Checking current data status...")
        
        try:
            client = MongoClient(config.MONGODB_URI)
            db = client[config.DATABASE_NAME]
            
            collections = db.list_collection_names()
            
            if not collections:
                print("📭 Database is empty - no collections found")
                return False
            
            print(f"📚 Found {len(collections)} collections:")
            
            has_bank_failures = False
            for col_name in collections:
                try:
                    count = db[col_name].count_documents({})
                    print(f"  📄 {col_name}: {count} documents")
                    
                    if col_name == "bank_failures" and count > 0:
                        has_bank_failures = True
                        # Show a sample document structure
                        sample = db[col_name].find_one()
                        if sample:
                            print(f"     Sample fields: {', '.join(list(sample.keys())[:8])}{'...' if len(sample.keys()) > 8 else ''}")
                
                except Exception as e:
                    print(f"  ❌ {col_name}: Error accessing - {e}")
            
            client.close()
            
            if has_bank_failures:
                print("\n✅ Bank failures data is available and ready for testing!")
                return True
            else:
                print("\n⚠️  No bank failures data found. Run setup to import data.")
                return False
                
        except Exception as e:
            logger.error(f"Error checking data status: {e}")
            print(f"❌ Error checking data status: {e}")
            return False
    
    def clear_data(self):
        """Clear all data from the database."""
        logger.info("Clearing database data...")
        print("\n🗑️  Clearing database data...")
        
        try:
            client = MongoClient(config.MONGODB_URI)
            db = client[config.DATABASE_NAME]
            
            collections = db.list_collection_names()
            
            if not collections:
                print("📭 Database is already empty")
                client.close()
                return
            
            confirm = input(f"⚠️  This will delete {len(collections)} collections. Continue? (y/N): ")
            if confirm.lower() != 'y':
                print("❌ Operation cancelled")
                client.close()
                return
            
            for col_name in collections:
                db[col_name].drop()
                print(f"  🗑️  Dropped collection: {col_name}")
            
            client.close()
            
            logger.info("Database cleared successfully")
            print("✅ Database cleared successfully!")
                
        except Exception as e:
            logger.error(f"Error clearing data: {e}")
            print(f"❌ Error clearing data: {e}")
            raise


def main():
    """Main function to handle data setup operations."""
    print("🎯 Text-to-MQL Data Setup Tool")
    print("=" * 40)
    
    if len(sys.argv) < 2:
        print("\nUsage:")
        print("  python setup_data.py setup     # Set up bank failures data")
        print("  python setup_data.py status    # Check current data status") 
        print("  python setup_data.py clear     # Clear all data")
        print("  python setup_data.py --help    # Show this help")
        return
    
    command = sys.argv[1].lower()
    
    if command in ['--help', '-h', 'help']:
        print("\n📋 Available Commands:")
        print("  setup   - Import bank failures data from CSV to MongoDB")
        print("  status  - Check what data is currently in the database")
        print("  clear   - Remove all data from the database")
        print("\n💡 Examples:")
        print("  python setup_data.py setup     # First time setup")
        print("  python setup_data.py status    # Check if data exists")
        return
    
    try:
        data_setup = DataSetup()
        
        if command == 'setup':
            data_setup.setup_bank_failures_data()
            print("\n🎉 Data setup complete! You can now run query tests with:")
            print("   python test_queries.py")
            
        elif command == 'status':
            has_data = data_setup.check_data_status()
            if has_data:
                print("\n💡 Ready to test queries! Run:")
                print("   python test_queries.py")
            else:
                print("\n💡 Set up data first with:")
                print("   python setup_data.py setup")
                
        elif command == 'clear':
            data_setup.clear_data()
            print("\n💡 To set up data again, run:")
            print("   python setup_data.py setup")
            
        else:
            print(f"❌ Unknown command: {command}")
            print("Run 'python setup_data.py --help' for available commands")
            
    except KeyboardInterrupt:
        print("\n❌ Operation cancelled by user")
    except Exception as e:
        logger.error(f"Setup error: {e}")
        print(f"\n❌ Setup error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 