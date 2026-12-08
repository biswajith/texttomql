#!/usr/bin/env python3
"""
Test script for the Text-to-MQL API endpoints.

This script tests both API endpoints to ensure they work correctly.
"""

import requests
import json
import time
import sys
import os

# API base URL
BASE_URL = "http://localhost:8000"

# Optional API key (sent as X-API-Key when API_KEY env var is set)
HEADERS = {"X-API-Key": os.getenv("API_KEY")} if os.getenv("API_KEY") else {}

def test_health_endpoint():
    """Test the health check endpoint."""
    print("🔍 Testing health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health", headers=HEADERS)
        if response.status_code == 200:
            print("✅ Health endpoint working")
            data = response.json()
            print(f"   Status: {data.get('status')}")
            return True
        else:
            print(f"❌ Health endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health endpoint error: {e}")
        return False

def test_query_api_nl():
    """Test the query API with natural language response."""
    print("\n🔍 Testing /query API with type='nl'...")
    
    test_data = {
        "natural_language": "How many bank failures were there in Texas?",
        "type": "nl"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/query", json=test_data, headers=HEADERS)
        
        if response.status_code == 200:
            print("✅ Query API (nl) working")
            data = response.json()
            print(f"   Query: {data.get('query')}")
            print(f"   Natural Response: {data.get('natural_response', 'N/A')[:100]}...")
            print(f"   MQL Query: {data.get('mql_query')}")
            print(f"   Execution Time: {data.get('execution_time')}")
            return True
        else:
            print(f"❌ Query API (nl) failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Query API (nl) error: {e}")
        return False

def test_query_api_json():
    """Test the query API with JSON response."""
    print("\n🔍 Testing /query API with type='json'...")
    
    test_data = {
        "natural_language": "Show me 3 bank failures",
        "type": "json"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/query", json=test_data, headers=HEADERS)
        
        if response.status_code == 200:
            print("✅ Query API (json) working")
            data = response.json()
            print(f"   Query: {data.get('query')}")
            print(f"   MQL Query: {data.get('mql_query')}")
            print(f"   Result Count: {data.get('result_count')}")
            print(f"   Execution Time: {data.get('execution_time')}")
            results = data.get('results', [])
            if results:
                print(f"   Sample Result Keys: {list(results[0].keys())[:5]}")
            return True
        else:
            print(f"❌ Query API (json) failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Query API (json) error: {e}")
        return False

def test_generate_mql_api():
    """Test the generate MQL API."""
    print("\n🔍 Testing /generate-mql API...")
    
    test_data = {
        "natural_language": "Find all bank failures in California"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/generate-mql", json=test_data, headers=HEADERS)
        
        if response.status_code == 200:
            print("✅ Generate MQL API working")
            data = response.json()
            print(f"   Query: {data.get('query')}")
            print(f"   MQL Query: {data.get('mql_query')}")
            print(f"   Collection: {data.get('collection')}")
            print(f"   Execution Time: {data.get('execution_time')}")
            return True
        else:
            print(f"❌ Generate MQL API failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Generate MQL API error: {e}")
        return False

def test_database_info():
    """Test the database info endpoint."""
    print("\n🔍 Testing /database-info endpoint...")
    
    try:
        response = requests.get(f"{BASE_URL}/database-info", headers=HEADERS)
        
        if response.status_code == 200:
            print("✅ Database info endpoint working")
            data = response.json()
            print(f"   Database: {data.get('database_name')}")
            print(f"   Collections: {data.get('total_collections')}")
            collection_names = data.get('collections', [])
            if collection_names:
                print(f"   Collection Names: {', '.join(collection_names[:3])}")
            return True
        else:
            print(f"❌ Database info endpoint failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Database info endpoint error: {e}")
        return False

def main():
    """Run all API tests."""
    print("🚀 Starting Text-to-MQL API Tests")
    print("="*50)
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health", headers=HEADERS, timeout=5)
        if response.status_code != 200:
            print("❌ API server is not running or not healthy!")
            print("Please start the server with: python api_server.py")
            sys.exit(1)
    except Exception as e:
        print("❌ Cannot connect to API server!")
        print("Please start the server with: python api_server.py")
        print(f"Error: {e}")
        sys.exit(1)
    
    # Run tests
    tests = [
        test_health_endpoint,
        test_database_info,
        test_query_api_nl,
        test_query_api_json,
        test_generate_mql_api
    ]
    
    results = []
    for test in tests:
        result = test()
        results.append(result)
        time.sleep(1)  # Small delay between tests
    
    # Summary
    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    
    passed = sum(results)
    total = len(results)
    
    print(f"✅ Passed: {passed}/{total}")
    if passed == total:
        print("🎉 All tests passed! The API is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 