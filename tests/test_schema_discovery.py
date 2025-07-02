"""Tests for schema discovery functionality."""

import unittest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import sys
import os

# Add src to path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from schema_discovery import SchemaDiscoverer
from exceptions import SchemaDiscoveryError, DatabaseConnectionError


class TestSchemaDiscoverer(unittest.TestCase):
    """Test cases for SchemaDiscoverer class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_db = Mock()
        self.mock_db.name = "test_database"
        self.discoverer = SchemaDiscoverer(self.mock_db)
    
    def test_initialization(self):
        """Test proper initialization of SchemaDiscoverer."""
        self.assertEqual(self.discoverer.db, self.mock_db)
        self.assertEqual(self.discoverer.cache, {})
    
    def test_get_all_collections_success(self):
        """Test successful collection listing."""
        # Mock the database response
        self.mock_db.list_collection_names.return_value = [
            "users", "orders", "system.users", "products"
        ]
        
        collections = self.discoverer.get_all_collections()
        
        # Should filter out system collections
        expected = ["users", "orders", "products"]
        self.assertEqual(collections, expected)
        self.mock_db.list_collection_names.assert_called_once()
    
    def test_get_all_collections_database_error(self):
        """Test handling of database errors during collection listing."""
        from pymongo.errors import PyMongoError
        
        self.mock_db.list_collection_names.side_effect = PyMongoError("Connection failed")
        
        with self.assertRaises(DatabaseConnectionError):
            self.discoverer.get_all_collections()
    
    def test_analyze_collection_empty(self):
        """Test analysis of empty collection."""
        # Setup mock collection
        mock_collection = Mock()
        mock_collection.count_documents.return_value = 0
        self.mock_db.__getitem__.return_value = mock_collection
        
        result = self.discoverer.analyze_collection("empty_collection")
        
        self.assertEqual(result["status"], "empty")
        self.assertEqual(result["document_count"], 0)
        self.assertEqual(result["collection"], "empty_collection")
    
    def test_analyze_collection_with_data(self):
        """Test analysis of collection with actual data."""
        # Setup mock collection with sample data
        mock_collection = Mock()
        mock_collection.count_documents.return_value = 100
        
        # Sample documents
        sample_docs = [
            {"name": "John", "age": 30, "email": "john@example.com"},
            {"name": "Jane", "age": 25, "email": "jane@example.com"},
            {"name": "Bob", "age": 35, "active": True}
        ]
        
        mock_collection.aggregate.return_value = sample_docs
        mock_collection.index_information.return_value = {"_id_": {"key": [("_id", 1)]}}
        mock_collection.estimated_document_count.return_value = 100
        
        self.mock_db.__getitem__.return_value = mock_collection
        
        result = self.discoverer.analyze_collection("test_collection")
        
        # Verify basic structure
        self.assertEqual(result["collection"], "test_collection")
        self.assertEqual(result["document_count"], 100)
        self.assertEqual(result["sample_size"], 3)
        
        # Verify field types were detected
        field_types = result["field_types"]
        self.assertIn("name", field_types)
        self.assertIn("age", field_types)
        self.assertIn("email", field_types)
        
        # Verify type detection
        self.assertEqual(field_types["name"]["primary_type"], "string")
        self.assertEqual(field_types["age"]["primary_type"], "integer")
        self.assertEqual(field_types["email"]["primary_type"], "email")
    
    def test_analyze_nested_documents(self):
        """Test analysis of documents with nested structures."""
        mock_collection = Mock()
        mock_collection.count_documents.return_value = 50
        
        # Sample documents with nested structures
        sample_docs = [
            {
                "user": {"name": "John", "profile": {"age": 30}},
                "tags": ["developer", "python"],
                "metadata": {"created": datetime.now()}
            }
        ]
        
        mock_collection.aggregate.return_value = sample_docs
        mock_collection.index_information.return_value = {}
        mock_collection.estimated_document_count.return_value = 50
        
        self.mock_db.__getitem__.return_value = mock_collection
        
        result = self.discoverer.analyze_collection("nested_collection")
        
        # Check nested fields detection
        self.assertIn("user", result["nested_fields"])
        self.assertIn("user.profile", result["nested_fields"])
        
        # Check array fields detection
        self.assertIn("tags", result["array_fields"])
        
        # Check field types
        field_types = result["field_types"]
        self.assertIn("user.name", field_types)
        self.assertIn("user.profile.age", field_types)
        self.assertIn("tags", field_types)
    
    def test_value_type_detection(self):
        """Test various value type detection."""
        test_cases = [
            (None, "null"),
            (True, "boolean"),
            (42, "integer"),
            (3.14, "double"),
            ("hello", "string"),
            ("user@example.com", "email"),
            ("507f1f77bcf86cd799439011", "objectid_string"),
            ("2023-01-01", "date_string"),
            (datetime.now(), "date"),
            ({"key": "value"}, "object"),
            ([1, 2, 3], "array")
        ]
        
        for value, expected_type in test_cases:
            with self.subTest(value=value):
                detected_type = self.discoverer._get_value_type(value)
                self.assertEqual(detected_type, expected_type)
    
    def test_schema_caching(self):
        """Test that schema results are properly cached."""
        mock_collection = Mock()
        mock_collection.count_documents.return_value = 10
        mock_collection.aggregate.return_value = [{"field": "value"}]
        mock_collection.index_information.return_value = {}
        mock_collection.estimated_document_count.return_value = 10
        
        self.mock_db.__getitem__.return_value = mock_collection
        
        # First call - should hit the database
        result1 = self.discoverer.analyze_collection("test_collection")
        
        # Second call - should use cache
        result2 = self.discoverer.analyze_collection("test_collection")
        
        # Results should be identical
        self.assertEqual(result1, result2)
        
        # Database should only be called once
        mock_collection.count_documents.assert_called_once()
    
    def test_get_schema_summary(self):
        """Test schema summary generation."""
        # Mock a successful analysis
        mock_analysis = {
            "collection": "test_collection",
            "document_count": 1000,
            "sample_size": 100,
            "field_types": {"name": {}, "age": {}, "email": {}},
            "nested_fields": ["profile"],
            "array_fields": ["tags"]
        }
        
        with patch.object(self.discoverer, 'analyze_collection', return_value=mock_analysis):
            summary = self.discoverer.get_schema_summary("test_collection")
            
            self.assertIn("test_collection", summary)
            self.assertIn("1,000", summary)  # Formatted number
            self.assertIn("3", summary)  # Field count
            self.assertIn("1", summary)  # Nested count
            self.assertIn("1", summary)  # Array count
    
    def test_error_handling_in_analysis(self):
        """Test proper error handling during analysis."""
        from pymongo.errors import PyMongoError
        
        mock_collection = Mock()
        mock_collection.count_documents.side_effect = PyMongoError("Database error")
        self.mock_db.__getitem__.return_value = mock_collection
        
        with self.assertRaises(SchemaDiscoveryError):
            self.discoverer.analyze_collection("error_collection")
    
    def test_date_string_detection(self):
        """Test date string pattern detection."""
        date_strings = [
            "2023-01-01",
            "2023-01-01T10:30:00",
            "01/01/2023",
            "31/12/2023"
        ]
        
        non_date_strings = [
            "hello world",
            "123456",
            "not-a-date"
        ]
        
        for date_str in date_strings:
            with self.subTest(date_string=date_str):
                self.assertTrue(self.discoverer._is_date_string(date_str))
        
        for non_date in non_date_strings:
            with self.subTest(non_date_string=non_date):
                self.assertFalse(self.discoverer._is_date_string(non_date))
    
    def test_objectid_string_detection(self):
        """Test ObjectId string detection."""
        valid_objectids = [
            "507f1f77bcf86cd799439011",
            "507F1F77BCF86CD799439011"  # uppercase
        ]
        
        invalid_objectids = [
            "507f1f77bcf86cd79943901",  # too short
            "507f1f77bcf86cd799439011x",  # too long
            "not-an-objectid-string"
        ]
        
        for valid_id in valid_objectids:
            with self.subTest(objectid=valid_id):
                self.assertTrue(self.discoverer._is_objectid_string(valid_id))
        
        for invalid_id in invalid_objectids:
            with self.subTest(invalid_objectid=invalid_id):
                self.assertFalse(self.discoverer._is_objectid_string(invalid_id))
    
    def test_email_detection(self):
        """Test email pattern detection."""
        valid_emails = [
            "user@example.com",
            "test.user@domain.org",
            "name+tag@site.co.uk"
        ]
        
        invalid_emails = [
            "notanemail",
            "@domain.com",
            "user@",
            "user@domain"
        ]
        
        for email in valid_emails:
            with self.subTest(email=email):
                self.assertTrue(self.discoverer._is_email_string(email))
        
        for non_email in invalid_emails:
            with self.subTest(non_email=non_email):
                self.assertFalse(self.discoverer._is_email_string(non_email))


class TestSchemaDiscoveryIntegration(unittest.TestCase):
    """Integration tests for schema discovery (require actual MongoDB)."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        # These tests will be skipped if MongoDB is not available
        try:
            from pymongo import MongoClient
            self.client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=1000)
            self.client.server_info()  # Will raise exception if can't connect
            self.db = self.client.test_schema_discovery
            self.discoverer = SchemaDiscoverer(self.db)
            self.mongodb_available = True
        except Exception:
            self.mongodb_available = False
    
    def tearDown(self):
        """Clean up after integration tests."""
        if self.mongodb_available:
            # Clean up test data
            self.client.drop_database("test_schema_discovery")
            self.client.close()
    
    @unittest.skipUnless(True, "MongoDB not available")  # Will be set to self.mongodb_available in real test
    def test_real_collection_analysis(self):
        """Test analysis with a real MongoDB collection."""
        # Insert test data
        test_collection = self.db.test_collection
        test_data = [
            {"name": "Alice", "age": 30, "skills": ["python", "javascript"]},
            {"name": "Bob", "age": 25, "profile": {"city": "NYC", "country": "USA"}},
            {"name": "Charlie", "age": 35, "active": True, "joined": datetime.now()}
        ]
        test_collection.insert_many(test_data)
        
        # Analyze the collection
        result = self.discoverer.analyze_collection("test_collection")
        
        # Verify results
        self.assertEqual(result["document_count"], 3)
        self.assertIn("name", result["field_types"])
        self.assertIn("age", result["field_types"])
        self.assertIn("skills", result["array_fields"])
        self.assertIn("profile", result["nested_fields"])


if __name__ == "__main__":
    unittest.main() 