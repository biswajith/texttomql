# System Architecture

This document provides a comprehensive overview of the Text-to-MQL system architecture, component interactions, and detailed workflow processes.

## 🏗️ System Architecture Overview

The system now uses a **simplified API-based architecture** with FastAPI serving both CLI and web API interfaces:

```mermaid
sequenceDiagram
    participant U as 👤 User/Client
    participant API as 🚀 FastAPI Server
    participant P as 🔧 SimpleTextToMQL
    participant QE as 🧠 Query Engine
    participant S as 🔍 Schema Discovery
    participant R as ⚡ Redis Cache
    participant M as 🗄️ MongoDB
    
    U->>API: HTTP Request (POST /query)
    API->>P: Natural Language Query
    P->>QE: Process Query
    QE->>S: Analyze Collections
    S->>R: Check Schema Cache
    alt Cache Hit
        R-->>S: Cached Schema (~1ms)
    else Cache Miss
        S->>M: Sample Documents (~2-5s)
        M-->>S: Schema Information
        S->>R: Store Schema in Cache
    end
    S-->>QE: Field Types & Structure
    QE->>QE: Generate & Validate MQL
    QE->>M: Execute Query
    M-->>QE: Query Results
    QE-->>P: Formatted Response
    P-->>API: Response Data
    API-->>U: HTTP Response (JSON)
```

## 📦 Project Structure

```mermaid
graph TD
    A[📦 texttomql/] --> B[📁 src/]
    A --> C[📄 main.py - CLI Interface]
    A --> D[📄 api_server.py - FastAPI Server]
    A --> E[📁 demo/]
    A --> F[📁 tests/]
    A --> G[📄 requirements.txt]
    A --> H[📁 docs/]
    
    B --> B1[🔧 core/]
    B --> B2[🗄️ database/]
    B --> B3[🤖 agents/ - DEPRECATED]
    B --> B4[🛠️ tools/]
    
    B1 --> B1A[⚙️ config.py]
    B1 --> B1B[❌ exceptions.py]
    B1 --> B1C[📝 logger.py]
    B1 --> B1D[⚡ redis_cache.py]
    B1 --> B1E[🔧 simple_text_to_mql.py - Main Processor]
    B1 --> B1F[🧠 query_engine.py - Refactored Query Processing]
    
    B2 --> B2A[🔍 schema_discovery.py]
    B2 --> B2B[🔧 mongodb_tools.py]
    
    B4 --> B4A[📊 demo_data_generator.py]
    B4 --> B4B[📊 bank_failures_importer.py]
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style B1 fill:#e8f5e8
    style B2 fill:#fff3e0
    style B3 fill:#ffebee
    style B4 fill:#e0f2f1
```

### Core Components

1. **SimpleTextToMQL** (`simple_text_to_mql.py`): Main processor replacing complex agent architecture
2. **SimpleQueryEngine** (`query_engine.py`): **Refactored** query processing with modular methods and improved error handling
3. **Schema Discovery** (`schema_discovery.py`): Dynamically analyzes MongoDB collections
4. **FastAPI Server** (`api_server.py`): REST API endpoints for web integration
5. **Configuration** (`config.py`): Centralized configuration management
6. **Redis Cache** (`redis_cache.py`): High-performance schema caching

## 🚀 API Architecture

### REST Endpoints

| Endpoint | Method | Purpose | Response |
|----------|--------|---------|----------|
| `/query` | POST | Natural language → Results | JSON with results or natural language |
| `/generate-mql` | POST | Natural language → MQL only | MQL query without execution |
| `/health` | GET | System health check | Connection status |
| `/database-info` | GET | Database information | Collections and stats |

### Deployment Options

```mermaid
graph TD
    A[User Requests] --> B{Interface Type}
    
    B -->|CLI| C[main.py]
    B -->|Web API| D[api_server.py]
    B -->|Demo/Test| E[demo/test_queries.py]
    
    C --> F[SimpleTextToMQL]
    D --> F
    E --> F
    
    F --> G[SimpleQueryEngine]
    G --> H[Schema Discovery + Redis Cache]
    G --> I[MongoDB Execution]
    
    style D fill:#e3f2fd
    style F fill:#e8f5e8
    style G fill:#fff3e0
```

## 🔍 Simplified 5-Step Text-to-MQL Workflow

```mermaid
graph LR
    A[1️⃣ Input Processing] --> B[2️⃣ Schema Discovery]
    B --> C[3️⃣ Query Generation]
    C --> D[4️⃣ Query Execution]
    D --> E[5️⃣ Response Formatting]
    
    A --> A1[📥 API Request<br/>📝 Parse Input<br/>🔍 Validate Query]
    B --> B1[🔬 Load Schema<br/>📊 Cache Check<br/>🏷️ Field Analysis]
    C --> C1[🧠 LLM Processing<br/>🔗 Map Fields<br/>⚙️ Build MQL]
    D --> D1[✅ Safety Check<br/>⚡ Execute Query<br/>📊 Format Results]
    E --> E1[💬 Natural Response<br/>📋 JSON Output<br/>📈 Add Metadata]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
```

## 🔧 Query Engine Refactoring

The **SimpleQueryEngine** has been refactored to improve maintainability, debugging, and performance:

### Modular Architecture
```python
class SimpleQueryEngine:
    # Core processing methods
    def process_query(self, query: str, collection_name: str = None) -> QueryResult
    
    # Query execution pipeline
    def _execute_query_pipeline(self, query: str, collection_name: str = None) -> QueryResult
    def _build_query_context(self, query: str, collection_name: str = None) -> QueryContext
    def _generate_mql_query(self, context: QueryContext) -> str
    def _execute_mql_query(self, mql_query: str, collection_name: str) -> List[Dict]
    def _format_query_results(self, results: List[Dict], context: QueryContext) -> QueryResult
    
    # Response building
    def _build_json_response(self, results: List[Dict], context: QueryContext) -> Dict
    def _build_natural_response(self, results: List[Dict], context: QueryContext) -> str
    
    # Utility methods
    def _get_results_summary(self, results: List[Dict], query: str) -> str
    def _parse_mongodb_query(self, mql_query: str) -> Dict
```

### Key Improvements
- **Modular Methods**: Separated concerns for better maintainability
- **Enhanced Logging**: Detailed logging at each processing step
- **Consistent Error Handling**: Standardized exception handling patterns
- **Type Annotations**: Complete type hints for better IDE support
- **Configuration Constants**: Centralized configuration values
- **Performance Optimization**: Skip natural language generation for JSON requests

## 🔬 Schema Discovery Deep Dive

The system automatically analyzes your MongoDB collections to understand:

```mermaid
mindmap
  root((🔍 Schema Discovery))
    📝 Field Analysis
      🏷️ Data Types
      📊 Type Consistency
      🔢 Numeric Ranges
      📅 Date Patterns
    🏗️ Structure Analysis
      🌳 Nested Objects
      📋 Array Fields
      🔗 Relationships
      📏 Document Size
    📊 Statistics
      📈 Document Count
      💾 Collection Size
      🏃 Query Performance
      📇 Index Information
    🎯 Sample Values
      💡 Example Data
      🔍 Pattern Detection
      ✨ Value Distribution
      🎨 Format Recognition
```

## ⚡ Redis Cache Architecture

```mermaid
graph TD
    A[🔍 Schema Request] --> B{🔄 Cache Check}
    B -->|Hit| C[📊 Return Cached Schema<br/>⚡ ~1ms]
    B -->|Miss| D[🗄️ MongoDB Sampling<br/>🕐 ~2-5s]
    D --> E[🔬 Field Analysis]
    E --> F[💾 Store in Redis<br/>TTL: 1 hour]
    F --> G[📊 Return Schema]
    
    H[🧹 Cache Management] --> I[❌ Invalidate Specific<br/>Collections]
    H --> J[🗑️ Clear All Cache<br/>Pattern Matching]
    H --> K[📈 Cache Statistics<br/>Hit/Miss Ratios]
    
    style C fill:#51cf66
    style D fill:#ffd43b
    style F fill:#74c0fc
```

### Cache Performance Benefits

| Operation | Without Redis | With Redis Cache | Performance Gain |
|-----------|---------------|------------------|------------------|
| Schema Discovery | ~2-5 seconds | ~1ms | **100x-1000x faster** |
| Repeat Queries | ~2-5s each time | Instant from cache | **Real-time response** |
| Complex Schemas | ~10-15 seconds | ~1ms | **Up to 3000x faster** |

## 📈 Performance Monitoring

Key performance metrics tracked by the system:

| Metric | Target Performance | Monitoring Method |
|--------|-------------------|-------------------|
| **Schema Discovery** | ~1ms (cached), ~2-5s (first time) | Performance timing logs |
| **Query Generation** | ~1-3 seconds | LLM response timing |
| **Query Execution** | ~100ms-2s | MongoDB operation logs |
| **Cache Hit Rate** | 85-95% | Redis statistics |
| **Query Success Rate** | >95% | Error rate tracking |
| **API Response Time** | <3 seconds total | FastAPI middleware |

## 🔄 Error Handling Strategy

The system implements comprehensive error handling with **improved patterns**:

### Error Hierarchy
```python
class TextToMQLError(Exception): pass
class ConfigurationError(TextToMQLError): pass
class DatabaseConnectionError(TextToMQLError): pass
class QueryProcessingError(TextToMQLError): pass
class SchemaDiscoveryError(TextToMQLError): pass
class LLMIntegrationError(TextToMQLError): pass
```

### Error Handling Patterns
- **Connection Errors**: Retry logic with exponential backoff
- **Validation Errors**: Clear user feedback and query suggestions
- **Execution Errors**: Graceful degradation with partial results
- **API Errors**: Fallback responses and rate limit handling
- **Cache Errors**: Direct database access fallback
- **LLM Errors**: Detailed error context and recovery suggestions

### Enhanced Logging
```python
# Detailed error logging with context
logger.error(f"Query processing failed for '{query}': {error}", 
             extra={"query": query, "collection": collection_name, "error_type": type(error).__name__})
```

## 🛡️ Security Architecture

The system implements multiple security layers:

1. **Input Validation** - Sanitize and validate user queries
2. **Authentication** - Environment-based API key management
3. **Authorization** - Database access controls
4. **Query Safety** - Prevent dangerous operations
5. **Resource Limits** - Timeout and result size constraints
6. **Output Sanitization** - Clean response data
7. **CORS Configuration** - Configurable for production deployment

## 🚀 Recent Improvements

### Query Engine Refactoring (Latest)
- **Modular Architecture**: Separated query processing into focused methods
- **Enhanced Logging**: Detailed logging at each processing step
- **Type Safety**: Complete type annotations throughout
- **Performance Optimization**: Skip unnecessary LLM calls for JSON requests
- **Error Handling**: Standardized exception patterns with context
- **Configuration**: Centralized constants and settings

### Performance Optimizations
- **Cost Reduction**: 50% fewer LLM calls for JSON requests
- **Response Quality**: Enhanced results summary with up to 50 sample records
- **Caching**: Improved Redis cache hit rates
- **Error Recovery**: Better fallback mechanisms

This simplified architecture provides enterprise-grade reliability and performance while removing the complexity of conversational agents and multi-turn workflows. The system now focuses on single-turn query processing with excellent caching and API-first design.

## 📊 Detailed Query Execution Analysis

For a comprehensive step-by-step analysis of how a specific query flows through the simplified system, see the **[Data Flow Analysis](DATA_FLOW_ANALYSIS.md)** document. 

This document provides:
- **API request flow**: Complete trace through FastAPI endpoints
- **Query processing**: SimpleTextToMQL and SimpleQueryEngine workflow
- **Performance metrics**: Actual timing and success rates
- **Caching behavior**: Redis cache hits and misses
- **Error handling flows**: Fallback mechanisms and recovery strategies

The data flow analysis demonstrates the practical implementation of the architectural patterns described in this document. 