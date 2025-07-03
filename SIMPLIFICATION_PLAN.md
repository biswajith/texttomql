# Text-to-MQL Simplification Plan

## 🎯 Objective
Transform the current complex chatbot-style system into a simple, focused command-line tool that converts natural language queries directly to MongoDB queries without any conversation management or LangGraph dependencies.

## 📋 Current State Analysis

### Features to Remove ❌
1. **Conversation Memory & Chat History**
   - LangGraph conversation management
   - MongoDB checkpointing (`MongoDBSaver`)
   - Thread management and conversation continuity
   - Interactive chat loop in main.py

2. **Complex Agent Architecture**
   - LangGraph ReAct agents
   - Structured workflow agents  
   - Agent executors with conversation state
   - Multi-turn conversation handling

3. **Chatbot Dependencies**
   - `langgraph` library imports
   - `langgraph.checkpoint.mongodb`
   - `MessagesState` and conversation threading
   - Interactive mode with persistent sessions

### Features to Keep ✅
1. **Core Natural Language Processing**
   - LLM integration for query understanding
   - OpenAI ChatGPT for text interpretation
   - Natural language to MQL conversion logic

2. **Schema Discovery & Caching**
   - MongoDB collection analysis
   - Field type detection and sampling
   - Redis-based schema caching (performance critical)
   - Dynamic schema adaptation

3. **Query Generation & Execution**
   - MongoDB query building logic
   - Query validation and safety checks
   - Direct query execution and result formatting

## 🏗️ New Simplified Architecture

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

## 📝 Implementation Plan

### Phase 1: Core Workflow Simplification

#### 1.1 Create New Simple Query Engine
**File**: `src/core/query_engine.py`
```python
class SimpleQueryEngine:
    def __init__(self, mongodb_uri: str, database_name: str, openai_api_key: str):
        # Direct MongoDB connection
        # Simple OpenAI client
        # Schema discoverer with caching
        
    def process_query(self, natural_language_query: str) -> Dict[str, Any]:
        # 1. Analyze available collections (if needed)
        # 2. Get/cache schema for relevant collections  
        # 3. Use LLM to generate MQL query
        # 4. Validate and execute query
        # 5. Return formatted results
```

#### 1.2 Simplify Schema Discovery
**File**: `src/database/schema_discovery.py` (modifications)
- Keep Redis caching functionality
- Remove conversation-aware features
- Add simple collection auto-detection
- Maintain field type analysis and sampling

#### 1.3 Create Direct LLM Query Generator
**File**: `src/core/llm_query_generator.py`
```python
class LLMQueryGenerator:
    def __init__(self, openai_client):
        # Simple OpenAI client wrapper
        
    def generate_mql_query(self, natural_language: str, schema_info: Dict) -> str:
        # Direct LLM call with schema context
        # Return MongoDB query string
        # No conversation history or agent complexity
```

### Phase 2: Remove Agent Dependencies

#### 2.1 Replace TextToMQLAgent
**File**: `src/agents/text_to_mql_agent.py` → **DELETE**
**New File**: `src/core/simple_text_to_mql.py`
```python
class SimpleTextToMQL:
    def __init__(self, config):
        self.query_engine = SimpleQueryEngine(...)
        self.schema_cache = RedisCache()
        
    def query(self, natural_language: str) -> Dict[str, Any]:
        # Single-turn query processing
        # No conversation state or memory
```

#### 2.2 Remove LangGraph Dependencies
- Remove all `langgraph` imports
- Remove `langchain.agents` usage
- Keep only `langchain_openai.ChatOpenAI` for LLM calls
- Remove conversation memory and checkpointing

#### 2.3 Simplify MongoDB Tools
**File**: `src/database/mongodb_tools.py` (simplify)
- Keep query execution logic
- Remove agent-based tool creation
- Direct function calls instead of LangChain tools
- Maintain query validation

### Phase 3: Command Line Interface

#### 3.1 New Simple CLI
**File**: `main.py` (major rewrite)
```python
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('query', help='Natural language query')
    parser.add_argument('--database', help='Database name')
    parser.add_argument('--collection', help='Collection hint (optional)')
    
    args = parser.parse_args()
    
    # Initialize simple engine
    engine = SimpleTextToMQL(config)
    
    # Process single query
    result = engine.query(args.query)
    
    # Display results
    print_results(result)
```

#### 3.2 Output Formatting
- **Human-readable response**: Natural language explanation of results
- **JSON format**: For structured data and API integration
- **Table format**: For simple tabular results
- **Error messages**: With suggestions and helpful hints
- **Performance metrics**: Query time, cache hits, result counts

### Phase 4: Configuration Cleanup

#### 4.1 Remove Unused Config Options
**File**: `src/core/config.py`
- Remove LangGraph settings
- Remove conversation/memory settings
- Remove agent configuration options
- Keep MongoDB, OpenAI, and Redis settings

#### 4.2 Update Dependencies
**File**: `requirements.txt`
- Remove `langgraph` and related packages
- Remove `langchain.agents` dependencies
- Keep `langchain_openai` for LLM calls
- Keep `pymongo`, `redis`, core packages

## 🔧 Technical Implementation Details

### Query Processing Workflow
```python
def process_query(natural_language: str) -> Dict[str, Any]:
    # 1. Parse intent and extract collection hints
    collections = self._identify_target_collections(natural_language)
    
    # 2. Get schema (cached or fresh)
    schemas = {}
    for collection in collections:
        schema_key = f"schema:{self.database}:{collection}"
        schemas[collection] = self.cache.get(schema_key) or self._discover_schema(collection)
    
    # 3. Generate MQL query using LLM
    prompt = self._build_query_prompt(natural_language, schemas)
    mql_query = self.llm.generate(prompt)
    
    # 4. Validate and execute
    validated_query = self._validate_query(mql_query)
    results = self._execute_query(validated_query)
    
    # 5. Generate user-friendly response
    response_prompt = self._build_response_prompt(natural_language, results, mql_query)
    natural_response = self.llm.generate(response_prompt)
    
    # 6. Format complete response
    return self._format_complete_response(natural_language, mql_query, results, natural_response)
```

### Schema Caching Strategy
- **Cache Key**: `texttomql:schema:{database}:{collection}`
- **TTL**: 1 hour (configurable)
- **Cache Miss**: Auto-discovery with sampling
- **Cache Hit**: Instant schema retrieval (~1ms vs ~2-5s)

### LLM Prompt Templates

#### Query Generation Prompt
```python
QUERY_GENERATION_PROMPT = """
Given this MongoDB collection schema:
{schema_info}

Convert this natural language query to MongoDB MQL:
"{natural_language_query}"

Rules:
1. Return only valid MongoDB query syntax
2. Use appropriate aggregation vs find operations
3. Handle date/time queries intelligently
4. Include appropriate limits for large results

MongoDB Query:
"""
```

#### Response Generation Prompt
```python
RESPONSE_GENERATION_PROMPT = """
Original question: "{natural_language_query}"
MongoDB query executed: {mql_query}
Query results: {results_summary}

Provide a clear, user-friendly explanation of the results in natural language. 
Include:
1. A summary of what was found (count, key insights)
2. Brief description of the data returned
3. Any notable patterns or highlights

Response:
"""
```

## 📊 Performance Improvements

### Before (Current Complex System)
- **Cold Start**: 5-10 seconds (agent initialization + schema discovery)
- **Warm Query**: 3-5 seconds (conversation context + agent processing)
- **Memory Usage**: High (agent state + conversation history)

### After (Simplified System)
- **Cold Start**: 1-2 seconds (direct connection + cached schema)
- **Warm Query**: 0.5-1 second (cached schema + direct LLM call)
- **Memory Usage**: Minimal (stateless processing)

## 🗂️ File Structure Changes

### Files to Delete
```
src/agents/text_to_mql_agent.py
tests/test_agent_memory.py (if exists)
docs/AGENT_ARCHITECTURE.md (if exists)
```

### Files to Create
```
src/core/query_engine.py
src/core/llm_query_generator.py  
src/core/simple_text_to_mql.py
src/cli/command_line.py
```

### Files to Modify
```
main.py (major rewrite)
src/core/config.py (cleanup)
src/database/mongodb_tools.py (simplify)
requirements.txt (dependency cleanup)
README.md (update usage examples)
```

## 🎯 User-Friendly Response Strategy

The system provides **dual responses** for maximum usability:

### 1. Natural Language Response (Primary)
- **Human-readable explanation** of what was found
- **Contextual insights** based on the original question
- **Summary statistics** (counts, trends, highlights)
- **Plain English interpretation** of complex data

### 2. Technical Details (Secondary)
- **MongoDB query** that was executed
- **Raw results** for further processing
- **Performance metrics** and debugging info

### Response Examples

#### Simple Query
**Input**: `"How many bank failures were there in Texas?"`
**Natural Response**: `"There were 23 bank failures in Texas. The data shows institutions that closed between 2008 and 2023, with the highest number occurring during 2009-2010."`
**Technical**: `db.bank_failures.countDocuments({state: "TX"})`

#### Complex Aggregation
**Input**: `"Show me the top 5 states by bank failures"`
**Natural Response**: `"Based on the data, the top 5 states by bank failures are: 1) Georgia (93 failures), 2) Florida (76 failures), 3) Illinois (69 failures), 4) California (41 failures), and 5) Minnesota (23 failures). Georgia had significantly more failures than other states."`
**Technical**: Aggregation pipeline with grouping and sorting

## 🚀 Usage Examples

### New Simple CLI Usage
```bash
# Basic query
python main.py "Find all bank failures in Texas"

# With database specification
python main.py "Count users by status" --database myapp

# Complex aggregation
python main.py "Show me top 10 states by bank failures in 2023"
```

### Expected Output
```json
{
  "success": true,
  "query": "Find all bank failures in Texas",
  "mql_query": "db.bank_failures.find({state: 'TX'})",
  "natural_response": "I found 23 bank failures in Texas. Here are the results showing the bank name, city, and closing date for each failed institution in Texas.",
  "results": [...],
  "execution_time": "0.8s",
  "cache_hit": true,
  "database": "demo_database",
  "collection": "bank_failures"
}
```

## ✅ Success Criteria

1. **Functionality**: Single command converts natural language → MQL → results
2. **Performance**: Sub-1 second response time for cached schemas
3. **Simplicity**: No conversation state or complex agent logic
4. **Reliability**: Direct LLM calls with robust error handling
5. **Caching**: Schema cache provides significant performance boost
6. **Maintainability**: Clean, focused codebase without chatbot complexity

## 🎯 Next Steps

1. **Review this plan** - Confirm approach and priorities
2. **Phase 1 Implementation** - Create core query engine
3. **Testing** - Validate functionality with existing demo data
4. **Documentation Update** - Reflect simplified architecture
5. **Performance Benchmarking** - Measure improvements

This plan transforms your complex conversational system into a focused, high-performance text-to-MQL tool while preserving the essential schema caching that provides significant performance benefits. 