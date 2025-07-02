# Usage Guide

This guide provides comprehensive examples and patterns for using the Text-to-MQL system effectively.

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

## 🚀 Best Practices

1. **Be Specific**: Include collection names when possible
2. **Use Clear Conditions**: Express filters clearly
3. **Specify Time Ranges**: Be explicit about dates
4. **Limit Results**: Add limits for large datasets

## 🎯 Industry-Specific Examples

### Banking & Finance
- "Show me bank failures in Texas from 2023"
- "Find institutions with assets over $1 billion" ⚠️ (Note: Asset data not available in current dataset)
- "Calculate failure rates by state"
- "Which regions have the most bank failures?"
- "Show me banks that closed without an acquirer"
- "Find failures by specific acquiring institutions"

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

## 🔧 Performance Tips

- Schema discovery: First time ~2-5s, cached ~1ms
- Simple queries: ~100ms-500ms
- Complex aggregations: ~500ms-2s

## 🆘 Troubleshooting

Common issues and solutions:
1. **"No collections found"**: Check MongoDB connection
2. **"Schema discovery failed"**: Check Redis connection
3. **"Query generation failed"**: Simplify the query
4. **"Execution timeout"**: Add result limits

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
