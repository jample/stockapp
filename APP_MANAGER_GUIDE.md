# Stock Analytics Application Manager

This guide explains how to use the application manager script to start, stop, and manage the Stock Analytics application.

## Quick Start

### Start Everything
```bash
./start.sh
# or
./scripts/app_manager.sh start
```

### Stop Everything
```bash
./stop.sh
# or
./scripts/app_manager.sh stop
```

### Check Status
```bash
./scripts/app_manager.sh status
```

## Detailed Usage

The application manager script (`scripts/app_manager.sh`) provides comprehensive control over both backend and frontend services.

### Commands

| Command | Description |
|---------|-------------|
| `start` | Start services |
| `stop` | Stop services |
| `restart` | Restart services |
| `status` | Show service status |

### Services

| Service | Description | Port |
|---------|-------------|------|
| `backend` | Python FastAPI backend | 8000 |
| `frontend` | React frontend (webpack dev server) | 8080 |
| `all` | All services (default) | - |

### Examples

```bash
# Start all services
./scripts/app_manager.sh start

# Start only backend
./scripts/app_manager.sh start backend

# Start only frontend
./scripts/app_manager.sh start frontend

# Stop all services
./scripts/app_manager.sh stop

# Stop only backend
./scripts/app_manager.sh stop backend

# Restart all services
./scripts/app_manager.sh restart

# Restart only frontend
./scripts/app_manager.sh restart frontend

# Check status of all services
./scripts/app_manager.sh status

# Check status of specific service
./scripts/app_manager.sh status backend
```

## Application URLs

Once started, you can access:

- **Frontend Application**: http://localhost:8080
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Express Server** (for API proxying): http://localhost:3000

## Prerequisites

### Backend Requirements
- Python virtual environment at `.venv/`
- Required Python packages (automatically installed from `requirements.txt`)

### Frontend Requirements
- Node.js and npm
- Frontend dependencies (automatically installed from `package.json`)

## Features

### Automatic Setup
- Creates virtual environment if needed
- Installs Python dependencies automatically
- Installs Node.js dependencies automatically
- Creates PID files for process management

### Process Management
- Tracks process IDs for clean shutdown
- Graceful process termination
- Force kill if processes don't respond
- Health checks for services

### Logging
- Separate log files for each service
- Colored output for better readability
- Service status monitoring

### Error Handling
- Validates prerequisites before starting
- Provides helpful error messages
- Automatic cleanup on failure

## Log Files

Service logs are stored in `.pids/` directory:
- `backend.log` - Backend service logs
- `frontend_webpack.log` - Webpack dev server logs
- `frontend_server.log` - Express server logs

## Troubleshooting

### Services Won't Start
1. Check if ports are already in use:
   ```bash
   lsof -i :8000 -i :8080 -i :3000
   ```

2. Check log files in `.pids/` directory

3. Ensure virtual environment exists:
   ```bash
   python -m venv .venv
   ```

4. Manually install dependencies:
   ```bash
   source .venv/bin/activate
   pip install -r requirements.txt
   cd frontend && npm install
   ```

### Services Won't Stop
```bash
# Force stop all related processes
pkill -f uvicorn
pkill -f webpack
pkill -f nodemon
```

### Check Service Health
```bash
# Backend health
curl http://localhost:8000/health

# Frontend health
curl http://localhost:8080
curl http://localhost:3000/health
```

## Development Workflow

1. **Start development environment**:
   ```bash
   ./start.sh
   ```

2. **Check everything is running**:
   ```bash
   ./scripts/app_manager.sh status
   ```

3. **Access the application**:
   - Open http://localhost:8080 in your browser

4. **Stop when done**:
   ```bash
   ./stop.sh
   ```

## Production Notes

This script is designed for development use. For production deployment:
- Use proper process managers (systemd, supervisor, etc.)
- Configure reverse proxy (nginx, apache)
- Set up proper logging and monitoring
- Use production-ready database configurations