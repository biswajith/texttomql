# Text-to-MQL API Documentation

A FastAPI-based REST API for converting natural language queries to MongoDB queries and results.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
uv sync
```

### 2. Set Environment Variables
```bash
export MONGODB_URI="your_mongodb_connection_string"
export ANTHROPIC_API_KEY="your_anthropic_api_key"
export DATABASE_NAME="your_database_name"  # Optional, defaults to 'demo_database'
```

Authentication is required on `/query`, `/generate-mql` and `/database-info` (`/health` is open):
```bash
export API_KEY="a_long_random_secret"      # sent by clients as the X-API-Key header
export CORS_ALLOWED_ORIGINS="https://app.example.com"  # Optional, comma-separated; empty = no browser origins
# For local development only: export API_AUTH_DISABLED=true
```
The server refuses to start if `API_KEY` is empty and `API_AUTH_DISABLED` is not `true`.

### 3. Start the API Server
```bash
uv run python api_server.py
```

The server will start on `http://localhost:8000` by default.

### 4. Access API Documentation
- **Swagger UI**: http://localhost:8000/docs


## 📝 API Endpoints

### 1. Query API - `/query` (POST)

Convert natural language to MongoDB results with different output formats.

**Request Body:**
```json
{
  "natural_language": "How many bank failures were there in Texas?",
  "type": "nl"  // "nl" for natural language response, "json" for raw results
}
```

#### Response Type: `nl` (Natural Language)
```json
{
  "success": true,
  "query": "How many bank failures were there in Texas?",
  "natural_response": "I found 14 bank failures in Texas. The query searched through the bank_failures collection...",
  "database": "nl_to_sql",
  "collection": "bank_failures",
  "execution_time": "1.23s",
  "result_count": 1,
  "mql_query": "db.bank_failures.countDocuments({\"state\": \"TX\"})"
}
```

#### Response Type: `json` (MongoDB Results)
```json
{
  "success": true,
  "query": "How many bank failures were there in Texas?",
  "database": "nl_to_sql",
  "collection": "bank_failures",
  "execution_time": "1.23s",
  "result_count": 1,
  "mql_query": "db.bank_failures.countDocuments({\"state\": \"TX\"})",
  "results": [
    {"count": 14}
  ]
}
```

### 2. Generate MQL API - `/generate-mql` (POST)

Convert natural language to MQL query only (no execution).

**Request Body:**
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
  "database": "nl_to_sql",
  "collection": "bank_failures",
  "execution_time": "0.45s"
}
```

### 3. Health Check - `/health` (GET)

Check API server health and connections.

**Response:**
```json
{
  "status": "healthy",
  "connections": {
    "mongodb": {"connected": true, "database": "nl_to_sql", "collections_count": 3},
    "llm": {"connected": true, "provider": "anthropic", "model": "claude-haiku-5-5", "probed": false},
    "redis_cache": {"connected": true, "keys_count": 5}
  },
  "timestamp": 1703123456.789
}
```

### 4. Database Info - `/database-info` (GET)

Get information about the connected database.

**Response:**
```json
{
  "database_name": "nl_to_sql",
  "total_collections": 3,
  "collections": ["pdf_chat", "bank_failures", "nl_to_sql"],
  "mongodb_uri_host": "localhost:27017",
  "collection_stats": [
    {"name": "pdf_chat", "document_count": 1038},
    {"name": "bank_failures", "document_count": 572},
    {"name": "nl_to_sql", "document_count": 6}
  ]
}
```

## 🔧 Usage Examples

### Using cURL

#### Query with Natural Language Response
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{
    "natural_language": "How many bank failures were there in Texas?",
    "type": "nl"
  }'
```

#### Query with JSON Results
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{
    "natural_language": "Show me 3 bank failures",
    "type": "json"
  }'
```

#### Generate MQL Only
```bash
curl -X POST "http://localhost:8000/generate-mql" \
  -H "Content-Type: application/json" \
  -d '{
    "natural_language": "Find all bank failures in California"
  }'
```

### Using Python Requests

```python
import requests

# Query API with natural language response
response = requests.post("http://localhost:8000/query", json={
    "natural_language": "How many bank failures were there in Texas?",
    "type": "nl"
})
print(response.json())

# Query API with JSON results
response = requests.post("http://localhost:8000/query", json={
    "natural_language": "Show me 3 bank failures",
    "type": "json"
})
print(response.json())

# Generate MQL only
response = requests.post("http://localhost:8000/generate-mql", json={
    "natural_language": "Find all bank failures in California"
})
print(response.json())
```

### Using JavaScript/Fetch

```javascript
// Query API with natural language response
const response = await fetch('http://localhost:8000/query', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    natural_language: 'How many bank failures were there in Texas?',
    type: 'nl'
  })
});
const data = await response.json();
console.log(data);

// Generate MQL only
const mqlResponse = await fetch('http://localhost:8000/generate-mql', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    natural_language: 'Find all bank failures in California'
  })
});
const mqlData = await mqlResponse.json();
console.log(mqlData);
```

## ⚙️ Server Configuration

### Command Line Options
```bash
python api_server.py --help

options:
  --host HOST           Host to bind to (default: 127.0.0.1)
  --port PORT           Port to bind to (default: 8000)
  --reload              Enable auto-reload for development
  --log-level LEVEL     Log level: debug, info, warning, error
```

### Development Mode
```bash
python api_server.py --reload --log-level debug
```

### Production Mode
```bash
python api_server.py --host 0.0.0.0 --port 8000 --log-level info
```

## 🛡️ Error Handling

All endpoints return consistent error responses:

```json
{
  "success": false,
  "error": "Description of the error",
  "query": "Original query if applicable",
  "database": "Database name if applicable"
}
```

### HTTP Status Codes
- `200`: Success
- `400`: Bad Request (invalid query, parsing errors)
- `500`: Internal Server Error (database/API issues)
- `503`: Service Unavailable (service not initialized)

## 🚀 Deployment

### Using Docker (Coming Soon)
```bash
docker build -t text-to-mql-api .
docker run -p 8000:8000 -e MONGODB_URI="..." -e ANTHROPIC_API_KEY="..." text-to-mql-api
```

### Using Uvicorn Directly
```bash
uvicorn api_server:app --host 0.0.0.0 --port 8000 --workers 4
```

## 📊 Performance

- **Cold Start**: ~1-2 seconds (schema discovery)
- **Warm Queries**: ~0.5-1 second (cached schemas)
- **Concurrent Requests**: Supports multiple concurrent requests
- **Caching**: Redis-based schema caching for improved performance

## 🔍 Monitoring

Check server logs for detailed information about:
- Query processing times
- Cache hit/miss rates
- Database connection status
- Error details and stack traces

The API automatically logs all requests and responses for debugging and monitoring purposes. 