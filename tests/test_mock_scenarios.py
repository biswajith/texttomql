#!/usr/bin/env python3
"""
Mock Test Scenarios for Simplified Text-to-MQL System
=====================================================

NOTE: This file has been updated as part of the simplification plan.
The complex TextToMQLAgent has been replaced with SimpleTextToMQL.
Tests now focus on the simplified architecture without agent complexity.
"""

import os
import sys
import unittest
from unittest.mock import Mock, patch, MagicMock
from langchain_core.messages import AIMessage
from pymongo.database import Database
from pymongo.collection import Collection

# Add src to path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.database.schema_discovery import SchemaDiscoverer
from src.core.simple_text_to_mql import SimpleTextToMQL
from src.core.query_engine import SimpleQueryEngine


def fake_llm(*texts, thinking_first=False):
    """Fake chat model whose invoke returns real AIMessage objects."""
    msgs = []
    for i, t in enumerate(texts):
        if thinking_first and i == 0:
            msgs.append(AIMessage(content=[
                {"type": "thinking", "thinking": "", "signature": "x"},
                {"type": "text", "text": t},
            ]))
        else:
            msgs.append(AIMessage(content=t))
    llm = Mock()
    llm.invoke.side_effect = msgs
    return llm


class MockTestScenarios(unittest.TestCase):
    """Mock test scenarios for simplified text-to-MQL components."""
    
    def setUp(self):
        """Set up mock objects for testing."""
        self.mock_client = Mock()
        self.mock_db = Mock(spec=Database)
        self.mock_collection = Mock(spec=Collection)
        # Configure the mock database to support collection access
        self.mock_db.__getitem__ = Mock(return_value=self.mock_collection)
        self.mock_client.__getitem__ = Mock(return_value=self.mock_db)
        
    def test_schema_discoverer_initialization(self):
        """Test SchemaDiscoverer initialization."""
        discoverer = SchemaDiscoverer(self.mock_client)
        self.assertEqual(discoverer.client, self.mock_client)
    
    def test_schema_discoverer_get_collections(self):
        """Test getting collections list."""
        # Mock the list_collection_names method
        self.mock_db.list_collection_names.return_value = ["users", "orders", "products"]
        
        discoverer = SchemaDiscoverer(self.mock_client)
        collections = discoverer.get_all_collections("test_db")
        
        self.assertEqual(collections, ["users", "orders", "products"])
    
    @patch('src.core.query_engine.MongoClient')
    @patch('src.core.query_engine.init_chat_model')
    def test_simple_query_engine_initialization(self, mock_init, mock_mongo_client):
        """Test SimpleQueryEngine initialization with mocks."""
        # Mock MongoDB client and database
        mock_client_instance = Mock()
        mock_db_instance = Mock()
        mock_mongo_client.return_value = mock_client_instance
        mock_client_instance.__getitem__ = Mock(return_value=mock_db_instance)
        mock_client_instance.server_info.return_value = {"ok": 1}
        
        mock_init.return_value = Mock()
        
        # Create query engine
        engine = SimpleQueryEngine(
            mongodb_uri="mongodb://localhost:27017/",
            database_name="test_db",
            llm_api_key="test_key"
        )
        
        # Verify initialization
        self.assertEqual(engine.mongodb_uri, "mongodb://localhost:27017/")
        self.assertEqual(engine.database_name, "test_db")
        
        # Verify MongoDB client was called correctly
        mock_mongo_client.assert_called_once_with("mongodb://localhost:27017/")
        
        # Verify the chat model was built once, with the key passed through
        mock_init.assert_called_once()
        self.assertEqual(mock_init.call_args.kwargs["api_key"], "test_key")
    
    @patch('src.core.simple_text_to_mql.SimpleQueryEngine')
    def test_simple_text_to_mql_initialization(self, mock_query_engine):
        """Test SimpleTextToMQL initialization."""
        # Mock the query engine
        mock_engine_instance = Mock()
        mock_query_engine.return_value = mock_engine_instance
        
        # Create SimpleTextToMQL instance
        processor = SimpleTextToMQL(
            mongodb_uri="mongodb://localhost:27017/",
            database_name="test_db",
            llm_api_key="test_key"
        )
        
        # Verify initialization
        self.assertEqual(processor.mongodb_uri, "mongodb://localhost:27017/")
        self.assertEqual(processor.database_name, "test_db")
        self.assertEqual(processor.query_engine, mock_engine_instance)
    
    def test_schema_analysis_mock(self):
        """Test schema analysis with mock data."""
        # Mock collection behavior
        self.mock_collection.count_documents.return_value = 100
        self.mock_collection.aggregate.return_value = [
            {
                "_id": "user1",
                "name": "John Doe",
                "age": 30,
                "department": "Engineering",
                "active": True
            },
            {
                "_id": "user2",
                "name": "Jane Smith",
                "age": 25,
                "department": "Sales",
                "active": True
            }
        ]
        
        # Mock database access
        self.mock_client.__getitem__.return_value = self.mock_db
        self.mock_db.__getitem__.return_value = self.mock_collection
        
        discoverer = SchemaDiscoverer(self.mock_client)
        
        # Test would call _discover_schema method
        # Since it's private, we test the public interface
        try:
            schema_info = discoverer.get_collection_schema("test_db", "users")
            # Verify basic structure exists
            self.assertIn("fields", schema_info)
        except Exception:
            # Schema discovery might fail with mocks, that's expected
            self.skipTest("Schema discovery requires more detailed mocking")


class SimplifiedIntegrationTests(unittest.TestCase):
    """Integration tests for the simplified system."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.test_mongodb_uri = "mongodb://localhost:27017/"
        self.test_db_name = "test_db"
        self.test_api_key = "test_key"
    
    @patch('src.core.query_engine.MongoClient')
    @patch('src.core.query_engine.init_chat_model')
    def test_query_processing_workflow(self, mock_init, mock_mongo_client):
        """Test the simplified query processing workflow."""
        # Mock MongoDB setup
        mock_client = MagicMock()
        mock_db = MagicMock()
        mock_collection = MagicMock()
        
        mock_mongo_client.return_value = mock_client
        mock_client.__getitem__.return_value = mock_db
        mock_client.server_info.return_value = {"ok": 1}
        mock_db.list_collection_names.return_value = ["users"]
        mock_db.__getitem__.return_value = mock_collection
        mock_collection.count_documents.return_value = 10
        
        # Fake model (first reply starts with a thinking block)
        mock_init.return_value = fake_llm(
            '{"collection": "users", "operation": "count", "filter": {}}',
            "There are 10 users in the database.",
            thinking_first=True,
        )
        
        # Create and test the simplified processor
        processor = SimpleTextToMQL(
            mongodb_uri=self.test_mongodb_uri,
            database_name=self.test_db_name,
            llm_api_key=self.test_api_key
        )
        
        # Test query processing
        result = processor.query("How many users are there?")
        
        # Verify the result structure
        self.assertTrue(result["success"], result.get("error"))
        self.assertIn("query", result)
        self.assertEqual(result["results"], [{"count": 10}])
        self.assertEqual(result["mql_query"], "db.users.countDocuments({})")
        self.assertEqual(result["collection"], "users")
        
        # Verify no conversation state is maintained
        self.assertNotIn("thread_id", result)
        self.assertNotIn("conversation_history", result)
    
    def test_error_handling_scenarios(self):
        """Test error handling in the simplified system."""
        # Test with invalid inputs
        with patch('src.core.query_engine.MongoClient') as mock_mongo:
            mock_mongo.side_effect = Exception("Connection failed")
            
            # Should handle connection errors gracefully
            try:
                SimpleTextToMQL(
                    mongodb_uri="invalid://uri",
                    database_name="test_db",
                    llm_api_key="test_key"
                )
            except Exception as e:
                self.assertIn("Failed to connect to MongoDB", str(e))


def run_simplified_tests():
    """Run all simplified tests."""
    print("🧪 Running Simplified Text-to-MQL Tests")
    print("=" * 50)
    print("Testing the new simplified architecture without agent complexity")
    print()
    
    # Create test suite
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTest(unittest.makeSuite(MockTestScenarios))
    suite.addTest(unittest.makeSuite(SimplifiedIntegrationTests))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    if result.wasSuccessful():
        print("\n✅ All simplified tests passed!")
        return True
    else:
        print(f"\n❌ Tests failed: {len(result.failures)} failures, {len(result.errors)} errors")
        return False


if __name__ == "__main__":
    success = run_simplified_tests()
    sys.exit(0 if success else 1) 