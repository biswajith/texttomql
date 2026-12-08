"""Validation of LLM-generated MongoDB queries (pure functions, no DB/LLM deps)."""

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from bson import json_util

from .exceptions import QueryGenerationError, QueryValidationError

ALLOWED_OPERATIONS = ("find", "count", "aggregate")

# Operators rejected anywhere in a filter, projection or pipeline.
BANNED_KEYS = frozenset({"$where", "$function", "$accumulator", "$out", "$merge"})

ALLOWED_STAGES = frozenset({
    "$match", "$group", "$sort", "$limit", "$skip", "$project", "$addFields",
    "$set", "$unset", "$unwind", "$count", "$sortByCount", "$bucket",
    "$bucketAuto", "$facet", "$replaceRoot", "$replaceWith", "$lookup",
})

MAX_DEPTH = 50


@dataclass
class QuerySpec:
    """A validated, normalised query."""
    collection: str
    operation: str
    filter: Dict[str, Any] = field(default_factory=dict)
    projection: Optional[Dict[str, Any]] = None
    sort: Optional[Dict[str, int]] = None
    limit: Optional[int] = None
    pipeline: Optional[List[Dict[str, Any]]] = None


def parse_llm_json(text: str) -> Dict[str, Any]:
    """Strip optional ```json fences and parse as MongoDB Extended JSON."""
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
        text = text.strip()
    try:
        parsed = json_util.loads(text)
    except Exception as e:
        raise QueryGenerationError(f"LLM output is not valid JSON: {e}")
    if not isinstance(parsed, dict):
        raise QueryGenerationError("LLM output must be a single JSON object")
    return parsed


def _reject_banned_keys(node: Any, depth: int = 0) -> None:
    """Recursively reject banned operator keys in any dict/list."""
    if depth > MAX_DEPTH:
        raise QueryValidationError("Query is nested too deeply")
    if isinstance(node, dict):
        for key, value in node.items():
            if key in BANNED_KEYS:
                raise QueryValidationError(f"Operator {key} is not allowed")
            _reject_banned_keys(value, depth + 1)
    elif isinstance(node, list):
        for item in node:
            _reject_banned_keys(item, depth + 1)


def _validate_pipeline(pipeline: Any, allowed: frozenset) -> List[Dict[str, Any]]:
    if not isinstance(pipeline, list) or not pipeline:
        raise QueryValidationError("pipeline must be a non-empty list")
    for stage in pipeline:
        if not isinstance(stage, dict) or len(stage) != 1:
            raise QueryValidationError("Each pipeline stage must be a dict with exactly one key")
        (name, body), = stage.items()
        if name not in ALLOWED_STAGES:
            raise QueryValidationError(f"Pipeline stage {name} is not allowed")
        if name == "$lookup":
            if not isinstance(body, dict):
                raise QueryValidationError("$lookup must be a dict")
            if body.get("from") not in allowed:
                raise QueryValidationError("$lookup 'from' must be an allowed collection")
            if "pipeline" in body:
                _validate_pipeline(body["pipeline"], allowed)
        elif name == "$facet":
            if not isinstance(body, dict):
                raise QueryValidationError("$facet must be a dict")
            for sub in body.values():
                _validate_pipeline(sub, allowed)
    return pipeline


def validate_query(raw: Any, allowed_collections: Iterable[str], max_results: int) -> QuerySpec:
    """Validate a parsed LLM query dict and return a normalised QuerySpec.

    Raises:
        QueryValidationError: if the query is malformed or unsafe.
    """
    if not isinstance(raw, dict):
        raise QueryValidationError("Query must be a JSON object")
    allowed = frozenset(allowed_collections)

    operation = raw.get("operation")
    if operation not in ALLOWED_OPERATIONS:
        raise QueryValidationError(f"operation must be one of {', '.join(ALLOWED_OPERATIONS)}")

    collection = raw.get("collection")
    if not isinstance(collection, str) or collection not in allowed:
        raise QueryValidationError(f"Unknown collection: {collection!r}")

    # Ban dangerous operators anywhere, whatever the operation.
    for key in ("filter", "projection", "pipeline"):
        _reject_banned_keys(raw.get(key))

    if operation == "aggregate":
        pipeline = list(_validate_pipeline(raw.get("pipeline"), allowed))
        pipeline.append({"$limit": max_results})
        return QuerySpec(collection=collection, operation=operation, pipeline=pipeline)

    filt = raw.get("filter")
    if filt is None:
        filt = {}
    if not isinstance(filt, dict):
        raise QueryValidationError("filter must be an object")

    if operation == "count":
        return QuerySpec(collection=collection, operation=operation, filter=filt)

    projection = raw.get("projection")
    if projection is not None and not isinstance(projection, dict):
        raise QueryValidationError("projection must be an object or null")

    sort = raw.get("sort")
    if sort is not None:
        if not isinstance(sort, dict) or any(
            isinstance(v, bool) or v not in (1, -1) for v in sort.values()
        ):
            raise QueryValidationError("sort must be an object of field -> 1 or -1")
        sort = {k: int(v) for k, v in sort.items()} or None

    limit = raw.get("limit")
    if limit is None:
        limit = max_results
    elif isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        raise QueryValidationError("limit must be a positive integer")
    limit = min(limit, max_results)

    return QuerySpec(collection=collection, operation=operation, filter=filt,
                     projection=projection, sort=sort, limit=limit)


def render_query(spec: QuerySpec) -> str:
    """Render a validated spec as a mongosh-style display string."""
    dumps = json_util.dumps
    base = f"db.{spec.collection}"
    if spec.operation == "count":
        return f"{base}.countDocuments({dumps(spec.filter)})"
    if spec.operation == "aggregate":
        return f"{base}.aggregate({dumps(spec.pipeline)})"
    args = dumps(spec.filter)
    if spec.projection:
        args += f", {dumps(spec.projection)}"
    out = f"{base}.find({args})"
    if spec.sort:
        out += f".sort({dumps(spec.sort)})"
    return out + f".limit({spec.limit})"
