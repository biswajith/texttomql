"""Tests for schema discovery (src/database/schema_discovery.py)."""

import os
import unittest
from datetime import datetime
from unittest.mock import MagicMock, Mock

import pytest
from bson import ObjectId
from pymongo.errors import PyMongoError

from src.core.exceptions import DatabaseConnectionError, SchemaDiscoveryError
from src.database.schema_discovery import SchemaDiscoverer

MONGODB_TEST_URI = os.getenv("MONGODB_TEST_URI")
TEST_DB_NAME = "texttomql_schema_discovery_test_only"


def make_discoverer(collection=None):
    """Build a SchemaDiscoverer over a mocked client whose db[...] returns `collection`."""
    client = MagicMock()
    db = MagicMock()
    client.__getitem__.return_value = db
    if collection is not None:
        db.__getitem__.return_value = collection
    d = SchemaDiscoverer(client)
    d.cache = Mock()  # never touch Redis
    d.cache.get.return_value = None
    return d, client, db


class TestSchemaDiscoverer(unittest.TestCase):
    def test_initialization(self):
        d, client, _ = make_discoverer()
        self.assertIs(d.client, client)

    def test_get_all_collections_filters_system(self):
        d, _, db = make_discoverer()
        db.list_collection_names.return_value = ["users", "orders", "system.users", "products"]
        self.assertEqual(d.get_all_collections("db"), ["users", "orders", "products"])
        db.list_collection_names.assert_called_once()

    def test_get_all_collections_database_error(self):
        d, _, db = make_discoverer()
        db.list_collection_names.side_effect = PyMongoError("Connection failed")
        with self.assertRaises(DatabaseConnectionError):
            d.get_all_collections("db")

    def test_empty_collection(self):
        coll = Mock()
        coll.count_documents.return_value = 0
        d, _, _ = make_discoverer(coll)
        result = d.get_collection_schema("db", "empty")
        self.assertEqual(result["fields"], {})
        self.assertEqual(result["total_documents"], 0)
        self.assertEqual(result["sample_size"], 0)
        coll.aggregate.assert_not_called()

    def test_collection_with_data(self):
        coll = Mock()
        coll.count_documents.return_value = 100
        coll.aggregate.return_value = [
            {"name": "John", "age": 30},
            {"name": "Jane", "age": 25},
            {"name": "Bob", "age": 35, "active": True},
        ]
        d, _, _ = make_discoverer(coll)
        result = d.get_collection_schema("db", "people", sample_size=3)

        self.assertEqual(result["total_documents"], 100)
        self.assertEqual(result["sample_size"], 3)
        fields = result["fields"]
        self.assertEqual(fields["name"]["primary_type"], "string")
        self.assertEqual(fields["age"]["primary_type"], "int")
        self.assertEqual(fields["name"]["frequency"], 1.0)
        self.assertAlmostEqual(fields["active"]["frequency"], 1 / 3)
        self.assertFalse(fields["name"]["nullable"])

    def test_sample_size_capped_by_document_count(self):
        coll = Mock()
        coll.count_documents.return_value = 2
        coll.aggregate.return_value = [{"a": 1}, {"a": 2}]
        d, _, _ = make_discoverer(coll)
        result = d.get_collection_schema("db", "c", sample_size=100)
        self.assertEqual(result["sample_size"], 2)
        coll.aggregate.assert_called_once_with([{"$sample": {"size": 2}}])

    def test_nested_documents_and_arrays(self):
        coll = Mock()
        coll.count_documents.return_value = 1
        coll.aggregate.return_value = [
            {
                "user": {"name": "John", "profile": {"age": 30}},
                "tags": ["developer", "python"],
                "items": [{"sku": "a"}],
                "metadata": {"created": datetime(2024, 1, 1)},
            }
        ]
        d, _, _ = make_discoverer(coll)
        fields = d.get_collection_schema("db", "c")["fields"]
        self.assertEqual(fields["user"]["primary_type"], "object")
        self.assertIn("user.name", fields)
        self.assertIn("user.profile.age", fields)
        self.assertEqual(fields["tags"]["primary_type"], "array")
        self.assertIn("items.sku", fields)  # first element of an array of documents is analysed
        self.assertEqual(fields["metadata.created"]["primary_type"], "date")

    def test_nullable_and_mixed_types(self):
        coll = Mock()
        coll.count_documents.return_value = 3
        coll.aggregate.return_value = [{"x": 1}, {"x": None}, {"x": "s"}]
        d, _, _ = make_discoverer(coll)
        x = d.get_collection_schema("db", "c")["fields"]["x"]
        self.assertTrue(x["nullable"])
        self.assertEqual(x["primary_type"], "mixed")
        self.assertEqual(set(x["types"]), {"int", "null", "string"})

    def test_objectid_sample_values_are_strings(self):
        oid = ObjectId()
        coll = Mock()
        coll.count_documents.return_value = 1
        coll.aggregate.return_value = [{"_id": oid}]
        d, _, _ = make_discoverer(coll)
        f = d.get_collection_schema("db", "c")["fields"]["_id"]
        self.assertEqual(f["primary_type"], "objectId")
        self.assertEqual(f["sample_values"], [str(oid)])

    def test_sample_values_limited_to_five(self):
        coll = Mock()
        coll.count_documents.return_value = 10
        coll.aggregate.return_value = [{"n": i} for i in range(10)]
        d, _, _ = make_discoverer(coll)
        self.assertEqual(len(d.get_collection_schema("db", "c")["fields"]["n"]["sample_values"]), 5)

    def test_value_type_detection(self):
        d, _, _ = make_discoverer()
        cases = [
            (True, "bool"),
            (42, "int"),
            (3.14, "double"),
            ("hello", "string"),
            (ObjectId(), "objectId"),
            (datetime.now(), "date"),
            ({"key": "value"}, "object"),
            ([1, 2, 3], "array"),
            (b"bytes", "unknown"),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(d._get_value_type(value), expected)

    def test_schema_is_cached_and_cache_hit_skips_database(self):
        coll = Mock()
        coll.count_documents.return_value = 1
        coll.aggregate.return_value = [{"field": "value"}]
        d, _, _ = make_discoverer(coll)

        schema = d.get_collection_schema("db", "c")
        d.cache.set.assert_called_once()
        self.assertEqual(d.cache.set.call_args.args[0], "schema:db:c")

        d.cache.get.return_value = schema
        coll.count_documents.reset_mock()
        self.assertIs(d.get_collection_schema("db", "c"), schema)
        coll.count_documents.assert_not_called()

    def test_force_refresh_bypasses_cache(self):
        coll = Mock()
        coll.count_documents.return_value = 0
        d, _, _ = make_discoverer(coll)
        d.cache.get.return_value = {"fields": {"stale": {}}}
        result = d.get_collection_schema("db", "c", force_refresh=True)
        self.assertEqual(result["fields"], {})
        d.cache.get.assert_not_called()

    def test_error_during_discovery_is_wrapped(self):
        coll = Mock()
        coll.count_documents.side_effect = PyMongoError("Database error")
        d, _, _ = make_discoverer(coll)
        with self.assertRaises(SchemaDiscoveryError):
            d.get_collection_schema("db", "c")

    def test_invalidate_and_clear_cache(self):
        d, _, _ = make_discoverer()
        d.cache.delete.return_value = True
        d.cache.clear_all.return_value = 4
        self.assertTrue(d.invalidate_schema_cache("db", "c"))
        d.cache.delete.assert_called_once_with("schema:db:c")
        self.assertEqual(d.clear_all_schema_cache(), 4)
        d.cache.clear_all.assert_called_once_with("schema:*")


@pytest.mark.integration
@unittest.skipUnless(MONGODB_TEST_URI, "set MONGODB_TEST_URI to run integration tests against a real MongoDB")
class TestSchemaDiscoveryIntegration(unittest.TestCase):
    """Needs a real MongoDB. Creates and DROPS the database named by TEST_DB_NAME."""

    def setUp(self):
        from pymongo import MongoClient

        self.client = MongoClient(MONGODB_TEST_URI, serverSelectionTimeoutMS=2000)
        self.client.server_info()  # fail loudly if the URI is wrong
        self.discoverer = SchemaDiscoverer(self.client)
        self.discoverer.cache = Mock()
        self.discoverer.cache.get.return_value = None

    def tearDown(self):
        self.client.drop_database(TEST_DB_NAME)
        self.client.close()

    def test_real_collection_analysis(self):
        self.client[TEST_DB_NAME].people.insert_many([
            {"name": "Alice", "age": 30, "skills": ["python", "javascript"]},
            {"name": "Bob", "age": 25, "profile": {"city": "NYC", "country": "USA"}},
            {"name": "Charlie", "age": 35, "active": True, "joined": datetime.now()},
        ])
        result = self.discoverer.get_collection_schema(TEST_DB_NAME, "people")
        self.assertEqual(result["total_documents"], 3)
        self.assertEqual(result["fields"]["skills"]["primary_type"], "array")
        self.assertIn("profile.city", result["fields"])
        self.assertIn("people", self.discoverer.get_all_collections(TEST_DB_NAME))


if __name__ == "__main__":
    unittest.main()
