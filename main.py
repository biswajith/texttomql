#!/usr/bin/env python3
"""
Simple CLI for Text-to-MQL conversion.

A focused command-line tool that converts natural language queries directly 
to MongoDB queries without conversation management or complex agent dependencies.
"""

import sys
import argparse
import json
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from src.core.logger import get_logger, TextToMQLLogger
from src.core.config import config
from src.core.exceptions import ConfigurationError
from src.core.simple_text_to_mql import SimpleTextToMQL


def setup_logging(log_level: str = "INFO"):
    """Setup application logging."""
    TextToMQLLogger.configure_root_logger(log_level)
    return get_logger(__name__)


def validate_environment():
    """Validate environment and configuration."""
    logger = get_logger(__name__)
    
    try:
        config.validate()
        logger.info("✅ Configuration validation passed")
        return True
        
    except ConfigurationError as e:
        logger.error(f"❌ Configuration error: {e}")
        print(f"❌ Configuration error: {e}")
        print("\nPlease set your environment variables:")
        print("- MONGODB_URI: Your MongoDB connection string")
        print("- ANTHROPIC_API_KEY: Your Anthropic API key (or the key for your LLM_PROVIDER)")
        print("- DATABASE_NAME: Database name (optional, defaults to 'demo_database')")
        return False


def print_results(result: dict, output_format: str = "human"):
    """
    Print query results in the specified format.
    
    Args:
        result: Query result dictionary
        output_format: Output format ("human", "json", "compact")
    """
    
    if output_format == "json":
        # Clean up results for JSON output (handle ObjectId, datetime, etc.)
        json_result = clean_for_json(result)
        print(json.dumps(json_result, indent=2, default=str))
        return
    
    if output_format == "compact":
        if result["success"]:
            print(f"✅ {result['natural_response']}")
            print(f"📊 Found {result.get('result_count', 0)} results in {result.get('execution_time', 'unknown')}")
        else:
            print(f"❌ Error: {result['error']}")
        return
    
    # Default: human-readable format
    print("\n" + "="*60)
    if result["success"]:
        print("🎯 QUERY RESULTS")
        print("="*60)
        print(f"📝 Your Question: {result['query']}")
        print(f"💬 Answer: {result['natural_response']}")
        print()
        print("📊 TECHNICAL DETAILS")
        print("-"*60)
        print(f"🗃️  Database: {result['database']}")
        print(f"📋 Collection: {result['collection']}")
        print(f"⚡ Execution Time: {result['execution_time']}")
        print(f"📈 Results Found: {result.get('result_count', 0)}")
        print(f"🔍 MongoDB Query: {result['mql_query']}")
        
        # Show sample results if available
        results = result.get('results', [])
        if results and len(results) > 0:
            print("\n📋 SAMPLE DATA")
            print("-"*60)
            sample_count = min(3, len(results))
            for i, item in enumerate(results[:sample_count]):
                print(f"Record {i+1}: {format_document(item)}")
            
            if len(results) > sample_count:
                print(f"... and {len(results) - sample_count} more records")
    else:
        print("❌ QUERY FAILED")
        print("="*60)
        print(f"📝 Your Question: {result['query']}")
        print(f"🔴 Error: {result['error']}")
        print(f"⚡ Execution Time: {result.get('execution_time', 'unknown')}")
        print(f"🗃️  Database: {result.get('database', 'unknown')}")
    
    print("="*60)


def clean_for_json(obj):
    """Clean object for JSON serialization."""
    if isinstance(obj, dict):
        return {key: clean_for_json(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [clean_for_json(item) for item in obj]
    else:
        # Convert non-serializable objects to strings
        try:
            json.dumps(obj)
            return obj
        except (TypeError, ValueError):
            return str(obj)


def format_document(doc: dict, max_fields: int = 5) -> str:
    """Format a document for display."""
    if not isinstance(doc, dict):
        return str(doc)
    
    items = []
    for i, (key, value) in enumerate(doc.items()):
        if i >= max_fields:
            items.append("...")
            break
        
        # Format value for display
        if isinstance(value, str) and len(value) > 50:
            display_value = value[:47] + "..."
        else:
            display_value = str(value)
        
        items.append(f"{key}: {display_value}")
    
    return "{" + ", ".join(items) + "}"


def run_query_mode(args):
    """Run single query mode."""
    logger = get_logger(__name__)
    
    try:
        # Initialize the simplified processor
        processor = SimpleTextToMQL(
            mongodb_uri=args.mongodb_uri,
            database_name=args.database,
            llm_api_key=args.llm_api_key
        )
        
        # Process the query
        result = processor.query(args.query)
        
        # Display results
        print_results(result, args.format)
        
        # Close connections
        processor.close()
        
        return result["success"]
        
    except Exception as e:
        logger.error(f"❌ Query processing failed: {e}")
        print(f"❌ Error: {e}")
        return False


def run_info_mode(args):
    """Run database info mode."""
    logger = get_logger(__name__)
    
    try:
        # Initialize the simplified processor
        processor = SimpleTextToMQL(
            mongodb_uri=args.mongodb_uri,
            database_name=args.database,
            llm_api_key=args.llm_api_key
        )
        
        # Get database info
        db_info = processor.get_database_info()
        
        if args.format == "json":
            print(json.dumps(db_info, indent=2))
        else:
            print("\n" + "="*60)
            print("📊 DATABASE INFORMATION")
            print("="*60)
            print(f"🗃️  Database: {db_info['database_name']}")
            print(f"📋 Total Collections: {db_info['total_collections']}")
            print(f"🌐 Host: {db_info.get('mongodb_uri_host', 'unknown')}")
            
            if "collection_stats" in db_info:
                print("\n📋 COLLECTIONS")
                print("-"*60)
                for col_stat in db_info["collection_stats"]:
                    if "error" in col_stat:
                        print(f"  ❌ {col_stat['name']}: {col_stat['error']}")
                    else:
                        print(f"  📄 {col_stat['name']}: {col_stat['document_count']} documents")
        
        # Close connections
        processor.close()
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Database info failed: {e}")
        print(f"❌ Error: {e}")
        return False


def run_test_mode(args):
    """Run connection test mode."""
    logger = get_logger(__name__)
    
    try:
        # Initialize the simplified processor
        processor = SimpleTextToMQL(
            mongodb_uri=args.mongodb_uri,
            database_name=args.database,
            llm_api_key=args.llm_api_key
        )
        
        # Test connections
        test_results = processor.test_connection()
        
        if args.format == "json":
            print(json.dumps(test_results, indent=2))
        else:
            print("\n" + "="*60)
            print("🔧 CONNECTION TESTS")
            print("="*60)
            
            # MongoDB test
            mongo_result = test_results["mongodb"]
            if mongo_result["connected"]:
                print(f"✅ MongoDB: Connected to {mongo_result['database']} "
                      f"({mongo_result['collections_count']} collections)")
            else:
                print(f"❌ MongoDB: {mongo_result['error']}")
            
            # LLM test (configuration only; no model call is made)
            llm_result = test_results["llm"]
            if llm_result["connected"]:
                print(f"✅ LLM: Configured ({llm_result['provider']}/{llm_result['model']}, not probed)")
            else:
                print(f"❌ LLM: {llm_result['error']}")
            
            # Redis test
            redis_result = test_results["redis_cache"]
            if redis_result["connected"]:
                print(f"✅ Redis Cache: Connected to {redis_result['host']} "
                      f"({redis_result['cached_keys_count']} cached keys)")
            elif redis_result.get("enabled", False):
                print(f"❌ Redis Cache: {redis_result.get('error', 'Connection failed')}")
            else:
                print("⚠️  Redis Cache: Disabled")
        
        # Close connections
        processor.close()
        
        all_connected = (
            test_results["mongodb"]["connected"] and 
            test_results["llm"]["connected"]
        )
        
        return all_connected
        
    except Exception as e:
        logger.error(f"❌ Connection test failed: {e}")
        print(f"❌ Error: {e}")
        return False


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Convert natural language to MongoDB queries",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "Find all bank failures in Texas"
  %(prog)s "Count users by status" --database myapp
  %(prog)s "Show me the last 5 orders" --format json
  %(prog)s --info --database myapp
  %(prog)s --test
        """
    )
    
    # Query argument (positional, optional for non-query modes)
    parser.add_argument(
        'query', 
        nargs='?',
        help='Natural language query to convert to MongoDB'
    )
    
    # Connection options
    parser.add_argument(
        '--mongodb-uri',
        default=None,
        help='MongoDB connection URI (default: from env MONGODB_URI)'
    )
    parser.add_argument(
        '--database',
        default=None,
        help='Database name (default: from env DATABASE_NAME)'
    )
    parser.add_argument(
        '--llm-api-key',
        default=None,
        help="LLM API key (default: the provider's own env var, e.g. ANTHROPIC_API_KEY)"
    )
    
    # Output format
    parser.add_argument(
        '--format',
        choices=['human', 'json', 'compact'],
        default='human',
        help='Output format (default: human)'
    )
    
    # Mode options
    parser.add_argument(
        '--info',
        action='store_true',
        help='Show database information instead of processing a query'
    )
    parser.add_argument(
        '--test',
        action='store_true',
        help='Test connections (MongoDB, LLM config, Redis)'
    )
    
    # Logging options
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Logging level (default: INFO)'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging(args.log_level)
    
    # Validate environment
    if not validate_environment():
        return 1
    
    try:
        # Determine mode and run
        if args.test:
            success = run_test_mode(args)
        elif args.info:
            success = run_info_mode(args)
        elif args.query:
            success = run_query_mode(args)
        else:
            print("❌ Error: No query provided. Use --help for usage information.")
            print("\nQuick examples:")
            print('  python main.py "Find all bank failures in Texas"')
            print('  python main.py --info')
            print('  python main.py --test')
            return 1
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n👋 Interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"❌ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main()) 