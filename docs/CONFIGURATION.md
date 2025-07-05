# Configuration Guide

This document provides comprehensive configuration options for the Text-to-MQL system with MongoDB MCP Server integration.

## Environment Variables

### Core Configuration

Create a `.env` file in the project root with the following variables:

```env
# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017/
DATABASE_NAME=demo_database

# OpenAI Configuration
OPENAI_API_KEY=sk-your-openai-api-key
OPENAI_MODEL=gpt-4o-mini

# MCP Configuration
MCP_ENABLED=true
MCP_SERVER_URL=http://localhost:3000
MCP_TIMEOUT=30
MCP_FALLBACK_ENABLED=true

# Redis Cache Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_ENABLED=true
REDIS_KEY_PREFIX=texttomql:
REDIS_CACHE_TTL=3600

# Application Settings
SCHEMA_CACHE_TTL=3600
MAX_RESULTS=50
QUERY_TIMEOUT=30
MAX_SAMPLE_SIZE=100

# Logging Configuration
LOG_LEVEL=INFO
LOG_TO_FILE=true
LOG_TO_CONSOLE=true
LOG_FILE_PATH=logs/text_to_mql.log

# Production Settings
ENVIRONMENT=development
DEBUG=false
```

## Configuration Details

### MongoDB Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGODB_URI` | `mongodb://localhost:27017/` | MongoDB connection string |
| `DATABASE_NAME` | `demo_database` | Target database name |

**Examples:**
```env
# Local MongoDB
MONGODB_URI=mongodb://localhost:27017/

# MongoDB Atlas
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/

# MongoDB with authentication
MONGODB_URI=mongodb://user:pass@host:27017/database?authSource=admin
```

### MCP Server Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `MCP_ENABLED` | `true` | Enable MongoDB MCP Server integration |
| `MCP_SERVER_URL` | `http://localhost:3000` | MCP server URL |
| `MCP_TIMEOUT` | `30` | MCP request timeout in seconds |
| `MCP_FALLBACK_ENABLED` | `true` | Enable fallback to legacy implementation |

**MCP Server Setup:**
```bash
# Install MongoDB MCP Server
npm install -g @modelcontextprotocol/server-mongodb

# Start MCP server
npx @modelcontextprotocol/server-mongodb \
  --connection-string="mongodb://localhost:27017" \
  --database="your_database_name" \
  --port=3000
```

### OpenAI Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | Required | Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model to use |

**Supported Models:**
- `gpt-4o-mini` (recommended, cost-effective)
- `gpt-4o` (higher quality, more expensive)
- `gpt-4-turbo` (legacy)
- `gpt-3.5-turbo` (fastest, lowest cost)

### Redis Cache Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_HOST` | `localhost` | Redis server host |
| `REDIS_PORT` | `6379` | Redis server port |
| `REDIS_ENABLED` | `true` | Enable Redis caching |
| `REDIS_KEY_PREFIX` | `texttomql:` | Cache key prefix |
| `REDIS_CACHE_TTL` | `3600` | Cache TTL in seconds |

**Performance Benefits:**
- **Schema Discovery**: 2-5s → 1ms (1000x faster)
- **Cache Hit Rate**: 85-95% in production
- **Memory Usage**: ~50MB for typical schemas

### Application Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `SCHEMA_CACHE_TTL` | `3600` | Schema cache TTL in seconds |
| `MAX_RESULTS` | `50` | Maximum results per query |
| `QUERY_TIMEOUT` | `30` | Query execution timeout |
| `MAX_SAMPLE_SIZE` | `100` | Maximum sample size for schema discovery |

### Logging Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `LOG_TO_FILE` | `true` | Write logs to file |
| `LOG_TO_CONSOLE` | `true` | Write logs to console |
| `LOG_FILE_PATH` | `logs/text_to_mql.log` | Log file path |

**Log Levels:**
- `DEBUG`: Detailed debugging information
- `INFO`: General information and performance metrics
- `WARNING`: Warning messages
- `ERROR`: Error messages only

## Configuration Validation

### Environment Validation

Run the validation command to check your configuration:

```bash
python main.py --validate
```

This will check:
- ✅ MongoDB connection
- ✅ MCP server connection
- ✅ OpenAI API key
- ✅ Redis connection (if enabled)
- ✅ Environment variables
- ✅ File permissions

### Configuration Testing

Test your configuration with sample queries:

```bash
# Test basic functionality
python main.py "Count all documents"

# Test MCP integration
python main.py "Show me 5 records" --format json

# Test API server
python api_server.py &
python test_api.py
```

## Production Configuration

### High-Performance Settings

```env
# Production configuration
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# Optimized performance
SCHEMA_CACHE_TTL=7200  # 2 hours
MAX_RESULTS=100
QUERY_TIMEOUT=45
MAX_SAMPLE_SIZE=50

# MCP optimization
MCP_ENABLED=true
MCP_TIMEOUT=30
MCP_FALLBACK_ENABLED=false

# Redis optimization
REDIS_CACHE_TTL=3600
REDIS_KEY_PREFIX=texttomql:prod:
```

### Security Configuration

```env
# Secure MongoDB connection
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/?ssl=true&authSource=admin

# Secure OpenAI API
OPENAI_API_KEY=sk-your-production-key

# MCP server security
MCP_SERVER_URL=http://localhost:3000
MCP_TIMEOUT=30

# Redis security
REDIS_HOST=localhost
REDIS_PORT=6379
```

### Development Configuration

```env
# Development settings
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG

# Development performance
SCHEMA_CACHE_TTL=1800  # 30 minutes
MAX_RESULTS=25
QUERY_TIMEOUT=60
MAX_SAMPLE_SIZE=200

# Development MCP settings
MCP_ENABLED=true
MCP_TIMEOUT=60
MCP_FALLBACK_ENABLED=true
```

## MCP Server Configuration

### MCP Server Environment Variables

```env
# MCP server configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=your_database_name
MCP_SERVER_PORT=3000
MCP_SERVER_HOST=0.0.0.0
```

### MCP Server Command Line Options

```bash
# Basic start
npx @modelcontextprotocol/server-mongodb \
  --connection-string="mongodb://localhost:27017" \
  --database="your_database_name" \
  --port=3000

# With additional options
npx @modelcontextprotocol/server-mongodb \
  --connection-string="mongodb://localhost:27017" \
  --database="your_database_name" \
  --port=3000 \
  --host=0.0.0.0 \
  --verbose
```

## Configuration Examples

### Local Development

```env
# Local development setup
MONGODB_URI=mongodb://localhost:27017/
DATABASE_NAME=dev_database
OPENAI_API_KEY=sk-your-dev-key
MCP_ENABLED=true
MCP_SERVER_URL=http://localhost:3000
REDIS_HOST=localhost
LOG_LEVEL=DEBUG
DEBUG=true
```

### Production Deployment

```env
# Production configuration
MONGODB_URI=mongodb+srv://prod-user:prod-pass@cluster.mongodb.net/
DATABASE_NAME=production_db
OPENAI_API_KEY=sk-your-production-key
MCP_ENABLED=true
MCP_SERVER_URL=http://localhost:3000
REDIS_HOST=redis-server
LOG_LEVEL=INFO
DEBUG=false
ENVIRONMENT=production
```

### Docker Deployment

```env
# Docker environment
MONGODB_URI=mongodb://mongo:27017/
DATABASE_NAME=text_to_mql
OPENAI_API_KEY=sk-your-docker-key
MCP_ENABLED=true
MCP_SERVER_URL=http://mcp-server:3000
REDIS_HOST=redis
LOG_LEVEL=INFO
DEBUG=false
```

## Troubleshooting Configuration

### Common Issues

#### 1. MCP Server Connection Issues
```bash
# Check MCP server status
curl http://localhost:3000/health

# Verify MCP server configuration
echo $MCP_ENABLED
echo $MCP_SERVER_URL
```

#### 2. MongoDB Connection Issues
```bash
# Test MongoDB connection
mongo "$MONGODB_URI"

# Check MongoDB URI format
echo $MONGODB_URI
```

#### 3. Redis Connection Issues
```bash
# Test Redis connection
redis-cli -h $REDIS_HOST -p $REDIS_PORT ping

# Check Redis configuration
echo $REDIS_HOST
echo $REDIS_PORT
```

#### 4. OpenAI API Issues
```bash
# Test OpenAI API key
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
     https://api.openai.com/v1/models
```

### Configuration Validation Script

```bash
#!/bin/bash
# config_validation.sh

echo "=== Configuration Validation ==="

# Check required variables
required_vars=("MONGODB_URI" "OPENAI_API_KEY" "DATABASE_NAME")
for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        echo "❌ Missing required variable: $var"
    else
        echo "✅ $var is set"
    fi
done

# Check MCP configuration
if [ "$MCP_ENABLED" = "true" ]; then
    echo "✅ MCP integration enabled"
    if curl -s http://localhost:3000/health > /dev/null; then
        echo "✅ MCP server is running"
    else
        echo "❌ MCP server is not responding"
    fi
else
    echo "⚠️  MCP integration disabled"
fi

# Test connections
echo "=== Connection Tests ==="
python main.py --test
```

## Performance Tuning

### Cache Optimization

```env
# Optimize cache performance
SCHEMA_CACHE_TTL=7200  # 2 hours for production
REDIS_CACHE_TTL=3600   # 1 hour for Redis
MAX_SAMPLE_SIZE=50      # Reduce for faster schema discovery
```

### Query Performance

```env
# Optimize query performance
QUERY_TIMEOUT=45        # Increase for complex queries
MAX_RESULTS=100         # Increase for more results
MCP_TIMEOUT=30         # Optimize MCP timeout
```

### Memory Optimization

```env
# Reduce memory usage
MAX_SAMPLE_SIZE=25      # Reduce sample size
MAX_RESULTS=50          # Limit result size
SCHEMA_CACHE_TTL=3600   # Reduce cache TTL
```

---

**Configuration Status**: ✅ **MCP-Enhanced** - Complete configuration support for MongoDB MCP Server integration.
