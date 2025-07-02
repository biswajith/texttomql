# Text-to-MQL Implementation

🚀 **Following [MongoDB's Official Text-to-MQL Patterns](https://www.mongodb.com/company/blog/technical/natural-language-agents-mongodb-text-mql-langchain)**

This implementation provides a comprehensive, schema-agnostic approach following MongoDB's exact official guidelines for converting natural language queries into MongoDB Query Language (MQL) using LangChain agents and OpenAI's language models.

## 🎯 Official MongoDB Alignment

This implementation follows the **exact patterns** from MongoDB's official blog post:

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

```
User Query → Schema Discovery → Query Generation → Validation → Execution → Response
     ↓              ↓              ↓              ↓          ↓          ↓
Text Input → Collection Analysis → MQL Creation → Syntax Check → Database → Natural Language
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

### Collection Discovery
```
"What collections are available in this database?"
"List all tables in the database"
```

### Schema Analysis  
```
"Show me the structure of the users collection"
"What fields does the orders table have?"
```

### Simple Queries
```
"Find all users in the Engineering department"
"Show me orders from the last month"
"List products with price greater than 100"
```

### Aggregations
```
"Count users by department"
"What's the average salary by department?"
"Show top 10 products by sales"
```

### Complex Queries
```
"Find users who joined in 2023 and work in Sales"
"Show me high-value orders (>$1000) from the last quarter"
"List products that are out of stock in Electronics category"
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

```
texttomql/
├── config.py                 # Configuration management
├── schema_discovery.py       # Schema analysis and discovery
├── mongodb_tools.py          # LangChain MongoDB tools
├── text_to_mql_agent.py     # Main agent implementation
├── demo_data_generator.py   # Mock data generation
├── demo.py                  # Demo script
├── test_mock_scenarios.py   # Mock tests
├── requirements.txt         # Dependencies
└── README.md               # This file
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

### 1. Schema Discovery
The system automatically analyzes your MongoDB collections to understand:
- Field names and data types
- Nested object structures  
- Array fields and their contents
- Sample values for context
- Collection indexes and statistics

### 2. Query Generation
Using the discovered schema, the agent:
- Parses natural language queries
- Maps entities to database fields
- Generates appropriate MongoDB operators
- Constructs valid MQL queries

### 3. Validation & Execution
Before execution, queries are:
- Validated against the actual schema
- Checked for syntax correctness
- Limited by safety constraints
- Executed with proper error handling

## 🚨 Safety Features

- **Query Validation**: All queries validated against schema before execution
- **Result Limits**: Configurable limits on returned documents
- **Read-Only Operations**: Focus on safe read operations (can be extended)
- **Error Handling**: Graceful handling of connection and query errors
- **Timeout Protection**: Query timeouts prevent long-running operations

## 🎯 Use Cases

### Business Intelligence
- "Show me sales trends by month"
- "Which products have the highest return rates?"
- "Find customers with the most orders"

### Data Exploration
- "What data do we have about user preferences?"
- "Show me the structure of our product catalog"
- "Find anomalies in our transaction data"

### Operational Queries
- "List users who haven't logged in for 30 days"
- "Find orders that are pending for more than a week"
- "Show me system errors from today"

## 🔮 Future Enhancements

- **Multi-Collection Joins**: Advanced queries spanning multiple collections
- **Query Optimization**: Automatic index suggestions and query optimization
- **Visual Query Builder**: Web interface for query construction
- **Result Visualization**: Charts and graphs for query results
- **Natural Language Explanations**: Explain query results in natural language
- **Query History**: Save and reuse previous queries
- **Custom Functions**: User-defined aggregation functions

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

## 🙏 Acknowledgments

- **MongoDB** for the powerful document database
- **LangChain** for the agent framework
- **OpenAI** for the language models
- **PyMongo** for MongoDB Python driver

---

**Ready to transform your natural language into powerful MongoDB queries!** 🚀 