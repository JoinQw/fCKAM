#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== fCKAM Deploy Script ==="

# Check .env
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        echo "[!] .env not found. Copying from .env.example..."
        cp .env.example .env
        echo "[!] Edit .env with your secrets before continuing!"
        exit 1
    else
        echo "[!] .env file is required!"
        exit 1
    fi
fi

# Create required directories
mkdir -p messenger_backend/backups

# Install SSL cert via Let's Encrypt if needed
if [ ! -d /etc/letsencrypt/live/skam.hackbit.top ]; then
    echo "=== SSL certificate not found. You can: ==="
    echo "  1) Install certbot and run:"
    echo "     sudo certbot certonly --standalone -d skam.hackbit.top"
    echo "  2) Or use a reverse proxy (Cloudflare, Nginx Proxy Manager) in front"
    echo ""
    echo "For now, the app will serve on HTTP (port 80)."
    echo "Update ALLOWED_ORIGINS and FRONTEND_URL in .env to use http:// if needed."
fi

# Build and start all services
echo "=== Building Docker images ==="
docker compose build

echo "=== Starting services ==="
docker compose up -d

echo "=== Waiting for health checks ==="
sleep 10

echo "=== Checking status ==="
docker compose ps

echo ""
echo "=== Deployment complete ==="
echo "  App:  http://skam.hackbit.top"
echo "  API:  http://skam.hackbit.top/api/"
echo "  DB:   localhost:5432 (from host, if ports exposed)"
echo ""
echo "=== Useful commands ==="
echo "  docker compose logs app       # Backend logs"
echo "  docker compose logs frontend  # Nginx logs"
echo "  docker compose logs db        # Database logs"
echo "  docker compose down           # Stop all services"
echo "  docker compose up -d          # Start all services"
