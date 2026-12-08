# Simple Text-to-MQL Tool

🚀 **A focused command-line tool that converts natural language queries directly to MongoDB queries without conversation management or complex agent dependencies.**

A simplified, high-performance text-to-MQL system that converts natural language queries into MongoDB Query Language (MQL) using direct LLM integration and Redis-based schema caching.

## 🎯 Simplified Architecture

This implementation follows a **streamlined approach** focused on single-turn query processing:

```mermaid
graph LR
    A[CLI Input] --> B[Query Parser]
    B --> C{Schema Cached?}
    C -->|Yes| E[Query Generator]
    C -->|No| D[Schema Discovery]
    D --> F[Redis Cache]
    F --> E
    E --> G[Query Validator]
    G --> H[MongoDB Executor]
    H --> I[Result Formatter]
    I --> J[CLI Output]
    
    style A fill:#e3f2fd
    style E fill:#e8f5e8
    style F fill:#fff3e0
    style I fill:#fce4ec
```

## ✨ Key Features

- **🔧 Schema-Agnostic Design**: Automatically discovers and adapts to any MongoDB database structure
- **⚡ High Performance**: Redis cache provides 100x-1000x faster schema lookups (1ms vs 2-5s)
- **🎯 Simple CLI**: Direct command-line interface without conversation complexity
- **📊 Multiple Output Formats**: Human-readable, JSON, and compact formats
- **🛡️ Error Handling**: Robust error handling with helpful suggestions
- **🔄 Smart Caching**: Intelligent schema caching with configurable TTL

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- MongoDB Atlas or local MongoDB instance
- Anthropic API key (`ANTHROPIC_API_KEY`)
- Redis server (optional, for caching)

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd texttomql
```

2. **Install dependencies:**
```bash
uv sync
```

3. **Set environment variables:**
```bash
# Required
export MONGODB_URI="your_mongodb_connection_string"
export ANTHROPIC_API_KEY="your_anthropic_api_key"

# Optional
export DATABASE_NAME="your_database_name"  # defaults to 'demo_database'
export REDIS_HOST="localhost"              # defaults to 'localhost'
export REDIS_PORT="6379"                   # defaults to '6379'
```

**Authentication (API server):** `/query`, `/generate-mql` and `/database-info` require an `X-API-Key` header matching `API_KEY`. The server will not start without `API_KEY` unless `API_AUTH_DISABLED=true` (local development only). `CORS_ALLOWED_ORIGINS` is a comma-separated list of allowed browser origins (default: none). `/health` stays open and reports only connected true/false.

### Basic Usage

#### Command Line Interface
```bash
# Simple query
uv run python main.py "Find all bank failures in Texas"

# Count query
python main.py "How many users are active?"

# Complex aggregation
python main.py "Show me the top 5 states by bank failures"

# Different output formats
python main.py "Count orders by status" --format json
python main.py "Find recent orders" --format compact

# Database information
python main.py --info

# Test connections
python main.py --test
```

#### REST API Server
```bash
# Start the API server
python api_server.py

# Test the APIs
python scripts/smoke_api.py

# Access API documentation
# Swagger UI: http://localhost:8000/docs

```

## 📋 Usage Options

### Command Line Interface

```bash
python main.py [QUERY] [OPTIONS]

Arguments:
  QUERY                 Natural language query to convert to MongoDB

Options:
  --mongodb-uri URI     MongoDB connection URI
  --database NAME       Database name to query
  --llm-api-key KEY    LLM API key
  --format FORMAT       Output format (human, json, compact)
  --info                Show database information
  --test                Test all connections
  --log-level LEVEL     Logging level (DEBUG, INFO, WARNING, ERROR)
```

### REST API Server

```bash
python api_server.py [OPTIONS]

Options:
  --host HOST           Host to bind to (default: 127.0.0.1)
  --port PORT           Port to bind to (default: 8000)
  --reload              Enable auto-reload for development
  --log-level LEVEL     Log level: debug, info, warning, error
```

#### API Endpoints

**1. Query API - `/query` (POST)**
- Converts natural language to MongoDB results
- Supports both natural language and JSON response formats

**2. Generate MQL API - `/generate-mql` (POST)**  
- Converts natural language to MQL query only (no execution)
- Returns the generated MongoDB query without running it

**3. Utility Endpoints**
- `/health` (GET) - Health check and connection status
- `/database-info` (GET) - Database and collection information

For detailed API documentation and examples, see `API_README.md` or visit the auto-generated docs at `http://localhost:8000/docs` when running the server.

## 🔧 Configuration

Create a `.env` file in the project root:

```env
# MongoDB Settings
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/
DATABASE_NAME=your_database

# LLM Settings
LLM_PROVIDER=anthropic
LLM_MODEL=claude-haiku-5-5
ANTHROPIC_API_KEY=your-anthropic-api-key

# Redis Cache (optional)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_ENABLED=true
REDIS_KEY_PREFIX=texttomql:

# Application Settings
SCHEMA_CACHE_TTL=3600
MAX_RESULTS=50
QUERY_TIMEOUT=30

# API security (API server only)
API_KEY=your-long-random-secret
API_AUTH_DISABLED=false
CORS_ALLOWED_ORIGINS=
```

## 📊 Performance Features

### Schema Caching with Redis

- **Cold Start**: 1-2 seconds (direct connection + cached schema)  
- **Warm Query**: 0.5-1 second (cached schema + direct LLM call)
- **Cache TTL**: Configurable (default: 1 hour)
- **Cache Keys**: `texttomql:schema:{database}:{collection}`

### Query Processing Workflow

1. **Collection Identification**: Smart detection of target collections
2. **Schema Retrieval**: Redis-cached schema with fallback to live discovery  
3. **Query Generation**: Direct LLM integration with optimized prompts
4. **Query Execution**: Native MongoDB drivers with safety validation
5. **Response Generation**: Natural language explanation of results

## 🎯 Supported Query Types

| Query Pattern | Example | MongoDB Operation |
|---------------|---------|-------------------|
| **Count Queries** | "How many users are active?" | `countDocuments()` |
| **Find Queries** | "Show me recent orders" | `find().sort().limit()` |
| **Aggregations** | "Top 5 states by sales" | `aggregate()` pipeline |
| **Filtering** | "Find users in California" | `find({state: "CA"})` |
| **Sorting** | "Latest 10 transactions" | `find().sort({date: -1}).limit(10)` |

## 🏗️ Architecture Overview

```python
# Core Components (Simplified)
src/
├── core/
│   ├── simple_text_to_mql.py     # Main processor (replaces agent)
│   ├── query_engine.py           # Query processing engine  
│   ├── config.py                 # Configuration management
│   ├── redis_cache.py            # Schema caching
│   └── exceptions.py             # Error handling
├── database/
│   └── schema_discovery.py       # MongoDB schema analysis
└── main.py                       # CLI interface
```

## 🔄 Migration from Agent Architecture

This simplified version replaces the previous complex agent-based architecture:

### Removed Components ❌
- LangGraph conversation management
- MongoDB checkpointing and conversation memory  
- Complex agent executors and workflow agents
- Multi-turn conversation handling
- LangChain agent toolkits

### Kept Components ✅
- Schema discovery and Redis caching
- LLM integration through LangChain's `init_chat_model` (default: Claude Haiku 5.5)
- MongoDB query execution and validation
- Natural language response generation

## Changing the model

- Change the model: set `LLM_MODEL` (default `claude-haiku-5-5`).
- Change the provider: set `LLM_PROVIDER`, add that provider's LangChain package
  (e.g. `uv add langchain-openai`) and set its API key env var. No code change needed.

## 📝 Example Output

```bash
$ python main.py "How many bank failures were there in Texas?"

============================================================
🎯 QUERY RESULTS
============================================================
📝 Your Question: How many bank failures were there in Texas?
💬 Answer: There have been a total of 14 bank failures in Texas. The data shows that 14 banks in Texas have failed, indicating a relatively small number of bank closures in the state.

📊 TECHNICAL DETAILS
------------------------------------------------------------
🗃️  Database: demo_database
📋 Collection: bank_failures
⚡ Execution Time: 1.24s
📈 Results Found: 1
🔍 MongoDB Query: db.bank_failures.countDocuments({"state": "TX"})

📋 SAMPLE DATA
------------------------------------------------------------
Record 1: {count: 14}
============================================================
```

## 🧪 Testing

```bash
# Test all connections
python main.py --test

# Get database information  
python main.py --info

# Test with sample queries
python main.py "Count all documents"
python main.py "Show me 5 records" --format json
```

## Development

```bash
uv sync                  # install runtime and dev dependencies
uv run pytest            # unit tests (no network, no real MongoDB/Redis/LLM)
uv run ruff check .      # lint

# Opt-in integration tests against a real MongoDB (creates and drops a test-only database)
MONGODB_TEST_URI=mongodb://localhost:27017 uv run pytest -m integration
```

## 📈 Performance Benchmarks

| Operation | Time (Cold) | Time (Warm) | Improvement |
|-----------|-------------|-------------|-------------|
| Schema Discovery | 2-5 seconds | ~1ms | 1000x faster |
| Simple Query | 3-5 seconds | 0.5-1s | 5x faster |
| Complex Query | 5-10 seconds | 1-2s | 5x faster |

## 🛠️ Troubleshooting

### Common Issues

1. **Connection Errors**: Verify MongoDB URI and network access
2. **LLM Errors**: Check the provider API key and rate limits  
3. **Redis Errors**: Ensure Redis server is running (or disable with `REDIS_ENABLED=false`)
4. **Query Errors**: Check database name and collection existence

### Debug Mode

```bash
python main.py "your query" --log-level DEBUG
```

## 🤝 Contributing

This is a simplified, focused implementation. Contributions should maintain the streamlined architecture without adding back complex agent dependencies.

## 📄 License

MIT License - see LICENSE file for details.

---

**Focus**: Single-turn text-to-MQL conversion with high performance and simplicity. 