# Docker Deployment Guide

This guide explains how to deploy the Text-to-MQL system using Docker and Docker Compose.

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose installed
- OpenAI API key
- Git (to clone the repository)

### 1. Clone and Setup

```bash
git clone <repository-url>
cd texttomql
```

### 2. Configure Environment

```bash
# Copy the example environment file
cp env.example .env

# Edit .env with your OpenAI API key
nano .env
```

**Required configuration in `.env`:**
```bash
OPENAI_API_KEY=your_actual_openai_api_key_here
```

### 3. Deploy with Script (Recommended)

```bash
# Make the deployment script executable
chmod +x deploy.sh

# Deploy the system
./deploy.sh
```

### 4. Manual Deployment

```bash
# Build and start all services
docker-compose up --build -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

## 📦 Services Overview

The Docker Compose setup includes three services:

### 1. MongoDB (Database)
- **Image**: `mongo:7`
- **Port**: `27017`
- **Purpose**: Stores application data and bank failures dataset
- **Authentication**: Admin user with secure password
- **Persistence**: Data stored in Docker volume

### 2. Redis (Caching)
- **Image**: `redis:7-alpine`
- **Port**: `6379`
- **Purpose**: High-performance schema caching
- **Persistence**: Cache data stored in Docker volume

### 3. Text-to-MQL (Application)
- **Image**: Built from local Dockerfile
- **Port**: `8000`
- **Purpose**: FastAPI web service with text-to-MQL functionality
- **Dependencies**: MongoDB and Redis

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `OPENAI_API_KEY` | Your OpenAI API key | - | ✅ |
| `MONGODB_URI` | MongoDB connection string | Auto-configured | ✅ |
| `DATABASE_NAME` | Database name | `text_to_mql_db` | ✅ |
| `REDIS_HOST` | Redis host | `redis` | ✅ |
| `REDIS_PORT` | Redis port | `6379` | ✅ |
| `API_HOST` | API server host | `0.0.0.0` | ❌ |
| `API_PORT` | API server port | `8000` | ❌ |

### Docker Compose Configuration

```yaml
version: '3.8'

services:
  mongodb:
    image: mongo:7
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: secure_password
    volumes:
      - mongodb_data:/data/db
      - ./mongo-init.js:/docker-entrypoint-initdb.d/mongo-init.js:ro

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

  text-to-mql:
    build: .
    environment:
      - MONGODB_URI=mongodb://admin:secure_password@mongodb:27017/text_to_mql_db?authSource=admin
      - REDIS_HOST=redis
    depends_on:
      - mongodb
      - redis
```

## 🛠️ Deployment Script Commands

The `deploy.sh` script provides several useful commands:

```bash
# Deploy the system (build and start)
./deploy.sh deploy

# Start existing services
./deploy.sh start

# Stop all services
./deploy.sh stop

# Restart all services
./deploy.sh restart

# View logs
./deploy.sh logs

# Import demo data
./deploy.sh import

# Clean up everything
./deploy.sh clean

# Show status and endpoints
./deploy.sh status
```

## 🌐 Accessing the Application

Once deployed, the application is available at:

- **API Server**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health
- **Database Info**: http://localhost:8000/database-info

## 📊 Importing Demo Data

The system includes a bank failures dataset for testing:

```bash
# Import demo data
./deploy.sh import

# Or manually
docker-compose exec text-to-mql python main.py --mode import
```

## 🔍 Monitoring and Logs

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f text-to-mql
docker-compose logs -f mongodb
docker-compose logs -f redis
```

### Health Checks

```bash
# Check API health
curl http://localhost:8000/health

# Check MongoDB
docker-compose exec mongodb mongosh --eval "db.runCommand('ping')"

# Check Redis
docker-compose exec redis redis-cli ping
```

### Service Status

```bash
# Show running containers
docker-compose ps

# Show resource usage
docker stats
```

## 🧪 Testing the Deployment

### 1. Health Check
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2025-01-02T12:00:00Z",
  "services": {
    "mongodb": "connected",
    "redis": "connected",
    "openai": "connected"
  }
}
```

### 2. Test Query
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"natural_language": "Show me 3 bank failures", "type": "json"}'
```

### 3. API Documentation
Visit http://localhost:8000/docs for interactive API documentation.

## 🔧 Troubleshooting

### Common Issues

#### 1. Port Already in Use
```bash
# Check what's using port 8000
lsof -i :8000

# Stop conflicting service or change port in docker-compose.yml
```

#### 2. MongoDB Connection Issues
```bash
# Check MongoDB logs
docker-compose logs mongodb

# Test MongoDB connection
docker-compose exec mongodb mongosh --eval "db.runCommand('ping')"
```

#### 3. Redis Connection Issues
```bash
# Check Redis logs
docker-compose logs redis

# Test Redis connection
docker-compose exec redis redis-cli ping
```

#### 4. API Server Not Starting
```bash
# Check application logs
docker-compose logs text-to-mql

# Check environment variables
docker-compose exec text-to-mql env | grep OPENAI
```

#### 5. Permission Issues
```bash
# Fix file permissions
sudo chown -R $USER:$USER .

# Make deployment script executable
chmod +x deploy.sh
```

### Debug Mode

For debugging, you can run the application in debug mode:

```bash
# Edit docker-compose.yml to change the command
command: ["python", "api_server.py", "--host", "0.0.0.0", "--port", "8000", "--reload", "--log-level", "debug"]

# Rebuild and restart
docker-compose up --build -d
```

## 🔒 Security Considerations

### Production Deployment

For production deployment, consider:

1. **Change Default Passwords**
   ```yaml
   # In docker-compose.yml
   environment:
     MONGO_INITDB_ROOT_PASSWORD: your_secure_password
   ```

2. **Use Environment Files**
   ```bash
   # Create production .env file
   cp env.example .env.prod
   # Edit with production values
   ```

3. **Network Security**
   ```yaml
   # Restrict network access
   networks:
     text-to-mql-network:
       driver: bridge
       internal: true  # No external access
   ```

4. **Volume Security**
   ```yaml
   # Use named volumes with proper permissions
   volumes:
     mongodb_data:
       driver: local
       driver_opts:
         type: none
         o: bind
         device: /secure/path/to/mongodb
   ```

## 📈 Performance Optimization

### Resource Limits

Add resource limits to prevent container resource exhaustion:

```yaml
services:
  text-to-mql:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 2G
        reservations:
          cpus: '1.0'
          memory: 1G
```

### Caching Strategy

The system uses Redis for schema caching:
- **TTL**: 1 hour (configurable)
- **Performance**: 100x-1000x faster for cached schemas
- **Memory**: ~50MB for typical schemas

### Scaling

For high-traffic deployments:

```bash
# Scale the API service
docker-compose up --scale text-to-mql=3 -d

# Use load balancer (Nginx)
# Add nginx service to docker-compose.yml
```

## 🗑️ Cleanup

### Remove Everything
```bash
# Stop and remove containers, networks, and volumes
./deploy.sh clean

# Or manually
docker-compose down -v --remove-orphans
docker system prune -f
```

### Remove Specific Components
```bash
# Remove only containers
docker-compose down

# Remove containers and networks
docker-compose down --remove-orphans

# Remove volumes (WARNING: Data loss)
docker-compose down -v
```

## 📚 Additional Resources

- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [MongoDB Docker Image](https://hub.docker.com/_/mongo)
- [Redis Docker Image](https://hub.docker.com/_/redis)

This Docker deployment provides a complete, production-ready setup for the Text-to-MQL system with proper service isolation, persistence, and monitoring capabilities. 