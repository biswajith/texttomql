# Usage Guide

This guide provides comprehensive instructions for using the Text-to-MQL system through both the API server and CLI interfaces.

## 🚀 Quick Start

### 1. API Server (Recommended)

Start the FastAPI server:
```bash
python api_server.py
```

Access the interactive documentation:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 2. CLI Interface

Run the command-line interface:
```bash
python main.py --mode interactive
```

## 📡 API Usage

### Core Endpoints

#### POST /query
Convert natural language to MongoDB query results.

**Request:**
```json
{
  "natural_language": "Show me the last 5 bank failures",
  "type": "json"
}
```

**Response (JSON type):**
```json
{
  "success": true,
  "query": "Show me the last 5 bank failures",
  "database": "nl_to_sql",
  "collection": "bank_failures",
  "execution_time": "1.45s",
  "result_count": 5,
  "mql_query": "db.bank_failures.find().sort({closing_date: -1}).limit(5)",
  "results": [
    {
      "bank_name": "The Santa Anna National Bank",
      "city": "Santa Anna",
      "state": "TX",
      "closing_date": "2025-06-27"
    }
  ]
}
```

**Response (Natural language type):**
```json
{
  "success": true,
  "query": "Show me the last 5 bank failures",
  "natural_response": "I found 5 recent bank failures. The most recent was The Santa Anna National Bank in Santa Anna, TX, which closed on June 27, 2025...",
  "database": "nl_to_sql",
  "collection": "bank_failures",
  "execution_time": "1.55s",
  "result_count": 5,
  "mql_query": "db.bank_failures.find().sort({closing_date: -1}).limit(5)"
}
```

#### POST /generate-mql
Generate MongoDB query without execution.

**Request:**
```json
{
  "natural_language": "Find all bank failures in California"
}
```

**Response:**
```json
{
  "success": true,
  "query": "Find all bank failures in California",
  "mql_query": "db.bank_failures.find({\"state\": \"CA\"})",
  "collection": "bank_failures"
}
```

#### GET /health
Check system health and connections.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-01-02T12:00:00Z",
  "services": {
    "mongodb": "connected",
    "redis": "connected",
    "openai": "connected"
  }
}
```

#### GET /database-info
Get database information and available collections.

**Response:**
```json
{
  "database": "nl_to_sql",
  "collections": [
    {
      "name": "bank_failures",
      "document_count": 572,
      "size_mb": 0.5
    }
  ]
}
```

### Query Types

#### JSON Type (Optimized)
- Returns raw data results
- **50% fewer LLM calls** (cost optimized)
- Faster response times
- Includes up to 50 sample records

#### Natural Language Type
- Returns human-readable response
- Full LLM processing for natural language generation
- More detailed explanations
- Better for user-facing applications

### Example Queries

#### Simple Queries
```bash
# Count records
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "How many bank failures were there?", "type": "json"}'

# Filter by state
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "Show me bank failures in Texas", "type": "json"}'

# Date range queries
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "Find bank failures from 2020 to 2025", "type": "json"}'
```

#### Complex Queries
```bash
# Aggregation queries
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "Count bank failures by state", "type": "json"}'

# Sorting and limiting
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "Show me the 10 most recent bank failures", "type": "json"}'

# Multiple conditions
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "Find California banks that failed but had no acquirer", "type": "json"}'
```

## 💻 CLI Usage

### Interactive Mode
```bash
python main.py --mode interactive
```

**Example Session:**
```
Text-to-MQL Interactive Mode
============================

Enter your query (or 'quit' to exit):
> Show me the last 3 bank failures

Processing query: Show me the last 3 bank failures
✅ Query processed successfully in 1.45s

Results:
- The Santa Anna National Bank (Santa Anna, TX) - 2025-06-27
- Pulaski Savings Bank (Chicago, IL) - 2025-01-17
- First National Bank (Anytown, CA) - 2024-12-15

Enter your query (or 'quit' to exit):
> quit
```

### Demo Mode
```bash
python main.py --mode demo
```

Runs a series of example queries to demonstrate system capabilities.

### Data Import
```bash
python main.py --mode import
```

Imports the bank failures dataset into MongoDB.

### Environment Validation
```bash
python main.py --validate
```

Checks all required environment variables and connections.

## 🔧 Configuration

### Environment Variables

Create a `.env` file:
```bash
# Required
MONGODB_URI=mongodb://localhost:27017/
DATABASE_NAME=demo_database
OPENAI_API_KEY=your_openai_api_key

# Optional
REDIS_HOST=localhost
REDIS_PORT=6379
API_HOST=127.0.0.1
API_PORT=8000
LOG_LEVEL=INFO
```

### Performance Settings

```bash
# Schema discovery sample size
MAX_SAMPLE_SIZE=100

# Query timeout
QUERY_TIMEOUT=30

# Maximum results
MAX_RESULTS=50

# Cache TTL
REDIS_CACHE_TTL=3600
```

## 📊 Query Examples by Category

### Discovery Queries
```bash
# What collections are available?
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "What collections are in this database?", "type": "json"}'

# Show collection structure
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "What fields are in the bank_failures collection?", "type": "json"}'
```

### Counting and Aggregation
```bash
# Simple counts
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "How many total bank failures are there?", "type": "json"}'

# Group by field
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "Count bank failures by state", "type": "json"}'

# Date-based aggregation
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "How many bank failures per year?", "type": "json"}'
```

### Filtering and Searching
```bash
# Geographic filtering
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "Find all bank failures in the Southeast region", "type": "json"}'

# Date range filtering
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "Show bank failures between 2008 and 2012", "type": "json"}'

# Text search
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "Find banks with 'National' in the name", "type": "json"}'
```

### Sorting and Limiting
```bash
# Recent failures
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "Show me the 5 most recent bank failures", "type": "json"}'

# Top states by failures
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "Show the top 10 states by number of bank failures", "type": "json"}'
```

## 🛠️ Troubleshooting

### Common Issues

#### Connection Errors
```bash
# Check MongoDB connection
mongo "$MONGODB_URI"

# Check Redis connection
redis-cli -h $REDIS_HOST -p $REDIS_PORT ping

# Check OpenAI API
curl -H "Authorization: Bearer $OPENAI_API_KEY" https://api.openai.com/v1/models
```

#### Performance Issues
```bash
# Check cache status
curl http://localhost:8000/health

# Monitor logs
tail -f logs/text_to_mql_$(date +%Y%m%d).log

# Check resource usage
htop
```

#### Query Errors
```bash
# Validate environment
python main.py --validate

# Test with simple query
curl -X POST http://localhost:8000/query \
  -d '{"natural_language": "Show me 1 bank failure", "type": "json"}'
```

### Error Responses

#### Validation Error
```json
{
  "success": false,
  "error": "Invalid request format",
  "details": "natural_language field is required"
}
```

#### Processing Error
```json
{
  "success": false,
  "error": "Query processing failed",
  "query": "Show me bank failures",
  "details": "Connection timeout"
}
```

## 🚀 Performance Tips

### For JSON Requests
- Use `"type": "json"` for faster responses and lower costs
- Results include up to 50 sample records
- 50% fewer LLM calls compared to natural language responses

### For Natural Language Requests
- Use `"type": "nl"` for user-facing applications
- Provides detailed explanations and context
- Better for complex analytical queries

### Caching Benefits
- Schema discovery is cached for 1 hour
- Subsequent queries are 100x-1000x faster
- Cache automatically refreshes when needed

## 📈 Monitoring and Logging

### Health Monitoring
```bash
# Check system health
curl http://localhost:8000/health

# Get database info
curl http://localhost:8000/database-info
```

### Log Monitoring
```bash
# View application logs
tail -f logs/text_to_mql_$(date +%Y%m%d).log

# View error logs
tail -f logs/text_to_mql_errors_$(date +%Y%m%d).log

# Search for specific errors
grep "ERROR" logs/text_to_mql_*.log
```

### Performance Metrics
- Query processing time: ~1.5s average
- Schema cache hits: ~1ms response time
- API response time: <3s total
- Success rate: >95%

## 🎯 Best Practices

### Query Formulation
- Be specific about what you want to find
- Include relevant filters (dates, locations, etc.)
- Use natural language that clearly expresses intent
- For large datasets, specify limits

### Performance Optimization
- Use JSON type for data retrieval
- Leverage schema caching for repeated queries
- Monitor cache hit rates
- Use appropriate timeouts for complex queries

### Error Handling
- Always check the `success` field in responses
- Handle connection errors gracefully
- Implement retry logic for transient failures
- Log errors for debugging

This usage guide provides comprehensive instructions for using the Text-to-MQL system effectively in both development and production environments.
