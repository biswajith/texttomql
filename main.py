#!/usr/bin/env python3
"""
Simple CLI for Text-to-MQL conversion.

A focused command-line tool that converts natural language queries directly 
to MongoDB queries without conversation management or complex agent dependencies.

Now supports hybrid MCP and legacy engine with A/B testing capability.
"""

import sys
import os
import argparse
import json
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from src.core.logger import get_logger, TextToMQLLogger
from src.core.config import config
from src.core.exceptions import TextToMQLError, ConfigurationError
from src.core.hybrid_text_to_mql import HybridTextToMQL
from src.core.simple_text_to_mql import SimpleTextToMQL
from pymongo.errors import ServerSelectionTimeoutError, ConnectionFailure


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
        print("- OPENAI_API_KEY: Your OpenAI API key")
        print("- DATABASE_NAME: Database name (optional, defaults to 'demo_database')")
        print("- MCP_ENABLED: Enable MCP integration (optional, defaults to 'false')")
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
            if "engine_used" in result:
                print(f"🔧 Engine: {result['engine_used']}")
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
        if "engine_used" in result:
            print(f"🔧 Engine Used: {result['engine_used']}")
        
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
        if "engine_used" in result:
            print(f"🔧 Engine Used: {result['engine_used']}")
    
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
        # Initialize the appropriate processor based on engine choice
        if args.engine == "legacy":
            # Use legacy processor only
            processor = SimpleTextToMQL(
                mongodb_uri=args.mongodb_uri,
                database_name=args.database,
                openai_api_key=args.openai_key
            )
            result = processor.query(args.query)
            result["engine_used"] = "legacy"
        else:
            # Use hybrid processor
            processor = HybridTextToMQL(
                mongodb_uri=args.mongodb_uri,
                database_name=args.database,
                openai_api_key=args.openai_key,
                use_mcp=(args.engine == "mcp_only")
            )
            
            if args.engine == "mcp_only":
                # Use MCP only
                import asyncio
                result = asyncio.run(processor.query_async(args.query))
                result["engine_used"] = "mcp_only"
            else:
                # Use hybrid (A/B testing)
                import asyncio
                result = asyncio.run(processor.query_async(args.query))
        
        # Display results
        print_results(result, args.format)
        
        # Close connections
        if hasattr(processor, 'close_sync'):
            processor.close_sync()
        else:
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
        # Initialize the hybrid processor for database info
        processor = HybridTextToMQL(
            mongodb_uri=args.mongodb_uri,
            database_name=args.database,
            openai_api_key=args.openai_key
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
            print(f"🔧 MCP Enabled: {db_info.get('mcp_enabled', 'Unknown')}")
            
            if 'collections' in db_info:
                print(f"\n📋 Collections:")
                for collection in db_info['collections'][:10]:  # Show first 10
                    print(f"  - {collection}")
                if len(db_info['collections']) > 10:
                    print(f"  ... and {len(db_info['collections']) - 10} more")
            
            if 'collection_stats' in db_info:
                print(f"\n📊 Collection Statistics:")
                for stat in db_info['collection_stats']:
                    if 'error' in stat:
                        print(f"  - {stat['name']}: Error - {stat['error']}")
                    else:
                        print(f"  - {stat['name']}: {stat['document_count']} documents")
        
        # Close connections
        processor.close_sync()
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Database info failed: {e}")
        print(f"❌ Error: {e}")
        return False


def run_stats_mode(args):
    """Run engine statistics mode."""
    logger = get_logger(__name__)
    
    try:
        # Initialize the hybrid processor
        processor = HybridTextToMQL(
            mongodb_uri=args.mongodb_uri,
            database_name=args.database,
            openai_api_key=args.openai_key
        )
        
        # Get engine stats
        stats = processor.get_engine_stats()
        
        if args.format == "json":
            print(json.dumps(stats, indent=2))
        else:
            print("\n" + "="*60)
            print("🔧 ENGINE STATISTICS")
            print("="*60)
            print(f"🔧 MCP Enabled: {stats['mcp_enabled']}")
            print(f"📊 A/B Testing Ratio: {stats['ab_testing_ratio']}")
            print(f"🔄 Fallback Enabled: {stats['fallback_enabled']}")
            print(f"🔧 Legacy Engine Available: {stats['legacy_engine_available']}")
            print(f"🔧 MCP Adapter Available: {stats['mcp_adapter_available']}")
        
        # Close connections
        processor.close_sync()
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Engine stats failed: {e}")
        print(f"❌ Error: {e}")
        return False


def run_test_mode(args):
    """Run connection test mode."""
    logger = get_logger(__name__)
    
    try:
        # Initialize the hybrid processor
        processor = HybridTextToMQL(
            mongodb_uri=args.mongodb_uri,
            database_name=args.database,
            openai_api_key=args.openai_key
        )
        
        # Test connections
        test_result = processor.test_connection()
        
        if args.format == "json":
            print(json.dumps(test_result, indent=2))
        else:
            print("\n" + "="*60)
            print("🔍 CONNECTION TEST RESULTS")
            print("="*60)
            
            all_connected = True
            for service, result in test_result.items():
                if isinstance(result, dict):
                    status = "✅" if result.get("connected", False) else "❌"
                    print(f"{status} {service.upper()}")
                    
                    if not result.get("connected", False):
                        all_connected = False
                        if "error" in result:
                            print(f"    Error: {result['error']}")
                    else:
                        # Show additional info for connected services
                        if service == "mongodb" and "collections_count" in result:
                            print(f"    Collections: {result['collections_count']}")
                        elif service == "openai" and "model" in result:
                            print(f"    Model: {result['model']}")
                        elif service == "mcp" and "connected" in result:
                            print(f"    Status: {result['connected']}")
            
            print("\n" + "="*60)
            if all_connected:
                print("🎉 All connections successful!")
            else:
                print("⚠️  Some connections failed. Check configuration.")
        
        # Close connections
        processor.close_sync()
        
        return all_connected
        
    except Exception as e:
        logger.error(f"❌ Connection test failed: {e}")
        print(f"❌ Error: {e}")
        return False


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Text-to-MQL CLI - Convert natural language to MongoDB queries",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py query "Find all bank failures in Texas"
  python main.py query "Show me the latest 5 bank failures" --format json
  python main.py query "Count total bank failures" --engine legacy
  python main.py query "Find banks in California" --engine mcp_only
  python main.py info
  python main.py stats
  python main.py test
        """
    )
    
    # Global options
    parser.add_argument("--mongodb-uri", default=config.MONGODB_URI,
                       help="MongoDB connection string")
    parser.add_argument("--database", default=config.DATABASE_NAME,
                       help="Database name")
    parser.add_argument("--openai-key", default=config.OPENAI_API_KEY,
                       help="OpenAI API key")
    parser.add_argument("--format", choices=["human", "json", "compact"],
                       default="human", help="Output format")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       default="INFO", help="Logging level")
    
    # Subcommands
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Query command
    query_parser = subparsers.add_parser("query", help="Process a natural language query")
    query_parser.add_argument("query", help="Natural language query")
    query_parser.add_argument("--engine", choices=["hybrid", "legacy", "mcp_only"],
                             default="hybrid", help="Engine to use")
    
    # Info command
    info_parser = subparsers.add_parser("info", help="Show database information")
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show engine statistics")
    
    # Test command
    test_parser = subparsers.add_parser("test", help="Test connections")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # Setup logging
    setup_logging(args.log_level)
    
    # Validate environment
    if not validate_environment():
        return 1
    
    # Execute command
    try:
        if args.command == "query":
            success = run_query_mode(args)
        elif args.command == "info":
            success = run_info_mode(args)
        elif args.command == "stats":
            success = run_stats_mode(args)
        elif args.command == "test":
            success = run_test_mode(args)
        else:
            print(f"❌ Unknown command: {args.command}")
            return 1
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n⚠️  Operation cancelled by user")
        return 1
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        print(f"❌ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main()) 