# System Architecture

This document provides a comprehensive overview of the Text-to-MQL system architecture, component interactions, and detailed workflow processes.

## 🏗️ High-Level Architecture

```mermaid
graph TD
    A[👤 User Query] --> B[🔍 Schema Discovery]
    B --> C[🧠 Query Generation]
    C --> D[✅ Validation]
    D --> E[⚡ Execution]
    E --> F[📄 Response]
    
    B --> G[(📊 Schema Cache)]
    D --> H[🛡️ Safety Checks]
    E --> I[(🗄️ MongoDB)]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
    style F fill:#e0f2f1
```

## 🔄 Component Interaction Flow

```mermaid
sequenceDiagram
    participant U as 👤 User
    participant A as 🤖 Agent
    participant S as 🔍 Schema Discovery
    participant Q as 🧠 Query Generator
    participant V as ✅ Validator
    participant M as 🗄️ MongoDB
    
    U->>A: Natural Language Query
    A->>S: Analyze Collections
    S->>M: Sample Documents
    M-->>S: Schema Information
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
    G --> G5[🏗️ ARCHITECTURE.md]
    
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

## 📊 Detailed Process Flow

```mermaid
flowchart TD
    Start([🚀 User Query]) --> Parse{🔍 Parse Intent}
    Parse --> Discover[📋 Discover Collections]
    Discover --> Schema[🔬 Analyze Schema]
    Schema --> Cache{📊 Cache Hit?}
    Cache -->|Yes| Generate[🧠 Generate Query]
    Cache -->|No| Sample[📝 Sample Documents]
    Sample --> Analyze[🏷️ Analyze Types]
    Analyze --> Store[💾 Cache Schema]
    Store --> Generate
    Generate --> Validate[✅ Validate Query]
    Validate --> Safe{🛡️ Safe to Execute?}
    Safe -->|Yes| Execute[⚡ Execute Query]
    Safe -->|No| Error[❌ Safety Error]
    Execute --> Format[📊 Format Results]
    Format --> Response[💬 Natural Language Response]
    Response --> End([✨ Complete])
    Error --> End
    
    style Start fill:#e3f2fd
    style End fill:#e0f2f1
    style Error fill:#ffebee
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

```mermaid
graph TD
    A[🔍 Schema Discovery] --> B{📊 Redis Cache}
    B -->|Cache Hit| C[⚡ Instant Response<br/>~0.001s]
    B -->|Cache Miss| D[🗄️ MongoDB Analysis<br/>~2-5s]
    D --> E[💾 Store in Cache]
    E --> F[📊 Future Requests<br/>⚡ Instant]
    
    G[📈 Performance Gains] --> H[🏃 100x-1000x Faster<br/>Schema Lookups]
    G --> I[💰 Reduced MongoDB Load<br/>Lower Costs]
    G --> J[⚡ Better User Experience<br/>Real-time Responses]
    
    style B fill:#ff6b6b
    style C fill:#51cf66
    style F fill:#51cf66
```

## 🤖 Agent Architecture Patterns

### ReAct Agent Pattern
```mermaid
graph TD
    A[User Input] --> B[Reasoning]
    B --> C[Action Selection]
    C --> D[Tool Execution]
    D --> E[Observation]
    E --> F{Goal Achieved?}
    F -->|No| B
    F -->|Yes| G[Final Response]
```

### Structured Workflow Pattern
```mermaid
graph TD
    A[User Input] --> B[Intent Classification]
    B --> C[Parameter Extraction]
    C --> D[Workflow Selection]
    D --> E[Sequential Tool Execution]
    E --> F[Result Aggregation]
    F --> G[Response Generation]
```

## 🛠️ Tool Architecture

```mermaid
graph TD
    A[MongoDB Tools] --> B[Collection Tools]
    A --> C[Schema Tools]
    A --> D[Query Tools]
    A --> E[Validation Tools]
    
    B --> B1[list_collections]
    B --> B2[collection_info]
    
    C --> C1[analyze_schema]
    C --> C2[field_analysis]
    
    D --> D1[generate_query]
    D --> D2[execute_query]
    
    E --> E1[validate_syntax]
    E --> E2[safety_check]
```

## 🔗 Data Flow Architecture

```mermaid
graph LR
    A[User Query] --> B[Agent Router]
    B --> C[Tool Selector]
    C --> D[Schema Discovery]
    D --> E[Redis Cache]
    E --> F[Query Generator]
    F --> G[Query Validator]
    G --> H[MongoDB Executor]
    H --> I[Result Formatter]
    I --> J[Response Generator]
    J --> K[User Response]
    
    subgraph "Caching Layer"
        E
    end
    
    subgraph "Database Layer"
        H
    end
    
    subgraph "AI Layer"
        B
        F
        J
    end
```

## 🛡️ Security Architecture

```mermaid
graph TD
    A[User Input] --> B[Input Validation]
    B --> C[Authentication Check]
    C --> D[Authorization Validation]
    D --> E[Query Safety Check]
    E --> F[Resource Limits]
    F --> G[Execution]
    G --> H[Output Sanitization]
    H --> I[Response]
    
    style B fill:#ffeb3b
    style C fill:#ff9800
    style D fill:#f44336
    style E fill:#e91e63
    style F fill:#9c27b0
    style H fill:#3f51b5
```

## 📈 Performance Monitoring

```mermaid
graph TD
    A[Performance Metrics] --> B[Response Time]
    A --> C[Cache Hit Rate]
    A --> D[Query Success Rate]
    A --> E[Resource Usage]
    
    B --> B1[Schema Discovery: ~2-5s first, ~1ms cached]
    B --> B2[Query Generation: ~1-3s]
    B --> B3[Query Execution: ~100ms-2s]
    
    C --> C1[Cache Hits: 85-95%]
    C --> C2[Cache Misses: 5-15%]
    
    D --> D1[Successful Queries: >95%]
    D --> D2[Failed Queries: <5%]
    
    E --> E1[Memory Usage: Redis + Python]
    E --> E2[CPU Usage: LLM Processing]
    E --> E3[Network I/O: MongoDB + OpenAI]
```

## 🔄 Error Handling Flow

```mermaid
graph TD
    A[Error Occurs] --> B{Error Type}
    B -->|Connection| C[MongoDB Connection Error]
    B -->|Validation| D[Query Validation Error]
    B -->|Execution| E[Query Execution Error]
    B -->|API| F[OpenAI API Error]
    B -->|Cache| G[Redis Cache Error]
    
    C --> H[Retry Logic]
    D --> I[User Feedback]
    E --> J[Graceful Degradation]
    F --> K[Fallback Response]
    G --> L[Direct DB Access]
    
    H --> M[Success/Failure]
    I --> M
    J --> M
    K --> M
    L --> M
```

This architecture document provides the foundation for understanding how all components work together to deliver a robust, high-performance text-to-MQL system that follows MongoDB's official patterns while providing enterprise-grade reliability and performance. 