# Configuration Guide

This document covers all configuration options for the Text-to-MQL system, including API server settings, Redis cache integration, environment variables, and advanced settings.

## 🔧 Environment Variables

### Required Configuration

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MONGODB_URI` | MongoDB connection string | `mongodb://localhost:27017/` | ✅ |
| `DATABASE_NAME` | Target database name | `demo_database` | ✅ |
| `OPENAI_API_KEY` | OpenAI API key | - | ✅ |

### API Server Configuration

| Variable | Description | Default | Type |
|----------|-------------|---------|------|
| `API_HOST` | API server host | `127.0.0.1` | string |
| `API_PORT` | API server port | `8000` | int |
| `API_RELOAD` | Enable auto-reload (dev) | `false` | boolean |
| `API_LOG_LEVEL` | API server log level | `info` | string |

### Redis Cache Configuration

| Variable | Description | Default | Type |
|----------|-------------|---------|------|
| `REDIS_HOST` | Redis server host | `localhost` | string |
| `REDIS_PORT` | Redis server port | `6379` | int |
| `REDIS_PASSWORD` | Redis password | - | string |
| `REDIS_CACHE_TTL` | Cache TTL in seconds | `3600` | int |

### OpenAI Configuration

| Variable | Description | Default | Type |
|----------|-------------|---------|------|
| `OPENAI_MODEL` | OpenAI model to use | `gpt-4o-mini` | string |
| `OPENAI_TEMPERATURE` | Model temperature | `0.0` | float |
| `OPENAI_MAX_TOKENS` | Max response tokens | `1000` | int |

### Application Settings

| Variable | Description | Default | Type |
|----------|-------------|---------|------|
| `MAX_SAMPLE_SIZE` | Max docs for schema discovery | `100` | int |
| `QUERY_TIMEOUT` | Query timeout in seconds | `30` | int |
| `MAX_RESULTS` | Max results per query | `50` | int |
| `LOG_LEVEL` | Application log level | `INFO` | string |

## ⚡ Redis Cache Integration

Redis caching provides dramatic performance improvements for schema discovery:

| Operation | Without Redis | With Redis Cache | Improvement |
|-----------|---------------|------------------|-------------|
| First Schema Discovery | ~2-5 seconds | ~2-5 seconds | - |
| Subsequent Requests | ~2-5 seconds | ~1-5ms | **100x-1000x faster** |

### Cache Operations

```python
# Schema discovery automatically uses cache
discoverer = SchemaDiscoverer(client)
schema = discoverer.get_collection_schema("mydb", "users")  # Cache hit!
```

### Cache Management via API

```bash
# Check cache status (if implemented)
curl http://localhost:8000/cache/status

# Clear cache (if implemented)
curl -X POST http://localhost:8000/cache/clear
```

## 🚀 API Server Configuration

### Command Line Options

```bash
# Basic server start
python api_server.py

# Custom host and port
python api_server.py --host 0.0.0.0 --port 8080

# Development mode with auto-reload
python api_server.py --reload --log-level debug

# Production mode
python api_server.py --host 0.0.0.0 --port 8000 --log-level info
```

### Environment-Based Configuration

```bash
# API server settings
export API_HOST=0.0.0.0
export API_PORT=8000
export API_LOG_LEVEL=info

# Start server with environment settings
python api_server.py
```

### CORS Configuration

For web integration, configure CORS in `api_server.py`:

```python
# Development (allow all origins)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Production (specific domains)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com", "https://app.yourdomain.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

## 📝 Environment Setup Examples

### Development (.env)
```bash
# Database
MONGODB_URI=mongodb://localhost:27017/
DATABASE_NAME=dev_text_to_mql
OPENAI_API_KEY=sk-your-dev-key-here

# Redis Cache
REDIS_HOST=localhost
REDIS_PORT=6379

# API Server
API_HOST=127.0.0.1
API_PORT=8000
API_RELOAD=true
API_LOG_LEVEL=debug

# Application
LOG_LEVEL=DEBUG
MAX_SAMPLE_SIZE=50
QUERY_TIMEOUT=30
```

### Production (.env)
```bash
# Database  
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/prod_db
DATABASE_NAME=production_text_to_mql
OPENAI_API_KEY=sk-your-production-key-here

# Redis Cache
REDIS_HOST=redis-cluster.production.com
REDIS_PORT=6379
REDIS_PASSWORD=secure-redis-password
REDIS_CACHE_TTL=7200

# API Server
API_HOST=0.0.0.0
API_PORT=8000
API_LOG_LEVEL=info

# Application
LOG_LEVEL=INFO
MAX_SAMPLE_SIZE=100
QUERY_TIMEOUT=45
MAX_RESULTS=100
```

### Docker Compose Configuration
```yaml
version: '3.8'
services:
  api:
    build: .
    environment:
      - MONGODB_URI=mongodb://mongo:27017/text_to_mql
      - REDIS_HOST=redis
      - API_HOST=0.0.0.0
      - API_PORT=8000
    ports:
      - "8000:8000"
    depends_on:
      - mongo
      - redis

  mongo:
    image: mongo:7
    environment:
      - MONGO_INITDB_DATABASE=text_to_mql
    volumes:
      - mongo_data:/data/db

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  mongo_data:
  redis_data:
```

## 🔍 Configuration Validation

### CLI Validation
```bash
# Validate all configuration
python main.py --validate

# Check specific connections
python -c "
from src.core.simple_text_to_mql import SimpleTextToMQL
processor = SimpleTextToMQL()
print(processor.test_connection())
"
```

### API Validation
```bash
# Check API health
curl http://localhost:8000/health

# Get database info
curl http://localhost:8000/database-info
```

## 🛡️ Security Configuration

### MongoDB Security
```bash
# Secure connection string
MONGODB_URI=mongodb://username:password@host:27017/database?authSource=admin&ssl=true

# With replica set
MONGODB_URI=mongodb://user:pass@host1:27017,host2:27017,host3:27017/db?replicaSet=rs0&authSource=admin
```

### Redis Security
```bash
# With password
REDIS_PASSWORD=your-secure-redis-password

# With SSL (if supported)
REDIS_SSL=true
REDIS_SSL_CERT_PATH=/path/to/cert.pem
```

### API Security
```bash
# In production, consider:
# - Rate limiting
# - API keys
# - HTTPS only
# - Specific CORS origins
```

## 📊 Performance Tuning

### MongoDB Performance
```bash
# Connection pooling
MONGODB_MAX_POOL_SIZE=50
MONGODB_MIN_POOL_SIZE=10
MONGODB_MAX_IDLE_TIME_MS=30000

# Query optimization
MAX_SAMPLE_SIZE=100  # Reduce for faster schema discovery
QUERY_TIMEOUT=45     # Increase for complex queries
```

### Redis Performance
```bash
# Cache optimization
REDIS_CACHE_TTL=7200    # 2 hours for production
REDIS_MAX_CONNECTIONS=50
REDIS_CONNECTION_POOL_SIZE=20
```

### API Performance
```bash
# Server optimization
API_WORKERS=4           # Multiple worker processes
API_MAX_REQUESTS=1000   # Requests per worker before restart
API_TIMEOUT=60          # Request timeout
```

## 🔧 Advanced Configuration

### Custom Schema Settings
```python
# In src/core/config.py
SCHEMA_DISCOVERY_SETTINGS = {
    'sample_size': 100,
    'max_nesting_depth': 3,
    'include_indexes': True,
    'analyze_arrays': True
}
```

### LLM Configuration
```python
# Advanced OpenAI settings
OPENAI_SETTINGS = {
    'model': 'gpt-4o-mini',
    'temperature': 0.0,
    'max_tokens': 1000,
    'timeout': 30,
    'retry_attempts': 3
}
```

### Logging Configuration
```python
# Detailed logging setup
LOGGING_CONFIG = {
    'level': 'INFO',
    'file_rotation': 'daily',
    'max_files': 30,
    'file_size_mb': 100,
    'include_request_id': True
}
```

## 📋 Configuration Checklist

### Development Setup
- [ ] MongoDB connection working
- [ ] OpenAI API key valid
- [ ] Redis cache optional but recommended
- [ ] API server running on localhost
- [ ] Debug logging enabled

### Production Setup
- [ ] Secure MongoDB connection with authentication
- [ ] Production OpenAI API key with sufficient quota
- [ ] Redis cache configured and secure
- [ ] API server bound to appropriate interface
- [ ] Info-level logging configured
- [ ] CORS configured for your domains
- [ ] Environment variables properly secured
- [ ] Backup and monitoring configured

## 🆘 Troubleshooting Configuration

### MongoDB Issues
```bash
# Test connection
mongo "$MONGODB_URI"

# Check authentication
mongo "$MONGODB_URI" --eval "db.runCommand('ping')"
```

### Redis Issues
```bash
# Test connection
redis-cli -h $REDIS_HOST -p $REDIS_PORT ping

# With password
redis-cli -h $REDIS_HOST -p $REDIS_PORT -a $REDIS_PASSWORD ping
```

### OpenAI Issues
```bash
# Test API key
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
     https://api.openai.com/v1/models | jq '.data[0].id'
```

### API Server Issues
```bash
# Check if port is available
netstat -tulpn | grep :8000

# Test basic connectivity
curl http://localhost:8000/health
```

This configuration guide provides comprehensive settings for both development and production environments, ensuring optimal performance and security for your Text-to-MQL deployment.
