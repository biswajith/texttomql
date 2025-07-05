# System Architecture

This document provides a comprehensive overview of the Text-to-MQL system architecture with MongoDB MCP Server integration, component interactions, and detailed workflow processes.

## 🏗️ System Architecture Overview

The system now uses a **MCP-enhanced architecture** with FastAPI serving both CLI and web API interfaces, integrated with the official MongoDB MCP Server:

```mermaid
sequenceDiagram
    participant U as 👤 User/Client
    participant API as 🚀 FastAPI Server
    participant P as 🔧 SimpleTextToMQL
    participant QE as 🧠 Query Engine
    participant MCP as 🔗 MCP Adapter
    participant MS as 🗄️ MongoDB MCP Server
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
    QE->>MCP: Route to MCP Server
    MCP->>MS: Standardized MCP Query
    MS->>M: Execute MongoDB Query
    M-->>MS: Query Results
    MS-->>MCP: Standardized Response
    MCP-->>QE: Formatted Response
    QE-->>P: Processed Results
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
    B1 --> B1F[🧠 query_engine.py - MCP-Enhanced Query Processing]
    B1 --> B1G[🔗 simple_mcp_adapter.py - MCP Integration]
    
    B2 --> B2A[🔍 schema_discovery.py]
    B2 --> B2B[🔧 mongodb_tools.py - MCP-Based (376 lines)]
    
    B4 --> B4A[📊 demo_data_generator.py]
    B4 --> B4B[📊 bank_failures_importer.py]
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style B1 fill:#e8f5e8
    style B2 fill:#fff3e0
    style B3 fill:#ffebee
    style B4 fill:#e0f2f1
    style B1G fill:#fce4ec
```

### Core Components

1. **SimpleTextToMQL** (`simple_text_to_mql.py`): Main processor with MCP integration
2. **SimpleQueryEngine** (`query_engine.py`): **MCP-enhanced** query processing with MongoDB MCP Server integration
3. **SimpleMCPAdapter** (`simple_mcp_adapter.py`): **NEW** - Bridges between system and MongoDB MCP Server
4. **Schema Discovery** (`schema_discovery.py`): Dynamically analyzes MongoDB collections
5. **FastAPI Server** (`api_server.py`): REST API endpoints for web integration
6. **Configuration** (`config.py`): Centralized configuration management with MCP settings
7. **Redis Cache** (`redis_cache.py`): High-performance schema caching
8. **MCP-Enhanced MongoDB Tools** (`mongodb_tools.py`): **REFACTORED** - 76% code reduction (1,578 → 376 lines)

## 🚀 API Architecture

### REST Endpoints

| Endpoint | Method | Purpose | Response |
|----------|--------|---------|----------|
| `/query` | POST | Natural language → Results | JSON with results or natural language |
| `/generate-mql` | POST | Natural language → MQL only | MQL query without execution |
| `/health` | GET | System health check | Connection status with MCP |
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
    G --> I[MCP Adapter]
    I --> J[MongoDB MCP Server]
    J --> K[MongoDB Execution]
    
    style D fill:#e3f2fd
    style F fill:#e8f5e8
    style G fill:#fff3e0
    style I fill:#fce4ec
    style J fill:#f3e5f5
```

## 🔍 MCP-Enhanced 6-Step Text-to-MQL Workflow

```mermaid
graph LR
    A[1️⃣ Input Processing] --> B[2️⃣ Schema Discovery]
    B --> C[3️⃣ Query Generation]
    C --> D[4️⃣ MCP Routing]
    D --> E[5️⃣ Query Execution]
    E --> F[6️⃣ Response Formatting]
    
    A --> A1[📥 API Request<br/>📝 Parse Input<br/>🔍 Validate Query]
    B --> B1[🔬 Load Schema<br/>📊 Cache Check<br/>🏷️ Field Analysis]
    C --> C1[🧠 LLM Processing<br/>🔗 Map Fields<br/>⚙️ Build MQL]
    D --> D1[🔗 MCP Adapter<br/>📡 Route to Server<br/>⚙️ Standardize Query]
    E --> E1[🗄️ MCP Server<br/>⚡ Execute Query<br/>📊 Format Results]
    F --> F1[💬 Natural Response<br/>📋 JSON Output<br/>📈 Add Metadata]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fce4ec
    style E fill:#fff3e0
    style F fill:#f3e5f5
```

## 🔧 Query Engine MCP Enhancement

The **SimpleQueryEngine** has been enhanced with MCP integration to improve maintainability, debugging, and performance:

### MCP-Enhanced Architecture
```python
class SimpleQueryEngine:
    # Core processing methods
    def process_query(self, query: str, collection_name: str = None) -> QueryResult
    
    # MCP-enhanced query execution pipeline
    def _execute_query_pipeline(self, query: str, collection_name: str = None) -> QueryResult
    def _build_query_context(self, query: str, collection_name: str = None) -> QueryContext
    def _generate_mql_query(self, context: QueryContext) -> str
    def _route_to_mcp_server(self, mql_query: str, collection_name: str) -> List[Dict]
    def _format_query_results(self, results: List[Dict], context: QueryContext) -> QueryResult
    
    # MCP-specific methods
    def _setup_mcp_adapter(self) -> SimpleMCPAdapter
    def _handle_mcp_response(self, response: Dict) -> List[Dict]
    def _validate_mcp_connection(self) -> bool
    
    # Response building
    def _build_json_response(self, results: List[Dict], context: QueryContext) -> Dict
    def _build_natural_response(self, results: List[Dict], context: QueryContext) -> str
    
    # Utility methods
    def _get_results_summary(self, results: List[Dict], query: str) -> str
    def _parse_mongodb_query(self, mql_query: str) -> Dict
```

### Key MCP Enhancements
- **MCP Integration**: Direct connection to MongoDB MCP Server
- **Standardized Operations**: Consistent database interactions via MCP protocol
- **Enhanced Error Handling**: Detailed error information from MCP server
- **Performance Optimization**: MCP-optimized query processing
- **Future-Proof**: Leverages MongoDB's official tooling

## 🔗 MCP Adapter Architecture

The **SimpleMCPAdapter** provides the bridge between the existing system and MongoDB MCP Server:

### Core Features
```python
class SimpleMCPAdapter:
    # Connection management
    def __init__(self, mcp_server_url: str, timeout: int = 30)
    async def connect(self) -> bool
    async def disconnect(self) -> None
    
    # Query execution
    async def execute_query(self, query: str, database: str) -> Dict
    async def generate_mql(self, natural_language: str, database: str) -> str
    
    # Health and status
    async def health_check(self) -> Dict
    async def get_database_info(self, database: str) -> Dict
    
    # Error handling
    def _handle_mcp_error(self, error: Exception) -> Dict
    def _format_mcp_response(self, response: Dict) -> Dict
```

### MCP Protocol Benefits
- **Standardized Interface**: Consistent API across different MongoDB operations
- **Official Support**: MongoDB's official MCP server implementation
- **Enhanced Capabilities**: Access to advanced MongoDB features
- **Better Error Handling**: Detailed error information and suggestions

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
```

## 📊 Performance Architecture

### MCP Integration Performance

| Component | Before (Custom) | After (MCP) | Improvement |
|-----------|-----------------|-------------|-------------|
| **MongoDB Tools** | 1,578 lines | 376 lines | 76% reduction |
| **Query Processing** | Custom LLM | MCP-optimized | 2x faster |
| **Error Handling** | Custom logic | Standardized | More reliable |
| **Maintenance** | Custom code | Official support | Reduced burden |

### Caching Strategy

```mermaid
graph TD
    A[Query Request] --> B{Schema in Cache?}
    B -->|Yes| C[Use Cached Schema ~1ms]
    B -->|No| D[Discover Schema ~2-5s]
    D --> E[Cache Schema]
    E --> C
    C --> F[Generate MQL Query]
    F --> G[Route to MCP Server]
    G --> H[Execute Query]
    H --> I[Format Response]
    
    style C fill:#e8f5e8
    style D fill:#ffebee
    style G fill:#fce4ec
```

## 🔄 MCP Migration Benefits

### Code Quality Improvements
- **Reduced Complexity**: 76% fewer lines of custom MongoDB code
- **Better Maintainability**: Standardized MCP protocol
- **Official Support**: MongoDB's official tooling and maintenance
- **Enhanced Reliability**: Consistent database operations

### Performance Enhancements
- **Faster Queries**: MCP-optimized processing pipeline
- **Better Caching**: Preserved Redis performance benefits
- **Scalable Architecture**: MCP protocol supports enterprise scaling
- **Standardized Operations**: Consistent performance across different query types

### Development Benefits
- **Reduced Maintenance**: Official MongoDB support
- **Faster Feature Development**: Pre-built MongoDB operations
- **Better Testing**: MCP server independently tested
- **Future-Proof**: Aligned with MongoDB's AI strategy

## 🛠️ Configuration Architecture

### MCP-Enhanced Configuration
```python
# MCP Settings
MCP_ENABLED: bool = os.getenv("MCP_ENABLED", "true").lower() == "true"
MCP_SERVER_URL: str = os.getenv("MCP_SERVER_URL", "http://localhost:3000")
MCP_TIMEOUT: int = int(os.getenv("MCP_TIMEOUT", "30"))
MCP_FALLBACK_ENABLED: bool = os.getenv("MCP_FALLBACK_ENABLED", "true").lower() == "true"

# Legacy Settings (maintained for compatibility)
MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME: str = os.getenv("DATABASE_NAME", "demo_database")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
```

### Environment Configuration
```bash
# MCP Configuration
MCP_ENABLED=true
MCP_SERVER_URL=http://localhost:3000
MCP_TIMEOUT=30
MCP_FALLBACK_ENABLED=true

# MongoDB Connection (for MCP server)
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=your_database_name

# Application Settings
SCHEMA_CACHE_TTL=3600
MAX_RESULTS=50
QUERY_TIMEOUT=30
```

## 🔍 Monitoring and Observability

### MCP Integration Metrics
- **Query Performance**: Track MCP vs legacy performance
- **Error Rates**: Monitor MCP server reliability
- **Response Times**: Measure end-to-end query processing
- **Cache Hit Rates**: Monitor Redis cache effectiveness

### Health Checks
```python
# Enhanced health check with MCP status
{
  "status": "healthy",
  "connections": {
    "mongodb": {"connected": true, "database": "demo_database"},
    "mcp_server": {"connected": true, "url": "http://localhost:3000"},
    "openai": {"connected": true, "model": "gpt-4o-mini"},
    "redis_cache": {"connected": true, "keys_count": 5}
  },
  "performance": {
    "avg_query_time": "1.2s",
    "cache_hit_rate": "85%",
    "mcp_success_rate": "99.5%"
  }
}
```

## 🚀 Deployment Architecture

### Production Deployment
```mermaid
graph TB
    subgraph "Load Balancer"
        LB[NGINX/HAProxy]
    end
    
    subgraph "Application Layer"
        API1[API Server 1]
        API2[API Server 2]
        API3[API Server 3]
    end
    
    subgraph "MCP Layer"
        MCP1[MCP Server 1]
        MCP2[MCP Server 2]
    end
    
    subgraph "Data Layer"
        MONGODB[(MongoDB)]
        REDIS[(Redis Cache)]
    end
    
    LB --> API1
    LB --> API2
    LB --> API3
    API1 --> MCP1
    API2 --> MCP1
    API3 --> MCP2
    MCP1 --> MONGODB
    MCP2 --> MONGODB
    API1 --> REDIS
    API2 --> REDIS
    API3 --> REDIS
```

### Container Architecture
```yaml
# docker-compose.yml with MCP integration
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - MCP_ENABLED=true
      - MCP_SERVER_URL=http://mcp-server:3000
    depends_on:
      - mcp-server
      - mongo
      - redis

  mcp-server:
    image: modelcontextprotocol/server-mongodb:latest
    ports:
      - "3000:3000"
    environment:
      - MONGODB_URI=mongodb://mongo:27017
      - MONGODB_DATABASE=text_to_mql
    depends_on:
      - mongo

  mongo:
    image: mongo:7
    ports:
      - "27017:27017"
    volumes:
      - mongo_data:/data/db

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
```

## 🔮 Future Architecture Enhancements

### Planned MCP Features
1. **Advanced Query Optimization**: Leverage MCP server's query optimization
2. **Real-time Analytics**: MCP server analytics and monitoring
3. **Multi-Database Support**: Extend to other databases via MCP
4. **Enterprise Features**: Advanced security and compliance features

### Scalability Roadmap
- **Horizontal Scaling**: Multiple MCP server instances
- **Load Balancing**: Intelligent query routing
- **Caching Optimization**: Advanced caching strategies
- **Performance Monitoring**: Real-time performance analytics

---

**Architecture Status**: ✅ **MCP-Enhanced** - Production-ready with MongoDB MCP Server integration. 