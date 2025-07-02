# Text-to-MQL Implementation

🚀 **Following [MongoDB's Official Text-to-MQL Patterns](https://www.mongodb.com/company/blog/technical/natural-language-agents-mongodb-text-mql-langchain)**

This implementation provides a comprehensive, schema-agnostic approach following MongoDB's exact official guidelines for converting natural language queries into MongoDB Query Language (MQL) using LangChain agents and OpenAI's language models.

## 🎯 Official MongoDB Alignment

This implementation follows the **exact patterns** from MongoDB's official blog post:

```mermaid
graph TD
    A[🎯 MongoDB Official Patterns] --> B[📋 Text-to-MQL Workflow]
    A --> C[🏗️ Agent Architecture]
    A --> D[🔗 LangChain Integration]
    A --> E[💾 Conversational Memory]
    A --> F[🌐 Schema-Agnostic Design]
    
    B --> B1[✅ 1. Discovery<br/>✅ 2. Schema Understanding<br/>✅ 3. Query Generation<br/>✅ 4. Validation<br/>✅ 5. Execution]
    
    C --> C1[✅ ReAct Pattern<br/>✅ Structured Workflow<br/>✅ Tool Integration<br/>✅ Error Handling]
    
    D --> D1[✅ langchain-mongodb<br/>✅ Official MongoDB Toolkit<br/>✅ LangGraph Support<br/>✅ Tool Calling Agents]
    
    E --> E1[✅ MongoDB Checkpointing<br/>✅ Persistent Context<br/>✅ Conversation History<br/>✅ Session Management]
    
    F --> F1[✅ Any Database Structure<br/>✅ Dynamic Schema Discovery<br/>✅ Adaptive Query Generation<br/>✅ No Hardcoded Schemas]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
    style F fill:#e0f2f1
```

### Compliance Checklist
✅ **Text-to-MQL Workflow**: Discovery → Schema Understanding → Query Generation → Validation → Execution  
✅ **Agent Architecture Patterns**: Both ReAct (flexible) and Structured (predictable) workflows  
✅ **LangChain Integration**: Uses `langchain-mongodb` and official MongoDB toolkit when available  
✅ **Conversational Memory**: MongoDB checkpointing for persistent conversation context  
✅ **Schema-Agnostic Design**: Works with ANY database, not just specific examples like MFlix

## ✨ Features

- **🔧 Schema-Agnostic Design**: Automatically discovers and adapts to any MongoDB database structure
- **🤖 Intelligent Agent**: Uses LangChain agents with MongoDB-specific tools  
- **📊 Dynamic Schema Analysis**: Analyzes collections in real-time to understand data structures
- **🛡️ Safe Query Execution**: Built-in validation and safety limits
- **🎯 Demo Ready**: Includes mock data generation and comprehensive testing
- **📈 Extensible Architecture**: Easy to add new capabilities and query types

## 🏗️ Architecture

The implementation follows a modular architecture with these key components:

### System Architecture Overview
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

### Component Interaction Flow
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

### Core Components

1. **Schema Discovery** (`schema_discovery.py`): Dynamically analyzes MongoDB collections
2. **MongoDB Tools** (`mongodb_tools.py`): LangChain tools for database operations
3. **Text-to-MQL Agent** (`text_to_mql_agent.py`): Main agent orchestrating the workflow
4. **Configuration** (`config.py`): Centralized configuration management

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- MongoDB instance (local or cloud)
- OpenAI API key

### Installation

1. **Clone and install dependencies:**
```bash
git clone <repository-url>
cd texttomql

# Install core dependencies
pip install -r requirements.txt

# Optional: Install MongoDB's official LangChain extensions for full feature support
pip install langchain-mongodb langgraph langgraph-checkpoint-mongodb
```

2. **Set up environment variables:**
```bash
# Copy and edit the environment configuration
cp .env.example .env

# Edit .env with your credentials:
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/
DATABASE_NAME=your_database_name
OPENAI_API_KEY=sk-your-openai-api-key-here
```

3. **Generate demo data (optional):**
```bash
python demo_data_generator.py
```

4. **Run the demo:**
```bash
python demo.py
```

### Basic Usage

```python
from text_to_mql_agent import create_text_to_mql_agent

# Create agent
agent = create_text_to_mql_agent(
    mongodb_uri="mongodb://localhost:27017/",
    database_name="your_database",
    openai_api_key="your-api-key"
)

# Query in natural language
result = agent.query("Find all users in the Engineering department")

print(result["response"])
```

## 🧪 Testing

The implementation includes comprehensive mock tests to validate functionality:

### Run Mock Tests
```bash
python test_mock_scenarios.py
```

### Test Coverage

- ✅ Schema discovery and analysis
- ✅ Query generation from natural language
- ✅ Query validation against schema
- ✅ Tool creation and integration
- ✅ Agent initialization and workflow
- ✅ Error handling scenarios

## 📊 Example Queries

The system can handle various types of natural language queries:

```mermaid
graph TD
    A[💬 Natural Language Queries] --> B[🔍 Discovery Queries]
    A --> C[📊 Schema Analysis]
    A --> D[🔎 Simple Queries]
    A --> E[📈 Aggregations]
    A --> F[🧩 Complex Queries]
    
    B --> B1["What collections are available?<br/>List all tables in database<br/>Show me available data<br/>What data do we have?"]
    
    C --> C1["Structure of users collection<br/>Fields in orders table<br/>Data types in products<br/>Show me the schema"]
    
    D --> D1["Find users in Engineering<br/>Orders from last month<br/>Products over $100<br/>Active customers only"]
    
    E --> E1["Count users by department<br/>Average salary by team<br/>Top 10 products by sales<br/>Monthly revenue totals"]
    
    F --> F1["Users joined 2023 in Sales<br/>High-value orders last quarter<br/>Out-of-stock Electronics<br/>Multi-condition filters"]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
    style F fill:#e0f2f1
```

### Query Categories with Examples

#### 🔍 Collection Discovery
```
"What collections are available in this database?"
"List all tables in the database"
"Show me what data we have"
"What are the available collections?"
```

#### 📊 Schema Analysis  
```
"Show me the structure of the users collection"
"What fields does the orders table have?"
"Analyze the schema of products collection"
"What data types are in the customers table?"
```

#### 🔎 Simple Queries
```
"Find all users in the Engineering department"
"Show me orders from the last month"
"List products with price greater than 100"
"Get all active customers"
```

#### 📈 Aggregations
```
"Count users by department"
"What's the average salary by department?"
"Show top 10 products by sales"
"Calculate monthly revenue totals"
```

#### 🧩 Complex Queries
```
"Find users who joined in 2023 and work in Sales"
"Show me high-value orders (>$1000) from the last quarter"
"List products that are out of stock in Electronics category"
"Get customers with more than 5 orders in the last year"
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MONGODB_URI` | MongoDB connection string | `mongodb://localhost:27017/` |
| `DATABASE_NAME` | Target database name | `demo_database` |
| `OPENAI_API_KEY` | OpenAI API key | Required |
| `OPENAI_MODEL` | OpenAI model to use | `gpt-4.1-nano` |
| `SCHEMA_CACHE_TTL` | Schema cache TTL (seconds) | `3600` |
| `MAX_SAMPLE_SIZE` | Max documents to sample for schema | `100` |
| `MAX_RESULTS` | Max query results to return | `50` |

### Advanced Configuration

```python
from config import config

# Customize settings
config.MAX_SAMPLE_SIZE = 200
config.QUERY_TIMEOUT = 60
config.MAX_RESULTS = 100
config.OPENAI_MODEL = "gpt-4.1-nano"  # Uses latest GPT-4.1-nano by default
```

## 🛠️ Development

### Project Structure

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
    
    B2 --> B2A[🔍 schema_discovery.py]
    B2 --> B2B[🔧 mongodb_tools.py]
    
    B3 --> B3A[🤖 text_to_mql_agent.py]
    
    B4 --> B4A[📊 demo_data_generator.py]
    
    E --> E1[🧪 test_mock_scenarios.py]
    E --> E2[🔬 test_schema_discovery.py]
    
    G --> G1[📋 DEPLOYMENT.md]
    G --> G2[📊 PRODUCTION_STATUS.md]
    G --> G3[📝 IMPLEMENTATION_SUMMARY.md]
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style B1 fill:#e8f5e8
    style B2 fill:#fff3e0
    style B3 fill:#fce4ec
    style B4 fill:#e0f2f1
```

### Adding New Features

1. **New Query Types**: Extend `QueryGenerator` class in `mongodb_tools.py`
2. **Additional Tools**: Add new tools to `MongoDBTools.create_tools()`
3. **Schema Enhancements**: Extend `SchemaDiscoverer` for more analysis
4. **Custom Agents**: Create specialized agents in `text_to_mql_agent.py`

### Testing New Features

```python
# Add tests to test_mock_scenarios.py
class NewFeatureTests(unittest.TestCase):
    def test_new_feature(self):
        # Your test implementation
        pass
```

## 🔍 How It Works

### MongoDB's Official 5-Step Text-to-MQL Workflow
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

### Detailed Process Flow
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

### Schema Discovery Deep Dive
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

## 🚨 Safety Features

- **Query Validation**: All queries validated against schema before execution
- **Result Limits**: Configurable limits on returned documents
- **Read-Only Operations**: Focus on safe read operations (can be extended)
- **Error Handling**: Graceful handling of connection and query errors
- **Timeout Protection**: Query timeouts prevent long-running operations

## 🎯 Use Cases

```mermaid
graph TD
    A[🎯 Text-to-MQL Use Cases] --> B[📊 Business Intelligence]
    A --> C[🔍 Data Exploration]
    A --> D[⚙️ Operational Queries]
    A --> E[📈 Analytics & Reporting]
    
    B --> B1["📈 Sales trends by month<br/>🔄 Product return rates<br/>👥 Customer order patterns<br/>💰 Revenue analysis"]
    
    C --> C1["🔍 Data structure discovery<br/>📋 Collection exploration<br/>🎯 Pattern identification<br/>⚠️ Anomaly detection"]
    
    D --> D1["👤 Inactive user identification<br/>📦 Pending order tracking<br/>🐛 Error log analysis<br/>📊 System monitoring"]
    
    E --> E1["📊 KPI dashboards<br/>📈 Performance metrics<br/>🎯 Goal tracking<br/>📋 Custom reports"]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
```

### Query Examples by Category

#### 📊 Business Intelligence
- "Show me sales trends by month"
- "Which products have the highest return rates?"
- "Find customers with the most orders"
- "What's our revenue growth compared to last quarter?"

#### 🔍 Data Exploration
- "What data do we have about user preferences?"
- "Show me the structure of our product catalog"
- "Find anomalies in our transaction data"
- "What are the most common field patterns?"

#### ⚙️ Operational Queries
- "List users who haven't logged in for 30 days"
- "Find orders that are pending for more than a week"
- "Show me system errors from today"
- "Which services have the highest error rates?"

## 🔮 Future Enhancements

```mermaid
graph TD
    A[🔮 Future Roadmap] --> B[🔗 Advanced Queries]
    A --> C[⚡ Performance]
    A --> D[🖥️ User Interface]
    A --> E[📊 Visualization]
    A --> F[🤖 Intelligence]
    
    B --> B1[🔄 Multi-Collection Joins<br/>🌐 Cross-Database Queries<br/>📝 Complex Aggregations<br/>🔍 Full-Text Search]
    
    C --> C1[🏃 Query Optimization<br/>📇 Index Suggestions<br/>💾 Result Caching<br/>⚡ Performance Monitoring]
    
    D --> D1[🖥️ Web Interface<br/>🎨 Visual Query Builder<br/>📱 Mobile Support<br/>🎯 Interactive Dashboards]
    
    E --> E1[📊 Charts & Graphs<br/>📈 Real-time Updates<br/>🎨 Custom Visualizations<br/>📋 Report Generation]
    
    F --> F1[💬 NL Explanations<br/>🧠 Smart Suggestions<br/>📚 Query History<br/>🔧 Custom Functions]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
    style F fill:#e0f2f1
```

### Planned Features

#### 🔗 Advanced Query Capabilities
- **Multi-Collection Joins**: Advanced queries spanning multiple collections
- **Cross-Database Queries**: Query across different MongoDB databases
- **Complex Aggregations**: Advanced pipeline operations and custom stages
- **Full-Text Search**: Natural language search across document content

#### ⚡ Performance Optimization
- **Query Optimization**: Automatic index suggestions and query optimization
- **Result Caching**: Intelligent caching of frequent queries
- **Performance Monitoring**: Real-time query performance analytics
- **Index Management**: Automated index creation and maintenance

#### 🖥️ User Interface Enhancements
- **Visual Query Builder**: Web interface for query construction
- **Interactive Dashboards**: Real-time data exploration interfaces
- **Mobile Support**: Responsive design for mobile devices
- **Collaborative Features**: Share queries and results with team members

#### 📊 Data Visualization
- **Result Visualization**: Charts and graphs for query results
- **Custom Visualizations**: User-defined chart types and formats
- **Real-time Updates**: Live data streaming and updates
- **Report Generation**: Automated report creation and scheduling

#### 🤖 Enhanced Intelligence
- **Natural Language Explanations**: Explain query results in natural language
- **Smart Suggestions**: AI-powered query suggestions and improvements
- **Query History**: Save and reuse previous queries with version control
- **Custom Functions**: User-defined aggregation functions and operators

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality  
4. Ensure all tests pass
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
1. Check the existing issues
2. Run the mock tests to validate your setup
3. Review the configuration settings
4. Create a new issue with detailed information

## 📚 Documentation

For detailed information about deployment, implementation, and production status:

- **[Deployment Guide](docs/DEPLOYMENT.md)** - Complete production deployment instructions with Docker, security, monitoring, and maintenance procedures
- **[Production Status](docs/PRODUCTION_STATUS.md)** - Current production readiness status, test results, and deployment checklist  
- **[Implementation Summary](docs/IMPLEMENTATION_SUMMARY.md)** - Technical implementation details and MongoDB official pattern compliance
- **[Data Import Guide](docs/DATA_IMPORT.md)** - FDIC bank failures data processing, analysis, and natural language query examples

## 🙏 Acknowledgments

```mermaid
graph TD
    A[🏗️ Technology Stack] --> B[🗄️ Database Layer]
    A --> C[🤖 AI & ML Layer]
    A --> D[🔧 Framework Layer]
    A --> E[🐍 Python Ecosystem]
    
    B --> B1[🍃 MongoDB<br/>🔌 PyMongo<br/>🔍 Motor<br/>📊 MongoDB Compass]
    
    C --> C1[🧠 OpenAI GPT-4.1<br/>🤖 LangChain Agents<br/>🔗 LangGraph<br/>💾 LangSmith]
    
    D --> D1[🦜 LangChain<br/>🛠️ LangChain-MongoDB<br/>⚡ FastAPI<br/>🔧 Pydantic]
    
    E --> E1[🐍 Python 3.8+<br/>📦 pip/conda<br/>🧪 pytest<br/>📝 Type Hints]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
```

### Special Thanks To:
- **MongoDB** for the powerful document database and official text-to-MQL patterns
- **LangChain** for the comprehensive agent framework and MongoDB integration
- **OpenAI** for the advanced language models (GPT-4.1-nano)
- **PyMongo** for the robust MongoDB Python driver
- **LangGraph** for structured workflow capabilities
- **Python Community** for the amazing ecosystem of tools and libraries

---

**Ready to transform your natural language into powerful MongoDB queries!** 🚀 