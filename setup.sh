#!/bin/bash

# KeyStroke Dynamics Authentication Platform
# One-Command Setup Script
# Author: Kamran Alam (A217131255059)
# Institution: Amity University Rajasthan, Jaipur

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Print banner
echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║     KeyStroke Dynamics Authentication Platform                 ║"
echo "║     Enterprise-Grade Biometric Authentication SaaS             ║"
echo "║                                                                ║"
echo "║     Author: Kamran Alam (A217131255059)                        ║"
echo "║     Institution: Amity University Rajasthan, Jaipur            ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Check prerequisites
print_status "Checking prerequisites..."

if ! command_exists docker; then
    print_error "Docker is not installed. Please install Docker first."
    echo "Visit: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command_exists docker-compose; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    echo "Visit: https://docs.docker.com/compose/install/"
    exit 1
fi

print_success "Prerequisites check passed"

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    print_error "Docker is not running. Please start Docker first."
    exit 1
fi

print_success "Docker is running"

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

print_status "Working directory: $SCRIPT_DIR"

# Create necessary directories
print_status "Creating directories..."
mkdir -p uploads logs

# Stop existing containers if running
print_status "Stopping existing containers..."
docker-compose down --remove-orphans 2>/dev/null || true

# Build and start services
print_status "Building and starting services..."
docker-compose up --build -d

# Wait for services to be ready
print_status "Waiting for services to be ready..."
echo ""

# Wait for PostgreSQL
print_status "Waiting for PostgreSQL..."
until docker-compose exec -T postgres pg_isready -U postgres >/dev/null 2>&1; do
    echo -n "."
    sleep 2
done
echo ""
print_success "PostgreSQL is ready"

# Wait for Redis
print_status "Waiting for Redis..."
until docker-compose exec -T redis redis-cli ping >/dev/null 2>&1; do
    echo -n "."
    sleep 2
done
echo ""
print_success "Redis is ready"

# Wait for Backend
print_status "Waiting for Backend API..."
until curl -s http://localhost:8000/health >/dev/null 2>&1; do
    echo -n "."
    sleep 2
done
echo ""
print_success "Backend API is ready"

# Run database migrations
print_status "Running database migrations..."
docker-compose exec -T backend python -c "
import asyncio
from app.core.database import init_db
asyncio.run(init_db())
" || print_warning "Migration may have already run"

# Seed initial data
print_status "Seeding initial data..."
docker-compose exec -T backend python -c "
import asyncio
from app.core.seed import seed_data
asyncio.run(seed_data())
" || print_warning "Seeding may have already been done"

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    SETUP COMPLETE!                             ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
print_success "KeyStroke Auth Platform is now running!"
echo ""
echo -e "${BLUE}Access URLs:${NC}"
echo "  • Frontend (Admin Dashboard): http://localhost:3000"
echo "  • Backend API:                http://localhost:8000"
echo "  • API Documentation:          http://localhost:8000/api/docs"
echo "  • Health Check:               http://localhost:8000/health"
echo ""
echo -e "${BLUE}Default Credentials:${NC}"
echo "  • Super Admin:"
echo "    Email:    admin@keystrokeauth.com"
echo "    Password: Admin@123"
echo ""
echo "  • Demo Tenant Admin:"
echo "    Email:    demo@example.com"
echo "    Password: Demo@123"
echo "    Tenant:   demo-tenant"
echo ""
echo -e "${BLUE}Useful Commands:${NC}"
echo "  • View logs:        docker-compose logs -f"
echo "  • Stop services:    docker-compose down"
echo "  • Restart:          docker-compose restart"
echo "  • Reset database:   docker-compose down -v && ./setup.sh"
echo ""
echo -e "${YELLOW}For production deployment, please:${NC}"
echo "  1. Change default passwords"
echo "  2. Update SECRET_KEY in docker-compose.yml"
echo "  3. Configure SSL/TLS certificates"
echo "  4. Set up proper monitoring and backups"
echo ""
print_success "Thank you for using KeyStroke Auth Platform!"
echo ""
