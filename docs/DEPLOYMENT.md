# Production Deployment Guide

This guide covers deploying the Text-to-MQL system in a production environment with both API server and CLI interfaces, including proper logging, monitoring, and security practices.

## Prerequisites

- Python 3.8+
- MongoDB 4.4+
- OpenAI API key
- Redis server (recommended for caching)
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

# Redis Configuration (for caching)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_CACHE_TTL=3600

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

Initialize your MongoDB database with demo data (optional):

```bash
python main.py --mode import
```

## Production Deployment Options

### Option 1: FastAPI API Server (Recommended)

The FastAPI server provides a complete REST API for web integration.

#### Simple API Deployment
```bash
# Validate environment
python main.py --validate

# Start API server
python api_server.py --host 0.0.0.0 --port 8000 --log-level info
```

#### API Server with Custom Configuration
```bash
# Development mode with auto-reload
python api_server.py --reload --log-level debug

# Production mode
python api_server.py --host 0.0.0.0 --port 8000 --log-level info
```

#### API Endpoints Available
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health
- **Database Info**: http://localhost:8000/database-info

### Option 2: CLI Application

The CLI interface provides direct command-line access.

```bash
# Validate environment
python main.py --validate

# Run in interactive mode
python main.py --mode interactive

# Run in demo mode
python main.py --mode demo

# Import data
python main.py --mode import

# Run tests
python main.py --mode test
```

### Option 3: Hybrid Deployment (API + CLI)

Run both interfaces for maximum flexibility.

```bash
# Start API server in background
python api_server.py --host 0.0.0.0 --port 8000 &

# Use CLI for maintenance tasks
python main.py --mode test
python main.py --mode import
```

### Option 4: Docker Deployment

#### Single Container API Server
Create a `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "api_server.py", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:

```bash
docker build -t text-to-mql-api .
docker run -d --name text-to-mql-api \
  --env-file .env \
  -p 8000:8000 \
  text-to-mql-api
```

#### Docker Compose with Full Stack
Create `docker-compose.yml`:

```yaml
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - MONGODB_URI=mongodb://mongo:27017/text_to_mql
      - REDIS_HOST=redis
    depends_on:
      - mongo
      - redis
    volumes:
      - ./logs:/app/logs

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

volumes:
  mongo_data:
  redis_data:
```

Deploy the stack:
```bash
docker-compose up -d
```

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

### 4. API Security

For API server deployments:

```bash
# Enable CORS for specific domains (edit api_server.py)
# Set up reverse proxy with Nginx
# Implement rate limiting
# Use HTTPS in production
```

### 5. API Rate Limiting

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
    notifempty
    create 644 app app
}
```

### 2. Health Monitoring

#### API Server Health Checks
```bash
# Basic health check
curl http://localhost:8000/health

# Database connectivity check
curl http://localhost:8000/database-info

# Query processing test
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "test query", "type": "json"}'
```

#### CLI Health Checks
```bash
# Environment validation
python main.py --validate

# Connection testing
python -c "
from src.core.simple_text_to_mql import SimpleTextToMQL
processor = SimpleTextToMQL()
print(processor.test_connection())
"
```

### 3. Performance Monitoring

Track key metrics:
- API response times
- Query processing duration
- Cache hit rates
- Error rates
- Database connection status

Example monitoring script:
```bash
#!/bin/bash
# monitor.sh - Basic performance monitoring

echo "=== API Health Check ==="
curl -s http://localhost:8000/health | jq .

echo "=== Recent Errors ==="
tail -5 logs/text_to_mql_errors_$(date +%Y%m%d).log

echo "=== Performance Metrics ==="
grep "processed successfully" logs/text_to_mql_$(date +%Y%m%d).log | tail -10
```

## Load Balancing and Scaling

### 1. Multiple API Server Instances

```bash
# Run multiple API servers on different ports
python api_server.py --port 8001 &
python api_server.py --port 8002 &
python api_server.py --port 8003 &
```

### 2. Nginx Load Balancer Configuration

```nginx
upstream text_to_mql_backend {
    server 127.0.0.1:8001;
    server 127.0.0.1:8002;
    server 127.0.0.1:8003;
}

server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://text_to_mql_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

## Backup and Disaster Recovery

### 1. Database Backup

```bash
# MongoDB backup
mongodump --uri="$MONGODB_URI" --out /backup/mongodb/$(date +%Y%m%d)

# Automated backup script
#!/bin/bash
BACKUP_DIR="/backup/mongodb/$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR
mongodump --uri="$MONGODB_URI" --out $BACKUP_DIR
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR
```

### 2. Configuration Backup

```bash
# Backup configuration
cp .env /backup/config/env-$(date +%Y%m%d)
cp -r logs /backup/logs/$(date +%Y%m%d)
```

### 3. Recovery Procedures

```bash
# Restore from backup
mongorestore --uri="$MONGODB_URI" /backup/mongodb/20241201
cp /backup/config/env-20241201 .env
```

## Troubleshooting

### Common Issues

1. **API Server Won't Start**
   ```bash
   # Check port availability
   netstat -tulpn | grep :8000
   
   # Check environment variables
   python main.py --validate
   
   # Check logs
   tail -f logs/text_to_mql_errors_$(date +%Y%m%d).log
   ```

2. **Database Connection Errors**
   ```bash
   # Test MongoDB connection
   mongo "$MONGODB_URI"
   
   # Check network connectivity
   telnet mongodb-host 27017
   ```

3. **OpenAI API Errors**
   ```bash
   # Test API key
   curl -H "Authorization: Bearer $OPENAI_API_KEY" \
        https://api.openai.com/v1/models
   ```

4. **Redis Connection Issues**
   ```bash
   # Test Redis connection
   redis-cli -h $REDIS_HOST -p $REDIS_PORT ping
   ```

### Performance Issues

1. **Slow Query Processing**
   - Check Redis cache status
   - Monitor OpenAI API response times
   - Review query complexity
   - Check database performance

2. **High Memory Usage**
   - Monitor schema cache size
   - Check for memory leaks
   - Review concurrent request handling

### Debug Mode

```bash
# Run API server in debug mode
python api_server.py --log-level debug --reload

# Run CLI in debug mode
LOG_LEVEL=DEBUG python main.py --mode interactive
```

## Production Checklist

### Before Deployment
- [ ] Environment variables configured
- [ ] Database connectivity tested
- [ ] OpenAI API key validated
- [ ] Redis cache configured
- [ ] Security settings reviewed
- [ ] Backup procedures established

### Post-Deployment
- [ ] Health endpoints responding
- [ ] API documentation accessible
- [ ] Monitoring configured
- [ ] Log rotation setup
- [ ] Performance baselines established
- [ ] Backup procedures tested

## Summary

This deployment guide provides comprehensive instructions for deploying the Text-to-MQL system in production environments. The system supports both API server and CLI interfaces, with the API server being recommended for web integration and the CLI for administrative tasks.

Key deployment options:
- **FastAPI API Server**: For web service integration
- **CLI Application**: For command-line usage
- **Hybrid Deployment**: Both interfaces running simultaneously
- **Docker Deployment**: Containerized deployment with full stack 