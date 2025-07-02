# System Architecture

This document provides a comprehensive overview of the Text-to-MQL system architecture, component interactions, and detailed workflow processes.

## 🏗️ System Architecture Overview

```mermaid
sequenceDiagram
    participant U as 👤 User
    participant A as 🤖 Agent
    participant S as 🔍 Schema Discovery
    participant R as ⚡ Redis Cache
    participant Q as 🧠 Query Generator
    participant V as ✅ Validator
    participant M as 🗄️ MongoDB
    
    U->>A: Natural Language Query
    A->>S: Analyze Collections
    S->>R: Check Schema Cache
    alt Cache Hit
        R-->>S: Cached Schema (~1ms)
    else Cache Miss
        S->>M: Sample Documents (~2-5s)
        M-->>S: Schema Information
        S->>R: Store Schema in Cache
    end
    S-->>A: Field Types & Structure
    A->>Q: Generate MQL Query
    Q-->>A: MongoDB Query
    A->>V: Validate Query
    V-->>A: Validation Result
    A->>M: Execute Query
    M-->>A: Query Results
    A-->>U: Natural Language Response
```

## 📦 Project Structure

```mermaid
graph TD
    A[📦 texttomql/] --> B[📁 src/]
    A --> C[📄 main.py]
    A --> D[📄 demo.py]
    A --> E[📁 tests/]
    A --> F[📄 requirements.txt]
    A --> G[📁 docs/]
    
    B --> B1[🔧 core/]
    B --> B2[🗄️ database/]
    B --> B3[🤖 agents/]
    B --> B4[🛠️ tools/]
    
    B1 --> B1A[⚙️ config.py]
    B1 --> B1B[❌ exceptions.py]
    B1 --> B1C[📝 logger.py]
    B1 --> B1D[⚡ redis_cache.py]
    
    B2 --> B2A[🔍 schema_discovery.py]
    B2 --> B2B[🔧 mongodb_tools.py]
    
    B3 --> B3A[🤖 text_to_mql_agent.py]
    
    B4 --> B4A[📊 demo_data_generator.py]
    B4 --> B4B[📊 bank_failures_importer.py]
    
    E --> E1[🧪 test_mock_scenarios.py]
    E --> E2[🔬 test_schema_discovery.py]
    
    G --> G1[📋 DEPLOYMENT.md]
    G --> G2[📊 PRODUCTION_STATUS.md]
    G --> G3[📝 IMPLEMENTATION_SUMMARY.md]
    G --> G4[📊 DATA_IMPORT.md]
    G --> G5[��️ ARCHITECTURE.md]
    G --> G6[🔄 DATA_FLOW_ANALYSIS.md]
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style B1 fill:#e8f5e8
    style B2 fill:#fff3e0
    style B3 fill:#fce4ec
    style B4 fill:#e0f2f1
```

### Core Components

1. **Schema Discovery** (`schema_discovery.py`): Dynamically analyzes MongoDB collections
2. **MongoDB Tools** (`mongodb_tools.py`): LangChain tools for database operations
3. **Text-to-MQL Agent** (`text_to_mql_agent.py`): Main agent orchestrating the workflow
4. **Configuration** (`config.py`): Centralized configuration management
5. **Redis Cache** (`redis_cache.py`): High-performance schema caching

## 🔍 MongoDB's Official 5-Step Text-to-MQL Workflow

```mermaid
graph LR
    A[1️⃣ Discovery] --> B[2️⃣ Schema Understanding]
    B --> C[3️⃣ Query Generation]
    C --> D[4️⃣ Validation]
    D --> E[5️⃣ Execution]
    
    A --> A1[📋 List Collections<br/>📊 Count Documents<br/>🔍 Identify Structure]
    B --> B1[🔬 Analyze Fields<br/>📝 Sample Data<br/>🏷️ Type Detection]
    C --> C1[🧠 Parse Intent<br/>🔗 Map Fields<br/>⚙️ Build MQL]
    D --> D1[✅ Syntax Check<br/>🛡️ Safety Limits<br/>📋 Schema Match]
    E --> E1[⚡ Execute Query<br/>📊 Format Results<br/>💬 Natural Response]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
```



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

## 🤖 Agent Architecture Patterns

The system implements two main agent patterns:

- **ReAct Pattern**: Reasoning → Action → Observation → Loop until complete
- **Structured Workflow**: Predefined sequence of tool executions for consistent operations

## 🛠️ Tool Architecture

The system uses specialized MongoDB tools organized by function:

| Category | Tools | Purpose |
|----------|-------|---------|
| **Collection Tools** | `list_collections`, `collection_info` | Database discovery |
| **Schema Tools** | `analyze_schema`, `field_analysis` | Structure understanding |
| **Query Tools** | `generate_query`, `execute_query` | MQL generation and execution |
| **Validation Tools** | `validate_syntax`, `safety_check` | Query safety and correctness |

## 🛡️ Security Architecture

The system implements multiple security layers:

1. **Input Validation** - Sanitize and validate user queries
2. **Authentication** - Environment-based API key management
3. **Authorization** - Database access controls
4. **Query Safety** - Prevent dangerous operations
5. **Resource Limits** - Timeout and result size constraints
6. **Output Sanitization** - Clean response data

## 📈 Performance Monitoring

Key performance metrics tracked by the system:

| Metric | Target Performance | Monitoring Method |
|--------|-------------------|-------------------|
| **Schema Discovery** | ~1ms (cached), ~2-5s (first time) | Performance timing logs |
| **Query Generation** | ~1-3 seconds | LLM response timing |
| **Query Execution** | ~100ms-2s | MongoDB operation logs |
| **Cache Hit Rate** | 85-95% | Redis statistics |
| **Query Success Rate** | >95% | Error rate tracking |

## 🔄 Error Handling Strategy

The system implements comprehensive error handling:

- **Connection Errors**: Retry logic with exponential backoff
- **Validation Errors**: Clear user feedback and query suggestions
- **Execution Errors**: Graceful degradation with partial results
- **API Errors**: Fallback responses and rate limit handling
- **Cache Errors**: Direct database access fallback

This architecture document provides the foundation for understanding how all components work together to deliver a robust, high-performance text-to-MQL system that follows MongoDB's official patterns while providing enterprise-grade reliability and performance.

## 📊 Detailed Query Execution Analysis

For a comprehensive step-by-step analysis of how a specific query flows through the system, including detailed sequence diagrams and performance metrics, see the **[Data Flow Analysis](DATA_FLOW_ANALYSIS.md)** document. 

This document provides:
- **Real-world example**: Complete trace of "Show me the last 5 bank failures"
- **Detailed sequence diagrams**: Visual representation of every step
- **Performance metrics**: Actual timing and success rates
- **Tool interaction analysis**: How the hybrid architecture works in practice
- **Error handling flows**: Fallback mechanisms and recovery strategies

The data flow analysis demonstrates the practical implementation of the architectural patterns described in this document. 