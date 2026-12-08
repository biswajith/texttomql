"""Tests for LLM query validation (src/core/query_safety.py)."""

import os
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.core.exceptions import QueryGenerationError, QueryValidationError
from src.core.query_safety import parse_llm_json, render_query, validate_query

COLLS = {"users", "orders"}
MAX = 50


def v(raw):
    return validate_query(raw, COLLS, MAX)


def agg(*stages):
    return {"collection": "users", "operation": "aggregate", "pipeline": list(stages)}


def test_valid_find():
    spec = v({"collection": "users", "operation": "find", "filter": {"a": 1},
              "projection": {"a": 1}, "sort": {"age": -1}, "limit": 10})
    assert spec.filter == {"a": 1} and spec.sort == {"age": -1} and spec.limit == 10
    assert render_query(spec) == 'db.users.find({"a": 1}, {"a": 1}).sort({"age": -1}).limit(10)'


def test_valid_count_default_filter():
    spec = v({"collection": "users", "operation": "count"})
    assert spec.filter == {}
    assert render_query(spec) == "db.users.countDocuments({})"


def test_valid_aggregate_gets_trailing_limit():
    spec = v(agg({"$match": {"a": 1}}, {"$group": {"_id": "$s", "n": {"$sum": 1}}}))
    assert spec.pipeline[-1] == {"$limit": MAX}
    assert render_query(spec).startswith("db.users.aggregate([")


def test_find_limit_defaults_and_clamps():
    assert v({"collection": "users", "operation": "find"}).limit == MAX
    assert v({"collection": "users", "operation": "find", "limit": 10000}).limit == MAX


@pytest.mark.parametrize("op", ["$where", "$function", "$accumulator", "$out", "$merge"])
def test_banned_operator_top_level_and_nested(op):
    with pytest.raises(QueryValidationError):
        v({"collection": "users", "operation": "find", "filter": {op: "x"}})
    with pytest.raises(QueryValidationError):
        v({"collection": "users", "operation": "count", "filter": {"a": {"$and": [{op: 1}]}}})
    with pytest.raises(QueryValidationError):
        v(agg({"$match": {"$expr": {"$and": [{op: "x"}]}}}))
    with pytest.raises(QueryValidationError):
        v(agg({"$facet": {"f": [{"$match": {"x": {op: 1}}}]}}))
    with pytest.raises(QueryValidationError):
        v(agg({"$lookup": {"from": "orders", "as": "o", "pipeline": [{"$match": {op: 1}}]}}))


@pytest.mark.parametrize("stage", ["$unionWith", "$graphLookup", "$out", "$merge",
                                   "$currentOp", "$listSessions"])
def test_non_allowlisted_stage_rejected(stage):
    with pytest.raises(QueryValidationError):
        v(agg({stage: {}}))
    with pytest.raises(QueryValidationError):
        v(agg({"$facet": {"f": [{stage: {}}]}}))


def test_unknown_collection_rejected():
    with pytest.raises(QueryValidationError):
        v({"collection": "secrets", "operation": "find"})
    with pytest.raises(QueryValidationError):
        v({"operation": "find"})


def test_lookup_collection_checked():
    ok = {"$lookup": {"from": "orders", "localField": "id", "foreignField": "u", "as": "o"}}
    v(agg(ok))
    with pytest.raises(QueryValidationError):
        v(agg({"$lookup": {"from": "secrets", "as": "o", "pipeline": [{"$match": {}}]}}))


def test_nested_pipeline_stage_allowlist():
    with pytest.raises(QueryValidationError):
        v(agg({"$lookup": {"from": "orders", "as": "o", "pipeline": [{"$unionWith": "x"}]}}))


@pytest.mark.parametrize("raw", [
    {"collection": "users", "operation": "drop"},
    {"collection": "users", "operation": "find", "filter": []},
    {"collection": "users", "operation": "find", "projection": "a"},
    {"collection": "users", "operation": "find", "sort": {"a": 2}},
    {"collection": "users", "operation": "find", "sort": ["a"]},
    {"collection": "users", "operation": "find", "limit": 0},
    {"collection": "users", "operation": "find", "limit": "5"},
    {"collection": "users", "operation": "find", "limit": True},
    {"collection": "users", "operation": "aggregate"},
    {"collection": "users", "operation": "aggregate", "pipeline": []},
    {"collection": "users", "operation": "aggregate", "pipeline": {"$match": {}}},
    {"collection": "users", "operation": "aggregate", "pipeline": [{"$match": {}, "$sort": {}}]},
    {"collection": "users", "operation": "aggregate", "pipeline": ["$match"]},
    {"collection": ["users"], "operation": "find"},
    "not a dict",
])
def test_bad_types_rejected(raw):
    with pytest.raises(QueryValidationError):
        v(raw)


def test_extended_json_date_parses():
    raw = parse_llm_json('{"collection": "users", "operation": "find", '
                         '"filter": {"d": {"$gte": {"$date": "2020-01-31T00:00:00Z"}}}}')
    spec = v(raw)
    assert isinstance(spec.filter["d"]["$gte"], datetime)
    assert '"$date"' in render_query(spec)


def test_json_fences_stripped():
    raw = parse_llm_json('```json\n{"collection": "users", "operation": "count"}\n```')
    assert raw["operation"] == "count"


@pytest.mark.parametrize("text", [
    "__import__('os').system('id')",
    "{'collection': __import__('os').system('id')}",
    "COLLECTION: users\nQUERY: db.users.find({})",
    "[1, 2]",
    "",
])
def test_unparseable_output_rejected(text):
    with pytest.raises(QueryGenerationError):
        parse_llm_json(text)
