# REST API

FastAPI server in `api_server.py`. Interactive OpenAPI docs are served at `/docs`.

## Running the server

```bash
API_KEY=choose-a-secret uv run python api_server.py
```

Options:

| Option | Default | Meaning |
|---|---|---|
| `--host` | `127.0.0.1` | Interface to bind to (use `0.0.0.0` to accept outside connections) |
| `--port` | `8000` | Port |
| `--reload` | off | Auto-reload on code changes (development) |
| `--log-level` | `info` | uvicorn log level: `debug`, `info`, `warning`, `error` |

The server reads the same settings as the CLI (`MONGODB_URI`, `DATABASE_NAME`, `ANTHROPIC_API_KEY`, ...); see the table in the [README](../README.md#configuration). For containers see [DEPLOYMENT.md](DEPLOYMENT.md).

On startup the server validates the configuration, connects to MongoDB, Redis and the LLM client, and logs any connection that failed. It still starts if a connection is down; `/health` then reports `degraded`.

## Authentication

`/query`, `/generate-mql` and `/database-info` require the header `X-API-Key` to equal the server's `API_KEY`. The comparison is constant-time.

- Missing or wrong key: HTTP 401, `{"detail": "Invalid or missing API key"}`.
- If `API_KEY` is not set, the server refuses to start (`RuntimeError`), unless `API_AUTH_DISABLED=true`. With that flag authentication is skipped for every endpoint and a warning is logged. Use it for local development only.
- `/health` needs no key.

## CORS

Browser calls are only allowed from origins listed in `CORS_ALLOWED_ORIGINS` (comma-separated, for example `https://app.example.com,http://localhost:3000`). Empty means no cross-origin access. Allowed methods are `GET` and `POST`; allowed headers are `Content-Type` and `X-API-Key`; credentials (cookies) are not allowed. Non-browser clients such as curl are not affected by CORS.

## Endpoints

### POST `/query`

Turns a question into a MongoDB query, runs it, and returns either a written answer or the raw documents.

Request body:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `natural_language` | string (non-empty) | yes | The question |
| `type` | `"nl"` or `"json"` | no, default `"nl"` | `nl`: include an LLM-written summary. `json`: return the documents and skip the summary LLM call |

Response with `type: "nl"` (HTTP 200):

```json
{
  "success": true,
  "query": "How many bank failures were there in Texas?",
  "natural_response": "There were 54 bank failures in Texas.",
  "database": "demo_database",
  "collection": "bank_failures",
  "execution_time": "2.31s",
  "result_count": 1,
  "mql_query": "db.bank_failures.countDocuments({\"state\": \"TX\"})"
}
```

Response with `type: "json"` (HTTP 200): the same fields without `natural_response`, plus `results`, a list of documents. Values that JSON cannot represent (ObjectId, dates) are returned as strings.

`result_count` is the number of returned documents; for a `count` query the single result is `{"count": N}`, so `result_count` is 1. `mql_query` is a mongosh-style string for display; it is not what was sent to the driver.

### POST `/generate-mql`

Generates and validates the query but does not run it.

Request body: `{"natural_language": "..."}` (non-empty string).

Response (HTTP 200):

```json
{
  "success": true,
  "query": "Show the 5 most recent failures",
  "mql_query": "db.bank_failures.find({}).sort({\"closing_date\": -1}).limit(5)",
  "database": "demo_database",
  "collection": "bank_failures",
  "execution_time": "1.20s"
}
```

### GET `/database-info`

Basic facts about the configured database.

```json
{
  "database_name": "demo_database",
  "total_collections": 1,
  "collections": ["bank_failures"],
  "mongodb_uri_host": "localhost:27017",
  "collection_stats": [{"name": "bank_failures", "document_count": 572}]
}
```

`collection_stats` covers only the first 5 collections. An entry whose count failed has `{"name": ..., "error": ...}` instead of `document_count`.

### GET `/health`

No authentication. Returns whether each dependency is connected; no details beyond that.

```json
{
  "status": "healthy",
  "connections": {
    "mongodb": {"connected": true},
    "llm": {"connected": true},
    "redis_cache": {"connected": true}
  },
  "timestamp": 1765155655.1
}
```

`status` is `healthy` when all three are connected and `degraded` otherwise (still HTTP 200). `llm.connected` means the client was configured; no LLM call is made. If Redis is disabled or unreachable, `redis_cache` is reported as not connected and the server uses an in-memory schema cache. Returns 503 if the service has not initialised or the check itself fails.

## Errors

| Status | When | Body |
|---|---|---|
| 400 | The question could not be turned into a safe, runnable query (LLM output invalid, query rejected by the safety checks, execution failure) | `{"success": false, "error": "...", "query": "...", "database": "..."}` |
| 401 | Missing or wrong `X-API-Key` | `{"detail": "Invalid or missing API key"}` |
| 422 | Request body fails validation (for example empty `natural_language`, or `type` other than `nl`/`json`) | FastAPI's standard `{"detail": [...]}` |
| 500 | Unexpected server error | `/query`, `/generate-mql`: `{"success": false, "error": "Internal server error: ...", "query": "..."}`. `/database-info`: `{"detail": "..."}` |
| 503 | Service not initialised, or health check failed | `{"detail": "..."}` |

## Examples

```bash
export API_KEY=choose-a-secret

# Answer in words
curl -s http://localhost:8000/query \
  -H "X-API-Key: $API_KEY" -H "Content-Type: application/json" \
  -d '{"natural_language": "How many bank failures were there in Texas?"}'

# Raw documents
curl -s http://localhost:8000/query \
  -H "X-API-Key: $API_KEY" -H "Content-Type: application/json" \
  -d '{"natural_language": "Show the last 5 bank failures", "type": "json"}'

# Query only, nothing is executed
curl -s http://localhost:8000/generate-mql \
  -H "X-API-Key: $API_KEY" -H "Content-Type: application/json" \
  -d '{"natural_language": "Count failures by state"}'

curl -s http://localhost:8000/database-info -H "X-API-Key: $API_KEY"
curl -s http://localhost:8000/health
```

## Smoke test script

`scripts/smoke_api.py` calls `/health`, `/query` (both types), `/generate-mql` and `/database-info` against `http://localhost:8000` and prints a pass/fail line for each. It sends `X-API-Key` when the `API_KEY` environment variable is set. The server must be running, with data loaded (the questions are about the demo bank-failures dataset).

```bash
API_KEY=choose-a-secret uv run python scripts/smoke_api.py
```
