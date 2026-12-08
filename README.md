# Text-to-MQL

Converts a plain-English question into a MongoDB query, runs it, and returns the results. It ships as a command-line tool and as a small REST API.

Example: "How many bank failures were there in Texas?" becomes a `count` query on the `bank_failures` collection, and the answer comes back as a sentence plus the query that was run.

## How it works

```mermaid
graph LR
    Q[Question] --> S[Schema discovery]
    S <--> R[(Redis cache)]
    S --> L[LLM via LangChain]
    L --> J[JSON query]
    J --> V[Safety validation]
    V --> M[(MongoDB)]
    M --> N[Optional summary from the LLM]
```

1. The tool lists the collections in the database and picks the ones the question mentions (or all of them).
2. It discovers each collection's schema by sampling documents. Schemas are cached in Redis; if Redis is unavailable it falls back to an in-memory cache.
3. The LLM receives the schemas and the question and must answer with a JSON object (`operation`, `collection`, `filter`, `pipeline`, ...).
4. The JSON is validated (see Safety model). Anything unsafe or malformed is rejected before it reaches MongoDB.
5. The validated query is executed with a server-side time limit.
6. Unless JSON-only output was requested, the LLM writes a short natural-language summary of the results.

## Quick start

Requirements: Python 3.12+ (the repo pins 3.13 in `.python-version`), [uv](https://docs.astral.sh/uv/), a MongoDB database, an Anthropic API key. Redis is optional.

```bash
git clone <repository-url>
cd texttomql
uv sync

cp env.example .env        # then edit .env: set MONGODB_URI, DATABASE_NAME, ANTHROPIC_API_KEY
uv run python main.py --test
uv run python main.py "Find all bank failures in Texas"
```

`.env` is loaded automatically. Real environment variables win over `.env`.

No data yet? The demo loads a public FDIC bank-failures CSV; see [demo/README.md](demo/README.md).

## Configuration

Every environment variable the code reads. Only `ANTHROPIC_API_KEY` (or your provider's key) and a reachable MongoDB are needed for the CLI; the API server additionally needs `API_KEY`.

| Variable | Default | Meaning |
|---|---|---|
| `MONGODB_URI` | `mongodb://localhost:27017/` | MongoDB connection string |
| `DATABASE_NAME` | `demo_database` | Database to query |
| `LLM_PROVIDER` | `anthropic` | LangChain model provider |
| `LLM_MODEL` | `claude-haiku-5-5` | Model name |
| `LLM_MAX_TOKENS` | `16000` | Max tokens per LLM response |
| `ANTHROPIC_API_KEY` | none | Read by the Anthropic integration (not by this project's config). Use your provider's own variable for other providers |
| `SCHEMA_CACHE_TTL` | `3600` | Seconds before a cached schema is treated as stale |
| `MAX_SAMPLE_SIZE` | `100` | Must be positive (checked at startup). Schema sampling currently uses its own default of 100 documents |
| `QUERY_TIMEOUT` | `30` | Seconds; sent to MongoDB as a server-side time limit |
| `MAX_RESULTS` | `50` | Upper bound on documents returned by a query |
| `REDIS_ENABLED` | `true` | Set `false` to skip Redis entirely |
| `REDIS_HOST` | `localhost` | Redis host |
| `REDIS_PORT` | `6379` | Redis port |
| `REDIS_DB` | `0` | Redis database number |
| `REDIS_PASSWORD` | empty | Redis password, if any |
| `REDIS_KEY_PREFIX` | `texttomql:` | Prefix for cache keys |
| `REDIS_CACHE_TTL` | `3600` | TTL (seconds) used by schema discovery when it stores a schema |
| `API_KEY` | empty | Secret clients send as `X-API-Key`. The API server refuses to start without it |
| `API_AUTH_DISABLED` | `false` | `true` turns API authentication off. Local development only |
| `CORS_ALLOWED_ORIGINS` | empty | Comma-separated browser origins allowed to call the API (empty = none) |
| `LOG_LEVEL` | `INFO` | Log level |
| `LOG_TO_FILE` | `true` | Write logs to `logs/` in the working directory |
| `LOG_TO_CONSOLE` | `true` | Write logs to stdout |

The container setup uses a few extra variables that only `compose.yaml` reads (`MONGO_ROOT_USERNAME`, `MONGO_ROOT_PASSWORD`, `API_PORT`); see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Command line

```bash
uv run python main.py [QUERY] [options]
```

| Option | Meaning |
|---|---|
| `QUERY` | Natural-language question |
| `--mongodb-uri URI` | Override `MONGODB_URI` |
| `--database NAME` | Override `DATABASE_NAME` |
| `--llm-api-key KEY` | LLM API key (default: the provider's own env var, e.g. `ANTHROPIC_API_KEY`) |
| `--format {human,json,compact}` | Output format (default `human`) |
| `--info` | Show database information instead of running a query |
| `--test` | Test the MongoDB, LLM configuration and Redis connections |
| `--log-level {DEBUG,INFO,WARNING,ERROR}` | Logging level (default `INFO`) |

Examples:

```bash
uv run python main.py "Count users by status" --database myapp
uv run python main.py "Show me the last 5 orders" --format json
uv run python main.py --info --database myapp
uv run python main.py --test
```

The exit code is 0 on success and 1 otherwise.

## REST API

```bash
API_KEY=choose-a-secret uv run python api_server.py          # 127.0.0.1:8000
curl -H "X-API-Key: choose-a-secret" -H "Content-Type: application/json" \
     -d '{"natural_language": "How many bank failures in Texas?"}' \
     http://localhost:8000/query
```

Endpoints, request and response shapes: [docs/API.md](docs/API.md). Interactive docs are served at `/docs`.

## Safety model

The LLM's output is treated as untrusted. Before anything runs, it is checked by `src/core/query_safety.py`:

- Read-only: only the operations `find`, `count` and `aggregate` are accepted. Anything else is rejected.
- The collection must exist in the database (`$lookup` may only reference existing collections too).
- Aggregation stages are allowlisted: `$match`, `$group`, `$sort`, `$limit`, `$skip`, `$project`, `$addFields`, `$set`, `$unset`, `$unwind`, `$count`, `$sortByCount`, `$bucket`, `$bucketAuto`, `$facet`, `$replaceRoot`, `$replaceWith`, `$lookup`. Each stage must have exactly one key.
- These operators are rejected anywhere in a filter, projection or pipeline: `$where`, `$function`, `$accumulator`, `$out`, `$merge`. (`$out` and `$merge` are the write stages; the others run JavaScript.)
- Nesting deeper than 50 levels is rejected.
- Result limits: `find` gets a `limit` of at most `MAX_RESULTS`; `aggregate` always has a final `$limit` of `MAX_RESULTS` appended.
- Time limit: every query runs with `maxTimeMS` set from `QUERY_TIMEOUT`.
- API access needs an `X-API-Key`; the server will not start without `API_KEY` unless `API_AUTH_DISABLED=true`.

These checks reduce risk but are not a substitute for giving the tool a MongoDB user with read-only permissions. Do that in production.

## Changing the model or provider

- Different model: set `LLM_MODEL` (default `claude-haiku-5-5`).
- Different provider: set `LLM_PROVIDER`, add that provider's LangChain package (for example `uv add langchain-openai`) and set the API key variable that package expects. No code change is needed.

## Development

```bash
uv sync                  # runtime + dev dependencies
uv run pytest            # unit tests: no network, no real MongoDB/Redis/LLM
uv run ruff check .      # lint

# Opt-in integration tests against a real MongoDB (creates and drops a test-only database)
MONGODB_TEST_URI=mongodb://localhost:27017 uv run pytest -m integration
```

CI (`.github/workflows/ci.yml`) runs ruff and pytest on Python 3.12 and 3.13, and builds the container image.

## Documentation

- [docs/API.md](docs/API.md): REST API reference
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): running with Podman, security checklist
- [demo/README.md](demo/README.md): sample data and demo scripts
- [MCP_INTEGRATION_ANALYSIS.md](MCP_INTEGRATION_ANALYSIS.md): design note on a possible MCP integration
