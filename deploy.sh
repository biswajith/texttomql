#!/bin/bash

# Text-to-MQL Docker Deployment Script
# This script helps deploy the Text-to-MQL system using Docker Compose

set -e

echo "🚀 Text-to-MQL Docker Deployment Script"
echo "========================================"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Please create a .env file with your configuration:"
    echo ""
    echo "Example .env file:"
    echo "ANTHROPIC_API_KEY=your_anthropic_api_key_here"
    echo "MONGODB_URI=mongodb://admin:secure_password@localhost:27017/text_to_mql_db?authSource=admin"
    echo "DATABASE_NAME=text_to_mql_db"
    echo "REDIS_HOST=localhost"
    echo "REDIS_PORT=6379"
    echo ""
    exit 1
fi

# Check if download-data.csv exists
if [ ! -f download-data.csv ]; then
    echo "⚠️  Warning: download-data.csv not found!"
    echo "The demo data will not be available. You can add it later."
fi

# Function to check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        echo "❌ Error: Docker is not running!"
        echo "Please start Docker and try again."
        exit 1
    fi
}

# Function to check if Docker Compose is available
check_docker_compose() {
    if ! docker-compose --version > /dev/null 2>&1; then
        echo "❌ Error: Docker Compose is not available!"
        echo "Please install Docker Compose and try again."
        exit 1
    fi
}

# Function to stop and remove existing containers
cleanup() {
    echo "🧹 Cleaning up existing containers..."
    docker-compose down -v 2>/dev/null || true
}

# Function to build and start services
deploy() {
    echo "🔨 Building and starting services..."
    docker-compose up --build -d
    
    echo "⏳ Waiting for services to start..."
    sleep 10
    
    # Check if services are healthy
    echo "🏥 Checking service health..."
    
    # Check MongoDB
    if docker-compose exec -T mongodb mongosh --eval "db.runCommand('ping')" > /dev/null 2>&1; then
        echo "✅ MongoDB is healthy"
    else
        echo "❌ MongoDB health check failed"
    fi
    
    # Check Redis
    if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
        echo "✅ Redis is healthy"
    else
        echo "❌ Redis health check failed"
    fi
    
    # Check API server
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ API server is healthy"
    else
        echo "❌ API server health check failed"
    fi
}

# Function to show status
show_status() {
    echo ""
    echo "📊 Service Status:"
    echo "=================="
    docker-compose ps
    
    echo ""
    echo "🌐 API Endpoints:"
    echo "================"
    echo "API Server:     http://localhost:8000"
    echo "Swagger UI:     http://localhost:8000/docs"
    echo "Health Check:   http://localhost:8000/health"
    echo "Database Info:  http://localhost:8000/database-info"
    
    echo ""
    echo "📝 Logs:"
    echo "========"
    echo "View logs: docker-compose logs -f"
    echo "API logs:  docker-compose logs -f text-to-mql"
    echo "MongoDB:   docker-compose logs -f mongodb"
    echo "Redis:     docker-compose logs -f redis"
}

# Function to import demo data
import_data() {
    echo "📊 Importing demo data..."
    docker-compose exec text-to-mql python main.py --mode import
}

# Main execution
main() {
    check_docker
    check_docker_compose
    
    case "${1:-deploy}" in
        "deploy")
            cleanup
            deploy
            show_status
            ;;
        "start")
            deploy
            show_status
            ;;
        "stop")
            echo "🛑 Stopping services..."
            docker-compose down
            ;;
        "restart")
            echo "🔄 Restarting services..."
            docker-compose restart
            show_status
            ;;
        "logs")
            docker-compose logs -f
            ;;
        "import")
            import_data
            ;;
        "clean")
            echo "🧹 Cleaning up everything..."
            docker-compose down -v --remove-orphans
            docker system prune -f
            ;;
        "status")
            show_status
            ;;
        *)
            echo "Usage: $0 {deploy|start|stop|restart|logs|import|clean|status}"
            echo ""
            echo "Commands:"
            echo "  deploy  - Build and start all services (default)"
            echo "  start   - Start existing services"
            echo "  stop    - Stop all services"
            echo "  restart - Restart all services"
            echo "  logs    - Show logs from all services"
            echo "  import  - Import demo data"
            echo "  clean   - Stop and remove everything"
            echo "  status  - Show service status and endpoints"
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@" 