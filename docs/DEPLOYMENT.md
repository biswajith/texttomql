# Production Deployment Guide

This guide covers deploying the Text-to-MQL system in a production environment with proper logging, monitoring, and security practices.

## Prerequisites

- Python 3.8+
- MongoDB 4.4+
- OpenAI API key
- Virtual environment support

## Environment Setup

### 1. Clone and Setup

```bash
git clone <repository-url>
cd texttomql
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. Environment Configuration

Copy the example environment file and configure your settings:

```bash
cp env.example .env
```

Edit `.env` with your production values:

```env
# MongoDB Configuration
MONGODB_URI=mongodb://your-mongodb-host:27017/
DATABASE_NAME=production_text_to_mql

# OpenAI Configuration
OPENAI_API_KEY=your_production_openai_key
OPENAI_MODEL=gpt-4o-mini

# Application Settings
SCHEMA_CACHE_TTL=7200  # 2 hours for production
MAX_SAMPLE_SIZE=50     # Reduced for performance
QUERY_TIMEOUT=45       # Increased for complex queries
MAX_RESULTS=100

# Logging Configuration
LOG_LEVEL=INFO
LOG_TO_FILE=true
LOG_TO_CONSOLE=true

# Production Settings
ENVIRONMENT=production
DEBUG=false
```

### 3. Database Setup

Initialize your MongoDB database with demo data:

```bash
python main.py --mode import
```

## Production Deployment Options

### Option 1: Direct Python Deployment

```bash
# Validate environment
python main.py --validate

# Run in interactive mode
python main.py --mode interactive

# Run tests
python main.py --mode test
```

### Option 2: Docker Deployment

Create a `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "main.py", "--mode", "interactive"]
```

Build and run:

```bash
docker build -t text-to-mql .
docker run -d --name text-to-mql-app \
  --env-file .env \
  -p 8000:8000 \
  text-to-mql
```

### Option 3: CLI Application (Current Implementation)

The system currently runs as a CLI application with interactive mode:

```bash
# Run in interactive mode
python main.py --mode interactive

# Run in demo mode
python main.py --mode demo

# Import data
python main.py --mode import

# Run tests
python main.py --mode test
```

**Note**: Web service deployment with Flask/FastAPI would require additional implementation. The current system is designed for CLI interaction and can be extended to web services as needed.

## Security Considerations

### 1. Environment Variables

- Never commit `.env` files to version control
- Use secure secret management systems in production
- Rotate API keys regularly

### 2. MongoDB Security

```bash
# Enable MongoDB authentication
mongod --auth

# Create application user
mongo admin
> db.createUser({
    user: "textmql_user",
    pwd: "secure_password",
    roles: [
      { role: "readWrite", db: "production_text_to_mql" }
    ]
  })
```

Update your MongoDB URI:
```
MONGODB_URI=mongodb://textmql_user:secure_password@your-host:27017/production_text_to_mql?authSource=admin
```

### 3. Network Security

- Use SSL/TLS for MongoDB connections
- Implement firewall rules
- Use VPN for database access
- Enable MongoDB SSL

```
MONGODB_URI=mongodb://user:pass@host:27017/db?ssl=true&authSource=admin
```

### 4. API Rate Limiting

Implement rate limiting for OpenAI API:

```python
# In src/config.py
OPENAI_RATE_LIMIT_RPM=100  # Requests per minute
OPENAI_RATE_LIMIT_TPM=10000  # Tokens per minute
```

## Monitoring and Logging

### 1. Log Management

Production logs are stored in:
- `logs/text_to_mql_YYYYMMDD.log` - Application logs
- `logs/text_to_mql_errors_YYYYMMDD.log` - Error logs

Configure log rotation:

```bash
# /etc/logrotate.d/text-to-mql
/path/to/texttomql/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0644 app app
}
```

### 2. Health Monitoring

Health checks are built into the CLI application:

```bash
# Built-in environment validation
python main.py --validate

# Check MongoDB connection and configuration
python main.py --mode test
```

For automated monitoring, you can create health check scripts:

```python
# health_check.py
from src.core.config import Config
from pymongo import MongoClient

def check_health():
    try:
        Config.validate()
        client = MongoClient(Config.MONGODB_URI, serverSelectionTimeoutMS=1000)
        client.server_info()
        client.close()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
```

### 3. Performance Monitoring

The system includes built-in performance monitoring:

```bash
# Monitor performance through logs
tail -f logs/text_to_mql_*.log | grep "completed in"

# Built-in performance timing for operations
grep "Schema discovery" logs/*.log
grep "Query generation" logs/*.log
grep "Query execution" logs/*.log
```

Key metrics to monitor:
- Schema discovery times (~1ms cached, ~2-5s uncached)
- Query response times (typically ~100ms-2s)
- MongoDB connection status
- Redis cache hit rates
- Error rates in logs

## Backup and Recovery

### 1. MongoDB Backup

```bash
# Daily backup script
#!/bin/bash
DATE=$(date +%Y%m%d)
mongodump --uri="$MONGODB_URI" --out="/backups/mongodb_$DATE"
tar -czf "/backups/mongodb_backup_$DATE.tar.gz" "/backups/mongodb_$DATE"
rm -rf "/backups/mongodb_$DATE"

# Keep only last 30 days
find /backups -name "mongodb_backup_*.tar.gz" -mtime +30 -delete
```

### 2. Application State Backup

```bash
# Backup logs and configuration
tar -czf "app_backup_$(date +%Y%m%d).tar.gz" logs/ src/ requirements.txt
```

## Performance Optimization

### 1. MongoDB Optimization

- Create indexes for frequent queries
- Use connection pooling
- Optimize aggregation pipelines

```python
# In your initialization
client = MongoClient(
    config.MONGODB_URI,
    maxPoolSize=50,
    minPoolSize=10,
    maxIdleTimeMS=30000,
    serverSelectionTimeoutMS=5000
)
```

### 2. Caching Strategy

- Schema cache (implemented)
- Query result caching
- Connection pooling

### 3. Resource Limits

```python
# In src/config.py
MAX_CONCURRENT_QUERIES=10
MEMORY_LIMIT_MB=1024
QUERY_COMPLEXITY_LIMIT=100
```

## Troubleshooting

### Common Issues

1. **MongoDB Connection Timeout**
   - Check network connectivity
   - Verify credentials
   - Check MongoDB server status

2. **OpenAI API Rate Limits**
   - Implement exponential backoff
   - Monitor usage
   - Consider multiple API keys

3. **Memory Issues**
   - Monitor schema cache size
   - Implement cache eviction
   - Tune sample sizes

### Debug Mode

Enable debug logging:

```bash
LOG_LEVEL=DEBUG python main.py --mode interactive
```

### Performance Profiling

```python
# Add to main.py
import cProfile
import pstats

def profile_query(query):
    profiler = cProfile.Profile()
    profiler.enable()
    
    result = agent.query(query)
    
    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.sort_stats('cumulative')
    stats.print_stats(10)
    
    return result
```

## Maintenance

### Regular Tasks

1. **Weekly**
   - Review error logs
   - Check system performance
   - Verify backups

2. **Monthly**
   - Rotate API keys
   - Update dependencies
   - Performance analysis

3. **Quarterly**
   - Security audit
   - Dependency updates
   - Performance optimization

### Update Procedure

```bash
# 1. Backup current state
tar -czf "backup_$(date +%Y%m%d).tar.gz" .

# 2. Pull updates
git pull origin main

# 3. Update dependencies
pip install -r requirements.txt

# 4. Run tests
python main.py --mode test

# 5. Validate configuration
python main.py --validate

# 6. Deploy
systemctl restart text-to-mql
```

## Support and Monitoring

### Log Analysis

```bash
# Check for errors
grep "ERROR" logs/text_to_mql_*.log

# Monitor query performance
grep "Query duration" logs/text_to_mql_*.log | awk '{print $NF}' | sort -n

# Check database connections
grep "MongoDB connection" logs/text_to_mql_*.log
```

### Alerts

Set up monitoring alerts for:
- High error rates (>5%)
- Slow query times (>30s)
- Database connection failures
- Memory usage >80%
- Disk space <20%

## Scaling Considerations

### Horizontal Scaling

- Load balancer with multiple app instances
- MongoDB replica sets
- Shared nothing architecture

### Vertical Scaling

- Increase memory for schema caching
- Faster CPUs for query processing
- SSD storage for MongoDB

This completes the production deployment guide. The system is now ready for enterprise deployment with proper monitoring, security, and maintenance procedures. 