# Configuration Guide

This document covers all configuration options for the Text-to-MQL system, including Redis cache integration, environment variables, and advanced settings.

## 🔧 Environment Variables

### Required Configuration

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MONGODB_URI` | MongoDB connection string | `mongodb://localhost:27017/` | ✅ |
| `DATABASE_NAME` | Target database name | `demo_database` | ✅ |
| `OPENAI_API_KEY` | OpenAI API key | - | ✅ |

### Redis Cache Configuration

| Variable | Description | Default | Type |
|----------|-------------|---------|------|
| `REDIS_HOST` | Redis server host | `localhost` | string |
| `REDIS_PORT` | Redis server port | `6379` | int |
| `REDIS_CACHE_TTL` | Cache TTL in seconds | `3600` | int |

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

## 📝 Environment Setup

Development (.env):
```bash
MONGODB_URI=mongodb://localhost:27017/
OPENAI_API_KEY=sk-your-key-here
REDIS_HOST=localhost
REDIS_PORT=6379
```

Production:
```bash
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/prod_db
REDIS_HOST=redis-cluster.production.com
REDIS_PASSWORD=secure-password
```
