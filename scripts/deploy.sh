#!/usr/bin/env bash
# deploy.sh — Production deployment script for Second Brain
# Usage: ./scripts/deploy.sh [environment]

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
ENVIRONMENT="${1:-production}"
IMAGE_NAME="${IMAGE_NAME:-second-brain}"
REGISTRY="${REGISTRY:-ghcr.io/itsPremkumar}"
COMPOSE_FILE="${PROJECT_DIR}/docker-compose.yml"

echo "=========================================="
echo "Second Brain Deployment"
echo "Environment: ${ENVIRONMENT}"
echo "Image: ${REGISTRY}/${IMAGE_NAME}"
echo "=========================================="

# Step 1: Validate prerequisites
echo "[1/5] Validating prerequisites..."
if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker is not installed"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "ERROR: Docker Compose is not installed"
    exit 1
fi

# Step 2: Load environment variables
echo "[2/5] Loading environment..."
if [ -f "${PROJECT_DIR}/.env" ]; then
    set -a
    source "${PROJECT_DIR}/.env"
    set +a
    echo "Loaded .env file"
else
    echo "WARNING: .env file not found, using defaults"
fi

# Step 3: Pull latest image
echo "[3/5] Pulling latest image..."
docker pull "${REGISTRY}/${IMAGE_NAME}:latest" || echo "WARNING: Could not pull latest image"

# Step 4: Run database migrations (if any)
echo "[4/5] Running migrations..."
# Add migration commands here when needed

# Step 5: Deploy
echo "[5/5] Deploying..."
cd "${PROJECT_DIR}"

# Stop existing containers
docker-compose down --remove-orphans || true

# Start new containers
docker-compose up -d --build

# Wait for health check
echo "Waiting for health check..."
sleep 10

# Verify deployment
if docker-compose ps | grep -q "Up"; then
    echo ""
    echo "=========================================="
    echo "Deployment SUCCESSFUL!"
    echo "Second Brain API is running on port ${API_PORT:-3000}"
    echo "Neo4j Browser: http://localhost:7474"
    echo "=========================================="
else
    echo ""
    echo "=========================================="
    echo "Deployment FAILED!"
    echo "Check logs: docker-compose logs"
    echo "=========================================="
    exit 1
fi

# Show status
docker-compose ps
