#!/usr/bin/env python3
"""
Test script for MCP integration.

This script tests the hybrid MCP integration to ensure it works correctly
with both MCP and legacy engines.
"""

import sys
import os
import asyncio
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from src.core.hybrid_text_to_mql import HybridTextToMQL
from src.core.config import config
from src.core.logger import get_logger, TextToMQLLogger


def setup_logging():
    """Setup logging for testing."""
    TextToMQLLogger.configure_root_logger("INFO")
    return get_logger(__name__)


async def test_mcp_integration():
    """Test MCP integration functionality."""
    logger = get_logger(__name__)
    
    print("🧪 Testing MCP Integration")
    print("="*50)
    
    try:
        # Test 1: Initialize hybrid processor
        print("\n1. Initializing hybrid processor...")
        processor = HybridTextToMQL()
        
        # Test 2: Check engine stats
        print("\n2. Checking engine statistics...")
        stats = processor.get_engine_stats()
        print(f"   MCP Enabled: {stats['mcp_enabled']}")
        print(f"   A/B Testing Ratio: {stats['ab_testing_ratio']}")
        print(f"   Fallback Enabled: {stats['fallback_enabled']}")
        
        # Test 3: Test connections
        print("\n3. Testing connections...")
        test_result = processor.test_connection()
        for service, result in test_result.items():
            if isinstance(result, dict):
                status = "✅" if result.get("connected", False) else "❌"
                print(f"   {status} {service.upper()}")
        
        # Test 4: Test database info
        print("\n4. Testing database info...")
        db_info = processor.get_database_info()
        print(f"   Database: {db_info['database_name']}")
        print(f"   Collections: {db_info['total_collections']}")
        print(f"   MCP Enabled: {db_info.get('mcp_enabled', 'Unknown')}")
        
        # Test 5: Test legacy query
        print("\n5. Testing legacy query...")
        legacy_result = processor.query_legacy_only("Find all bank failures")
        print(f"   Success: {legacy_result['success']}")
        print(f"   Engine Used: {legacy_result.get('engine_used', 'Unknown')}")
        if legacy_result['success']:
            print(f"   Results: {legacy_result.get('result_count', 0)}")
        
        # Test 6: Test hybrid query (async)
        print("\n6. Testing hybrid query (async)...")
        hybrid_result = await processor.query_async("Find all bank failures")
        print(f"   Success: {hybrid_result['success']}")
        print(f"   Engine Used: {hybrid_result.get('engine_used', 'Unknown')}")
        if hybrid_result['success']:
            print(f"   Results: {hybrid_result.get('result_count', 0)}")
        
        # Test 7: Test cache stats
        print("\n7. Testing cache statistics...")
        cache_stats = processor.get_cache_stats()
        print(f"   Cache Enabled: {cache_stats.get('cache_enabled', False)}")
        if 'cached_keys_count' in cache_stats:
            print(f"   Cached Keys: {cache_stats['cached_keys_count']}")
        
        # Test 8: Test cache clearing
        print("\n8. Testing cache clearing...")
        clear_result = processor.clear_cache()
        print(f"   Success: {clear_result['success']}")
        print(f"   Cleared Count: {clear_result.get('cleared_count', 0)}")
        
        print("\n✅ All tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        logger.error(f"Test failed: {e}")
        return False
    
    finally:
        # Clean up
        if 'processor' in locals():
            processor.close_sync()


def test_configuration():
    """Test MCP configuration."""
    print("\n🔧 Testing MCP Configuration")
    print("="*50)
    
    print(f"MCP_ENABLED: {config.MCP_ENABLED}")
    print(f"MCP_SERVER_URL: {config.MCP_SERVER_URL}")
    print(f"MCP_TIMEOUT: {config.MCP_TIMEOUT}")
    print(f"MCP_FALLBACK_ENABLED: {config.MCP_FALLBACK_ENABLED}")
    print(f"MCP_AB_TESTING_RATIO: {config.MCP_AB_TESTING_RATIO}")
    
    # Validate configuration
    try:
        config.validate()
        print("✅ Configuration validation passed")
        return True
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False


def main():
    """Main test function."""
    print("🚀 Starting MCP Integration Tests")
    print("="*50)
    
    # Setup logging
    setup_logging()
    
    # Test configuration
    if not test_configuration():
        return 1
    
    # Test MCP integration
    try:
        success = asyncio.run(test_mcp_integration())
        return 0 if success else 1
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main()) 