# Docker Deployment Guide

## Overview

This document provides comprehensive instructions for deploying the Autonomous Forex Trading Bot using Docker and Docker Compose.

## Architecture

The Docker setup includes multiple services orchestrated via Docker Compose:

1. **PostgreSQL Database** - Persistent data storage
2. **Backend API** - FastAPI server handling all backend logic
3. **Frontend Dashboard** - React/Next.js web interface
4. **Streamlit Dashboard** - Alternative Python-based dashboard
5. **Trading Bot** - Live trading execution service (optional)
6. **Redis** - Caching and message queue (optional)
7. **Nginx** - Reverse proxy for production (optional)

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- 4GB+ RAM available
- MetaTrader 5 credentials

## Quick Start

### 1. Initial Setup

```bash
# Clone repository
git clone https://github.com/OMCHOKSI108/Autonomous-Forex-Trading-Bot.git
cd Autonomous-Forex-Trading-Bot

# Copy environment template
cp .env.example .env
```

### 2. Configure Environment

Edit `.env` file with your credentials:

```env
# MT5 Configuration
MT5_LOGIN=12345678
MT5_PASSWORD=your_password
MT5_SERVER=ICMarkets-Demo

# Database
DB_USER=trading_user
DB_PASSWORD=secure_password_123
DB_NAME=trading_db

# Security
SECRET_KEY=generate_random_string_min_32_chars
```

### 3. Start Services

```bash
# Start all core services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

### 4. Initialize Database

```bash
# Run migrations
docker-compose exec backend python scripts/migrate_db.py

# Create admin user
docker-compose exec backend python scripts/seed_user.py
```

### 5. Access Applications

- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Frontend: http://localhost:3000
- Streamlit: http://localhost:8501

Default credentials: `admin` / `admin123`

## Service Management

### Starting Services

```bash
# All services
docker-compose up -d

# Specific services only
docker-compose up -d postgres backend frontend

# With live trading enabled
docker-compose --profile live up -d

# With Redis caching
docker-compose --profile cache up -d
```

### Stopping Services

```bash
# Graceful stop
docker-compose stop

# Stop and remove containers
docker-compose down

# Remove volumes (WARNING: deletes data)
docker-compose down -v
```

### Restarting Services

```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart backend
```

## Development Workflow

### Code Changes

```bash
# Rebuild after code changes
docker-compose up -d --build backend

# Force rebuild without cache
docker-compose build --no-cache backend
docker-compose up -d backend
```

### Running Scripts

```bash
# Train ML models
docker-compose exec backend python scripts/train_model.py

# Run backtests
docker-compose exec backend python scripts/run_master_backtest.py

# Check MT5 connection
docker-compose exec backend python scripts/check_symbols.py
```

### Interactive Shell

```bash
# Access backend container
docker-compose exec backend /bin/bash

# Access database
docker-compose exec postgres psql -U trading_user -d trading_db

# Python shell
docker-compose exec backend python
```

## Data Management

### Volumes

Docker volumes persist data across container restarts:

- `postgres_data` - Database data
- `redis_data` - Redis cache (if enabled)

Host directories mounted as volumes:
- `./data` - Market data
- `./models` - ML models
- `./reports` - Backtest reports
- `./logs` - Application logs

### Backup

```bash
# Backup database
docker-compose exec postgres pg_dump -U trading_user trading_db > backup_$(date +%Y%m%d).sql

# Backup volumes
docker run --rm -v trading_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_backup.tar.gz /data

# Backup models and reports
tar czf backup_models_$(date +%Y%m%d).tar.gz models/ reports/
```

### Restore

```bash
# Restore database
docker-compose exec -T postgres psql -U trading_user trading_db < backup_20260213.sql

# Restore volume
docker run --rm -v trading_postgres_data:/data -v $(pwd):/backup alpine tar xzf /backup/postgres_backup.tar.gz -C /
```

## Monitoring

### Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend

# Last 100 lines
docker-compose logs --tail=100 backend

# Since timestamp
docker-compose logs --since 2026-02-13T10:00:00 backend
```

### Resource Usage

```bash
# Container stats
docker stats

# Specific container
docker stats trading_backend

# Disk usage
docker system df
docker volume ls
```

### Health Checks

```bash
# Check service health
docker-compose ps

# API health endpoint
curl http://localhost:8000/health

# Database connectivity
docker-compose exec backend python -c "from trading_backend.db_models import SessionLocal; SessionLocal()"
```

## Production Deployment

### SSL/TLS Configuration

1. Obtain SSL certificates (Let's Encrypt, etc.)
2. Place certificates in `nginx/ssl/`
3. Update `nginx/nginx.conf` with your domain
4. Start with production profile:

```bash
docker-compose --profile production up -d
```

### Environment Security

```bash
# Generate secure secrets
openssl rand -base64 32

# Use Docker secrets (Docker Swarm)
echo "your_secret" | docker secret create db_password -
```

### Performance Tuning

PostgreSQL configuration in `docker-compose.yml`:

```yaml
postgres:
  environment:
    POSTGRES_SHARED_BUFFERS: 256MB
    POSTGRES_EFFECTIVE_CACHE_SIZE: 1GB
    POSTGRES_MAX_CONNECTIONS: 100
```

Backend workers:

```yaml
backend:
  command: ["uvicorn", "trading_backend.app:app", "--host", "0.0.0.0", "--workers", "4"]
```

## Troubleshooting

### Common Issues

**Database connection refused:**
```bash
# Check if PostgreSQL is ready
docker-compose exec postgres pg_isready

# Restart PostgreSQL
docker-compose restart postgres
```

**Backend crashes:**
```bash
# Check logs
docker-compose logs backend

# Verify environment variables
docker-compose exec backend env | grep MT5

# Test imports
docker-compose exec backend python -c "import MetaTrader5"
```

**Frontend can't connect to backend:**
```bash
# Check network
docker network inspect trading_trading_network

# Verify backend health
curl http://localhost:8000/health

# Check environment
docker-compose exec frontend env | grep NEXT_PUBLIC_API_URL
```

### Debug Mode

Enable detailed logging:

```yaml
backend:
  environment:
    LOG_LEVEL: DEBUG
    PYTHONUNBUFFERED: 1
```

### Clean Slate

Complete reset:

```bash
# Stop all containers
docker-compose down -v

# Remove images
docker-compose down --rmi all

# Clean system
docker system prune -a --volumes

# Rebuild from scratch
docker-compose up -d --build
```

## Security Best Practices

1. **Never commit `.env`** - Keep credentials secure
2. **Use strong passwords** - Minimum 16 characters
3. **Rotate secrets regularly** - Update SECRET_KEY periodically
4. **Limit network exposure** - Use reverse proxy in production
5. **Keep images updated** - Regular security patches
6. **Use read-only volumes** - Where possible
7. **Enable firewall rules** - Restrict port access

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Build and Deploy

on:
  push:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Build Docker image
        run: docker build -t trading-bot .
      - name: Run tests
        run: docker-compose run backend pytest
      - name: Deploy
        run: docker-compose up -d
```

## Support

For Docker-related issues:
- Check logs: `docker-compose logs`
- Review documentation: https://docs.docker.com
- Open issue: https://github.com/yourusername/repo/issues
