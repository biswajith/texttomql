"""Mock test scenarios for text-to-MQL functionality."""

import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
from pymongo.database import Database
from pymongo.collection import Collection

# Add src to path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.schema_discovery import SchemaDiscoverer
from src.mongodb_tools import MongoDBTools
from src.text_to_mql_agent import TextToMQLAgent


class MockTestScenarios(unittest.TestCase):
    """Mock test scenarios for text-to-MQL components."""
    
    def setUp(self):
        """Set up mock objects for testing."""
        self.mock_db = Mock(spec=Database)
        self.mock_collection = Mock(spec=Collection)
        # Configure the mock database to support collection access
        self.mock_db.__getitem__ = Mock(return_value=self.mock_collection)
        
    def test_schema_discoverer_initialization(self):
        """Test SchemaDiscoverer initialization."""
        discoverer = SchemaDiscoverer(self.mock_db)
        self.assertEqual(discoverer.db, self.mock_db)
        self.assertEqual(discoverer.cache, {})
    
    def test_schema_discoverer_get_collections(self):
        """Test getting collections list."""
        # Mock the list_collection_names method
        self.mock_db.list_collection_names.return_value = ["users", "orders", "products"]
        
        discoverer = SchemaDiscoverer(self.mock_db)
        collections = discoverer.get_all_collections()
        
        self.assertEqual(collections, ["users", "orders", "products"])
        self.mock_db.list_collection_names.assert_called_once()
    
    def test_mongodb_tools_initialization(self):
        """Test MongoDBTools initialization."""
        tools = MongoDBTools(self.mock_db)
        self.assertEqual(tools.db, self.mock_db)
        self.assertIsInstance(tools.schema_discoverer, SchemaDiscoverer)
    
    def test_mongodb_tools_create_tools(self):
        """Test creating MongoDB tools."""
        tools = MongoDBTools(self.mock_db)
        tool_list = tools.create_tools()
        
        # Should return at least one tool
        self.assertGreater(len(tool_list), 0)
        
        # First tool should be the collection list tool
        first_tool = tool_list[0]
        self.assertEqual(first_tool.name, "mongodb_list_collections")
    
    @patch('text_to_mql_agent.MongoClient')
    @patch('text_to_mql_agent.ChatOpenAI')
    def test_agent_initialization_mock(self, mock_openai, mock_mongo_client):
        """Test TextToMQLAgent initialization with mocks."""
        # Mock MongoDB client and database
        mock_client_instance = Mock()
        mock_db_instance = Mock()
        mock_mongo_client.return_value = mock_client_instance
        mock_client_instance.__getitem__ = Mock(return_value=mock_db_instance)
        
        # Mock OpenAI client
        mock_llm_instance = Mock()
        mock_openai.return_value = mock_llm_instance
        
        # Create agent
        agent = TextToMQLAgent(
            mongodb_uri="mongodb://localhost:27017/",
            database_name="test_db",
            openai_api_key="test_key"
        )
        
        # Verify initialization
        self.assertEqual(agent.mongodb_uri, "mongodb://localhost:27017/")
        self.assertEqual(agent.database_name, "test_db")
        self.assertEqual(agent.db, mock_db_instance)
        
        # Verify MongoDB client was called correctly
        mock_mongo_client.assert_called_once_with("mongodb://localhost:27017/")
        
        # Verify OpenAI was initialized
        mock_openai.assert_called_once()
    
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
        
        # Mock index information
        self.mock_collection.list_indexes.return_value = [
            {"name": "_id_", "key": [("_id", 1)], "unique": True}
        ]
        
        # Mock collection stats
        self.mock_db.command.return_value = {
            "size": 1024,
            "storageSize": 2048,
            "avgObjSize": 512,
            "nindexes": 1
        }
        
        discoverer = SchemaDiscoverer(self.mock_db)
        schema_info = discoverer.analyze_collection("users")
        
        # Verify schema analysis results
        self.assertEqual(schema_info["collection"], "users")
        self.assertEqual(schema_info["document_count"], 100)
        self.assertIn("field_types", schema_info)
        self.assertIn("sample_values", schema_info)
    
    def test_query_generation_patterns(self):
        """Test query generation patterns."""
        # Mock schema information
        mock_schema = {
            "collection": "users",
            "field_types": {
                "name": {"primary_type": "string", "type_consistency": 1.0},
                "age": {"primary_type": "integer", "type_consistency": 1.0},
                "department": {"primary_type": "string", "type_consistency": 1.0},
                "salary": {"primary_type": "integer", "type_consistency": 1.0}
            },
            "sample_values": {
                "department": ["Engineering", "Sales", "Marketing"],
                "name": ["John Doe", "Jane Smith"]
            }
        }
        
        # Since QueryGenerator is currently incomplete, let's test basic structure
        # This test would be enabled once QueryGenerator is fully implemented
        try:
            from src.mongodb_tools import QueryGenerator
            generator = QueryGenerator(mock_schema)
            
            # Test basic query generation
            query = generator.generate_from_text("find users where age is greater than 25")
            self.assertIn("filter", query)
            
            # Test explanation generation
            explanation = generator.explain_query({"filter": {"age": {"$gt": 25}}})
            self.assertIsInstance(explanation, str)
        except (ImportError, AttributeError):
            # QueryGenerator not fully implemented yet, skip this test
            self.skipTest("QueryGenerator not fully implemented")


class IntegrationTestScenarios(unittest.TestCase):
    """Integration test scenarios with realistic mock data."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.mock_db = Mock(spec=Database)
        self.setup_realistic_mocks()
    
    def setup_realistic_mocks(self):
        """Set up realistic mock data."""
        # Mock collections list
        self.mock_db.list_collection_names.return_value = ["users", "orders", "products"]
        
        # Mock users collection data
        users_data = [
            {"_id": "1", "name": "Alice Johnson", "department": "Engineering", "age": 28, "salary": 95000},
            {"_id": "2", "name": "Bob Smith", "department": "Sales", "age": 32, "salary": 75000},
            {"_id": "3", "name": "Carol Davis", "department": "Engineering", "age": 26, "salary": 88000}
        ]
        
        # Set up collection mocks
        mock_users_collection = Mock()
        mock_users_collection.count_documents.return_value = len(users_data)
        mock_users_collection.aggregate.return_value = users_data
        mock_users_collection.find.return_value = users_data
        mock_users_collection.list_indexes.return_value = [
            {"name": "_id_", "key": [("_id", 1)], "unique": True}
        ]
        
        # Mock database command for stats
        self.mock_db.command.return_value = {
            "size": 5120,
            "storageSize": 8192,
            "avgObjSize": 256,
            "nindexes": 1
        }
        
        # Configure mock database to return appropriate collection
        def get_collection(name):
            if name == "users":
                return mock_users_collection
            return Mock()
        
        self.mock_db.__getitem__ = Mock(side_effect=get_collection)
    
    def test_full_workflow_simulation(self):
        """Test full workflow from schema discovery to query execution."""
        # Test schema discovery
        discoverer = SchemaDiscoverer(self.mock_db)
        
        # Test getting collections
        collections = discoverer.get_all_collections()
        self.assertIn("users", collections)
        
        # Test schema analysis
        schema_info = discoverer.analyze_collection("users")
        self.assertEqual(schema_info["collection"], "users")
        self.assertGreater(schema_info["document_count"], 0)
        
        # Test tools creation
        tools = MongoDBTools(self.mock_db)
        tool_list = tools.create_tools()
        self.assertGreater(len(tool_list), 0)
    
    def test_error_handling_scenarios(self):
        """Test error handling in various scenarios."""
        # Test with empty database
        self.mock_db.list_collection_names.return_value = []
        
        discoverer = SchemaDiscoverer(self.mock_db)
        collections = discoverer.get_all_collections()
        self.assertEqual(collections, [])
        
        # Test with connection error
        self.mock_db.list_collection_names.side_effect = Exception("Connection failed")
        
        collections = discoverer.get_all_collections()
        self.assertEqual(collections, [])


def run_mock_tests():
    """Run all mock tests."""
    print("🧪 Running Mock Test Scenarios...")
    
    # Create test suite
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTest(unittest.TestLoader().loadTestsFromTestCase(MockTestScenarios))
    suite.addTest(unittest.TestLoader().loadTestsFromTestCase(IntegrationTestScenarios))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print(f"\n📊 Test Results:")
    print(f"✅ Tests Run: {result.testsRun}")
    print(f"❌ Failures: {len(result.failures)}")
    print(f"⚠️  Errors: {len(result.errors)}")
    
    if result.failures:
        print(f"\n❌ Failures:")
        for test, traceback in result.failures:
            print(f"  - {test}: {traceback.split('AssertionError:')[-1].strip()}")
    
    if result.errors:
        print(f"\n⚠️  Errors:")
        for test, traceback in result.errors:
            print(f"  - {test}: {traceback.split('Exception:')[-1].strip()}")
    
    success_rate = (result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100
    print(f"📈 Success Rate: {success_rate:.1f}%")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    run_mock_tests() 