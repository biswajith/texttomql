# Simple Text-to-MQL Tool

🚀 **A focused command-line tool that converts natural language queries directly to MongoDB queries using MongoDB MCP Server for enhanced performance and reliability.**

A simplified, high-performance text-to-MQL system that converts natural language queries into MongoDB Query Language (MQL) using MongoDB MCP Server integration and Redis-based schema caching.

## 🎯 MCP-Enhanced Architecture

This implementation uses the **MongoDB MCP Server** for standardized database interactions:

```mermaid
graph LR
    A[CLI Input] --> B[Query Parser]
    B --> C{Schema Cached?}
    C -->|Yes| E[MCP Query Engine]
    C -->|No| D[Schema Discovery]
    D --> F[Redis Cache]
    F --> E
    E --> G[MongoDB MCP Server]
    G --> H[Query Validator]
    H --> I[Result Formatter]
    I --> J[CLI Output]
    
    style A fill:#e3f2fd
    style E fill:#e8f5e8
    style F fill:#fff3e0
    style G fill:#fce4ec
    style I fill:#f3e5f5
```

## ✨ Key Features

- **🔧 MCP Integration**: Uses official MongoDB MCP Server for reliable database operations
- **⚡ High Performance**: Redis cache provides 100x-1000x faster schema lookups (1ms vs 2-5s)
- **🎯 Simple CLI**: Direct command-line interface without conversation complexity
- **📊 Multiple Output Formats**: Human-readable, JSON, and compact formats
- **🛡️ Error Handling**: Robust error handling with helpful suggestions
- **🔄 Smart Caching**: Intelligent schema caching with configurable TTL
- **📉 76% Code Reduction**: MCP integration reduced MongoDB tools from 1,578 to 376 lines

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- MongoDB Atlas or local MongoDB instance
- OpenAI API key
- Redis server (optional, for caching)
- Node.js (for MongoDB MCP Server)

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd texttomql
```

2. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

3. **Install MongoDB MCP Server:**
```bash
npm install -g @modelcontextprotocol/server-mongodb
```

4. **Set environment variables:**
```bash
# Required
export MONGODB_URI="your_mongodb_connection_string"
export OPENAI_API_KEY="your_openai_api_key"

# Optional
export DATABASE_NAME="your_database_name"  # defaults to 'demo_database'
export REDIS_HOST="localhost"              # defaults to 'localhost'
export REDIS_PORT="6379"                   # defaults to '6379'
export MCP_ENABLED="true"                  # enable MCP integration
```

### MCP Server Setup

1. **Start MongoDB MCP Server:**
```bash
npx @modelcontextprotocol/server-mongodb \
  --connection-string="mongodb://localhost:27017" \
  --database="your_database_name" \
  --port=3000
```

2. **Verify MCP Integration:**
```bash
python main.py --test
```

### Basic Usage

#### Command Line Interface
```bash
# Simple query
python main.py "Find all bank failures in Texas"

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
python test_api.py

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
  --openai-key KEY      OpenAI API key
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

# OpenAI Settings  
OPENAI_API_KEY=sk-your-openai-api-key
OPENAI_MODEL=gpt-4o-mini

# MCP Settings
MCP_ENABLED=true
MCP_SERVER_URL=http://localhost:3000
MCP_TIMEOUT=30

# Redis Cache (optional)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_ENABLED=true
REDIS_KEY_PREFIX=texttomql:

# Application Settings
SCHEMA_CACHE_TTL=3600
MAX_RESULTS=50
QUERY_TIMEOUT=30
```

## 📊 Performance Features

### MCP Integration Benefits

- **Standardized Database Operations**: Official MongoDB MCP Server
- **Enhanced Query Generation**: MongoDB-optimized prompts and processing
- **Better Error Handling**: Consistent error responses from MCP server
- **Future-Proof**: Leverages MongoDB's official tooling

### Schema Caching with Redis

- **Cold Start**: 1-2 seconds (direct connection + cached schema)  
- **Warm Query**: 0.5-1 second (cached schema + direct LLM call)
- **Cache TTL**: Configurable (default: 1 hour)
- **Cache Keys**: `texttomql:schema:{database}:{collection}`

### Query Processing Workflow

1. **Collection Identification**: Smart detection of target collections
2. **Schema Retrieval**: Redis-cached schema with fallback to live discovery  
3. **Query Generation**: MCP-optimized LLM integration
4. **Query Execution**: MongoDB MCP Server with safety validation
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
# Core Components (MCP-Enhanced)
src/
├── core/
│   ├── simple_text_to_mql.py     # Main processor
│   ├── query_engine.py           # Query processing engine  
│   ├── simple_mcp_adapter.py     # MCP integration adapter
│   ├── config.py                 # Configuration management
│   ├── redis_cache.py            # Schema caching
│   └── exceptions.py             # Error handling
├── database/
│   ├── mongodb_tools.py          # MCP-based MongoDB tools (376 lines)
│   └── schema_discovery.py       # MongoDB schema analysis
└── main.py                       # CLI interface
```

## 🔄 MCP Migration Benefits

This MCP-enhanced version provides significant improvements:

### Code Reduction ✅
- **Before**: 1,578 lines of custom MongoDB tools
- **After**: 376 lines of MCP-based implementation
- **Reduction**: 76% code reduction in core functionality

### Enhanced Features ✅
- **Official MongoDB Support**: Uses MongoDB's official MCP server
- **Standardized Operations**: Consistent database interactions
- **Better Error Handling**: MCP server provides detailed error information
- **Future-Proof**: Leverages MongoDB's evolving tooling

### Maintained Performance ✅
- **Redis Caching**: Preserved high-performance schema caching
- **Fast Queries**: MCP server optimized for MongoDB operations
- **Scalable Architecture**: MCP protocol supports enterprise scaling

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
🔧 Engine: MongoDB MCP Server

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

## 📈 Performance Benchmarks

| Operation | Time (Cold) | Time (Warm) | Improvement |
|-----------|-------------|-------------|-------------|
| Schema Discovery | 2-5 seconds | ~1ms | 1000x faster |
| Simple Query | 3-5 seconds | 0.5-1s | 5x faster |
| Complex Query | 5-10 seconds | 1-2s | 5x faster |
| MCP Integration | 1-2 seconds | 0.5-1s | 2x faster |

## 🛠️ Troubleshooting

### Common Issues

1. **MCP Server Connection**: Ensure MongoDB MCP Server is running on port 3000
2. **Connection Errors**: Verify MongoDB URI and network access
3. **OpenAI Errors**: Check API key and rate limits  
4. **Redis Errors**: Ensure Redis server is running (or disable with `REDIS_ENABLED=false`)
5. **Query Errors**: Check database name and collection existence

### Debug Mode

```bash
python main.py "your query" --log-level DEBUG
```

### MCP Server Issues

```bash
# Check MCP server status
curl http://localhost:3000/health

# Restart MCP server
npx @modelcontextprotocol/server-mongodb \
  --connection-string="mongodb://localhost:27017" \
  --database="your_database_name" \
  --port=3000
```

## 🤝 Contributing

This is a simplified, focused implementation with MCP integration. Contributions should maintain the streamlined architecture and leverage MongoDB's official MCP server capabilities.

## 📄 License

MIT License - see LICENSE file for details.

---

**Focus**: Single-turn text-to-MQL conversion with MongoDB MCP Server integration for enhanced reliability and performance. 