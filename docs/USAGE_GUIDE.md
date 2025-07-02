# Usage Guide

This guide provides comprehensive examples and patterns for using the Text-to-MQL system effectively through both CLI and API interfaces.

## 🚀 Interface Options

### 1. FastAPI Web Service
Access via HTTP REST API with multiple endpoints:
- **Query Processing**: POST `/query` 
- **MQL Generation**: POST `/generate-mql`
- **Health Monitoring**: GET `/health`
- **Database Info**: GET `/database-info`

### 2. Command Line Interface  
Direct command-line access for interactive usage and administrative tasks.

## 📊 Query Categories and Examples

### 🔍 Collection Discovery
Explore what data is available:
- "What collections are available in this database?"
- "List all tables in the database"
- "Show me what data we have"

### 📊 Schema Analysis  
Understand data structure:
- "Show me the structure of the bank_failures collection"
- "What fields does the bank_failures table have?"
- "Analyze the schema of bank_failures collection"

### 🔎 Simple Queries
Basic data retrieval:
- "Find all bank failures in Texas"
- "Show me bank failures from 2023"
- "List banks that closed in California"

### 📈 Aggregations
Complex data analysis:
- "Count bank failures by state"
- "How many banks failed each year?"
- "Show top 10 states by bank failures"

### 🧩 Complex Queries
Multi-condition filtering:
- "Find bank failures in Texas from 2023"
- "Show me banks that failed without an acquirer"
- "List failures in the Southwest region from the last 5 years"

## 🌐 API Usage Examples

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

#### Health Check
```bash
curl -X GET "http://localhost:8000/health"
```

### Using Python Requests

```python
import requests

# Setup base URL
BASE_URL = "http://localhost:8000"

# Query with natural language response
response = requests.post(f"{BASE_URL}/query", json={
    "natural_language": "How many bank failures were there in Texas?",
    "type": "nl"
})
result = response.json()
print(f"Answer: {result['natural_response']}")

# Query with JSON results
response = requests.post(f"{BASE_URL}/query", json={
    "natural_language": "Show me 3 bank failures",
    "type": "json"
})
data = response.json()
for bank in data['results']:
    print(f"Bank: {bank['bank_name']} in {bank['state']}")

# Generate MQL only
response = requests.post(f"{BASE_URL}/generate-mql", json={
    "natural_language": "Find all bank failures in California"
})
mql_result = response.json()
print(f"MQL Query: {mql_result['mql_query']}")

# Check system health
response = requests.get(f"{BASE_URL}/health")
health = response.json()
print(f"System Status: {health['status']}")
```

### Using JavaScript/Fetch

```javascript
const BASE_URL = 'http://localhost:8000';

// Query with natural language response
async function queryWithNL(question) {
  const response = await fetch(`${BASE_URL}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      natural_language: question,
      type: 'nl'
    })
  });
  const data = await response.json();
  console.log('Answer:', data.natural_response);
  return data;
}

// Query with JSON results
async function queryWithJSON(question) {
  const response = await fetch(`${BASE_URL}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      natural_language: question,
      type: 'json'
    })
  });
  const data = await response.json();
  console.log('Results:', data.results);
  return data;
}

// Generate MQL only
async function generateMQL(question) {
  const response = await fetch(`${BASE_URL}/generate-mql`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      natural_language: question
    })
  });
  const data = await response.json();
  console.log('MQL Query:', data.mql_query);
  return data;
}

// Example usage
queryWithNL('How many bank failures were there in Texas?');
queryWithJSON('Show me 3 bank failures');
generateMQL('Find all bank failures in California');
```

## 💻 CLI Usage Examples

### Interactive Mode
```bash
# Start interactive CLI
python main.py --mode interactive

# You'll see prompts like:
# 🤖 Text-to-MQL> How many bank failures were there in Texas?
# 💬 Answer: There have been a total of 14 bank failures in Texas...
```

### Demo Mode
```bash
# Run predefined demo queries
python main.py --mode demo
```

### Administrative Tasks
```bash
# Import demo data
python main.py --mode import

# Run test suite
python main.py --mode test

# Validate environment
python main.py --validate
```

## 💡 Query Patterns and Tips

### Time-Based Queries
Use natural language for dates:
- ✅ "Find bank failures from last year"
- ✅ "Show me failures from 2020 onwards"
- ✅ "Get bank closures from March 2023"

### Comparison Queries
Express conditions naturally:
- ✅ "Find banks with certificate number greater than 10000"
- ✅ "Show me failures where fund number is less than 5"
- ✅ "Get banks that had an acquiring institution"

### Response Format Control (API Only)
Choose your preferred response format:
- `"type": "nl"` - Natural language explanation
- `"type": "json"` - Raw MongoDB results

### Aggregation Patterns
- "Count failures by state"
- "Average processing time by year"
- "Group banks by region"
- "Sum total deposits by state"

## 🚀 Best Practices

### For API Usage
1. **Use Appropriate Response Type**: Choose `"nl"` for user-facing applications, `"json"` for data processing
2. **Handle Errors**: Check the `success` field in responses
3. **Monitor Performance**: Use the `execution_time` field for optimization
4. **Health Checks**: Regularly check `/health` endpoint for system status

### For CLI Usage
1. **Be Specific**: Include collection names when possible
2. **Use Clear Conditions**: Express filters clearly
3. **Specify Time Ranges**: Be explicit about dates
4. **Limit Results**: Add limits for large datasets

### General Query Tips
1. **Start Simple**: Begin with basic queries and add complexity
2. **Use Natural Language**: Write queries as you would ask a person
3. **Be Specific**: Include relevant context and constraints
4. **Check Results**: Verify the generated MQL makes sense

## 🎯 Industry-Specific Examples

### Banking & Finance Queries
```bash
# API Examples
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "Show me bank failures in Texas from 2023", "type": "json"}'

curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "Which regions have the most bank failures?", "type": "nl"}'

# CLI Examples
python main.py --mode interactive
# Then enter: "Calculate failure rates by state"
# Then enter: "Show me banks that closed without an acquirer"
```

### Geographic Analysis
- "Count bank failures by state"
- "Show me failures in the Southwest region"
- "Which cities have had the most bank failures?"
- "Compare failure rates between regions"

### Temporal Analysis
- "Show bank failures by year"
- "Find recent failures (2020 onwards)"
- "Which months see the most bank closures?"
- "Compare failure rates across decades"

## 📊 Response Examples

### Natural Language Response (`type: "nl"`)
```json
{
  "success": true,
  "query": "How many bank failures were there in Texas?",
  "natural_response": "I found 14 bank failures in Texas. The query searched through the bank_failures collection and counted all entries where the state field equals 'TX'. This represents the total number of FDIC-insured banks that have failed in Texas according to the available data.",
  "database": "nl_to_sql",
  "collection": "bank_failures",
  "execution_time": "1.55s",
  "result_count": 1,
  "mql_query": "db.bank_failures.countDocuments({\"state\": \"TX\"})"
}
```

### JSON Results Response (`type: "json"`)
```json
{
  "success": true,
  "query": "Show me 3 bank failures",
  "database": "nl_to_sql",
  "collection": "bank_failures",
  "execution_time": "1.45s",
  "result_count": 3,
  "mql_query": "db.bank_failures.find().limit(3)",
  "results": [
    {
      "bank_name": "The Santa Anna National Bank",
      "city": "Santa Anna",
      "state": "TX",
      "closing_date": "2025-06-27"
    },
    {
      "bank_name": "Pulaski Savings Bank", 
      "city": "Chicago",
      "state": "IL",
      "closing_date": "2025-01-17"
    },
    {
      "bank_name": "Citizens Bank",
      "city": "Sac City", 
      "state": "IA",
      "closing_date": "2023-11-03"
    }
  ]
}
```

### MQL Generation Response
```json
{
  "success": true,
  "query": "Find all bank failures in California",
  "mql_query": "db.bank_failures.find({\"state\": \"CA\"}).limit(50)",
  "database": "nl_to_sql",
  "collection": "bank_failures",
  "execution_time": "0.71s"
}
```

## 🔧 Performance Tips

### API Performance
- **Schema Caching**: First-time queries ~2-5s, cached ~1-3s
- **Response Times**: Typically 1-3 seconds total
- **Health Checks**: ~50ms response time
- **Concurrent Requests**: Supported for better throughput

### CLI Performance
- Schema discovery: First time ~2-5s, cached ~1ms
- Simple queries: ~100ms-500ms
- Complex aggregations: ~500ms-2s
- Interactive mode: Maintains session for faster responses

### Optimization Strategies
1. **Use Specific Collection Names**: Faster schema loading
2. **Limit Result Sets**: Add reasonable limits to queries
3. **Cache Warm-up**: Run simple queries first to populate cache
4. **Monitor Health**: Use `/health` endpoint to check system status

## 🆘 Troubleshooting

### API Issues
```bash
# Check if API server is running
curl http://localhost:8000/health

# Test with simple query
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "test", "type": "json"}'
```

### CLI Issues
```bash
# Validate environment
python main.py --validate

# Test connections
python -c "from src.core.simple_text_to_mql import SimpleTextToMQL; print(SimpleTextToMQL().test_connection())"
```

### Common Issues and Solutions
1. **"No collections found"**: Check MongoDB connection
2. **"Schema discovery failed"**: Check Redis connection  
3. **"Query generation failed"**: Simplify the query
4. **"Execution timeout"**: Add result limits
5. **API not responding**: Check if server is running on correct port

## 📋 Available Data Fields

The bank_failures collection contains:
- `bank_name`: Name of the failed institution
- `city`: City where bank was located
- `state`: State abbreviation (TX, CA, NY, etc.)
- `certificate_number`: FDIC certificate number
- `acquiring_institution`: Bank that acquired assets (or "No Acquirer")
- `closing_date`: Date when bank was closed
- `fund_number`: FDIC fund identifier
- `closure_year`: Year of closure (derived field)
- `closure_month`: Month of closure (derived field)
- `had_acquirer`: Boolean indicating if bank was acquired
- `state_region`: US region (Northeast, Southeast, Midwest, Southwest, West)
- `data_source`: Always "FDIC Bank Failures"
- `import_timestamp`: When data was imported

## 🚀 Getting Started Checklist

### For API Usage
1. [ ] Start the API server: `python api_server.py`
2. [ ] Test health endpoint: `curl http://localhost:8000/health`
3. [ ] Try a simple query via API
4. [ ] Check API documentation: `http://localhost:8000/docs`

### For CLI Usage  
1. [ ] Validate environment: `python main.py --validate`
2. [ ] Import demo data: `python main.py --mode import`
3. [ ] Start interactive mode: `python main.py --mode interactive`
4. [ ] Try example queries from this guide

Both interfaces provide the same core functionality with different interaction patterns suitable for various use cases.
