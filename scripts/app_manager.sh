#!/bin/bash

# Stock Analytics Application Manager
# Usage: ./scripts/app_manager.sh [start|stop|restart|status] [backend|frontend|all]

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_PORT=8000
FRONTEND_DEV_PORT=8080
FRONTEND_SERVER_PORT=3000
VENV_PATH="$PROJECT_ROOT/.venv"
PID_DIR="$PROJECT_ROOT/.pids"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Create PID directory if it doesn't exist
mkdir -p "$PID_DIR"

# Function to check if a process is running
is_running() {
    local pid_file="$1"
    if [[ -f "$pid_file" ]]; then
        local pid=$(cat "$pid_file")
        if kill -0 "$pid" 2>/dev/null; then
            return 0
        else
            rm -f "$pid_file"
            return 1
        fi
    fi
    return 1
}

# Function to wait for service to be ready
wait_for_service() {
    local url="$1"
    local service_name="$2"
    local max_attempts=30
    local attempt=1
    
    log_info "Waiting for $service_name to be ready..."
    
    while [[ $attempt -le $max_attempts ]]; do
        if curl -s "$url" > /dev/null 2>&1; then
            log_success "$service_name is ready!"
            return 0
        fi
        
        echo -n "."
        sleep 1
        ((attempt++))
    done
    
    log_error "$service_name failed to start within $max_attempts seconds"
    return 1
}

# Backend functions
start_backend() {
    local pid_file="$PID_DIR/backend.pid"
    
    if is_running "$pid_file"; then
        log_warning "Backend is already running (PID: $(cat "$pid_file"))"
        return 0
    fi
    
    log_info "Starting backend server..."
    
    # Check if virtual environment exists
    if [[ ! -d "$VENV_PATH" ]]; then
        log_error "Virtual environment not found at $VENV_PATH"
        log_info "Please create it with: python -m venv .venv"
        return 1
    fi
    
    # Activate virtual environment and start backend
    cd "$PROJECT_ROOT"
    source "$VENV_PATH/bin/activate"
    
    # Check if required packages are installed
    if ! python -c "import uvicorn" 2>/dev/null; then
        log_error "uvicorn not found. Installing dependencies..."
        pip install -r requirements.txt || {
            log_error "Failed to install dependencies"
            return 1
        }
    fi
    
    # Start backend in background
    nohup "$VENV_PATH/bin/python" -m uvicorn src.stock_analytics_app.main:app \
        --host 0.0.0.0 \
        --port $BACKEND_PORT \
        --reload \
        > "$PID_DIR/backend.log" 2>&1 &
    
    echo $! > "$pid_file"
    
    # Wait for backend to be ready
    if wait_for_service "http://localhost:$BACKEND_PORT/health" "Backend"; then
        log_success "Backend started successfully (PID: $(cat "$pid_file"))"
        log_info "Backend API: http://localhost:$BACKEND_PORT"
        log_info "API Docs: http://localhost:$BACKEND_PORT/docs"
    else
        stop_backend
        return 1
    fi
}

stop_backend() {
    local pid_file="$PID_DIR/backend.pid"
    
    if is_running "$pid_file"; then
        local pid=$(cat "$pid_file")
        log_info "Stopping backend server (PID: $pid)..."
        
        kill "$pid" 2>/dev/null || true
        
        # Wait for process to stop
        local attempts=10
        while [[ $attempts -gt 0 ]] && kill -0 "$pid" 2>/dev/null; do
            sleep 1
            ((attempts--))
        done
        
        if kill -0 "$pid" 2>/dev/null; then
            log_warning "Force killing backend process..."
            kill -9 "$pid" 2>/dev/null || true
        fi
        
        rm -f "$pid_file"
        log_success "Backend stopped"
    else
        log_warning "Backend is not running"
    fi
}

# Frontend functions
start_frontend() {
    local webpack_pid_file="$PID_DIR/frontend_webpack.pid"
    local server_pid_file="$PID_DIR/frontend_server.pid"
    
    if is_running "$webpack_pid_file" && is_running "$server_pid_file"; then
        log_warning "Frontend is already running"
        log_info "Webpack Dev Server PID: $(cat "$webpack_pid_file")"
        log_info "Express Server PID: $(cat "$server_pid_file")"
        return 0
    fi
    
    log_info "Starting frontend services..."
    
    cd "$PROJECT_ROOT/frontend"
    
    # Check if node_modules exists
    if [[ ! -d "node_modules" ]]; then
        log_info "Installing frontend dependencies..."
        npm install || {
            log_error "Failed to install frontend dependencies"
            return 1
        }
    fi
    
    # Start webpack dev server
    log_info "Starting webpack dev server..."
    nohup npm run client:dev > "$PID_DIR/frontend_webpack.log" 2>&1 &
    echo $! > "$webpack_pid_file"
    
    # Start express server for API proxying
    log_info "Starting express server..."
    nohup npm run server:dev > "$PID_DIR/frontend_server.log" 2>&1 &
    echo $! > "$server_pid_file"
    
    # Wait for services to be ready
    if wait_for_service "http://localhost:$FRONTEND_DEV_PORT" "Webpack Dev Server"; then
        log_success "Webpack Dev Server started (PID: $(cat "$webpack_pid_file"))"
    else
        stop_frontend
        return 1
    fi
    
    if wait_for_service "http://localhost:$FRONTEND_SERVER_PORT/health" "Express Server"; then
        log_success "Express Server started (PID: $(cat "$server_pid_file"))"
    else
        stop_frontend
        return 1
    fi
    
    log_success "Frontend started successfully"
    log_info "Frontend App: http://localhost:$FRONTEND_DEV_PORT"
    log_info "Express Server: http://localhost:$FRONTEND_SERVER_PORT"
}

stop_frontend() {
    local webpack_pid_file="$PID_DIR/frontend_webpack.pid"
    local server_pid_file="$PID_DIR/frontend_server.pid"
    
    # Stop webpack dev server
    if is_running "$webpack_pid_file"; then
        local pid=$(cat "$webpack_pid_file")
        log_info "Stopping webpack dev server (PID: $pid)..."
        kill "$pid" 2>/dev/null || true
        rm -f "$webpack_pid_file"
    fi
    
    # Stop express server
    if is_running "$server_pid_file"; then
        local pid=$(cat "$server_pid_file")
        log_info "Stopping express server (PID: $pid)..."
        kill "$pid" 2>/dev/null || true
        rm -f "$server_pid_file"
    fi
    
    # Kill any remaining npm/node processes related to our project
    pkill -f "webpack.*serve" 2>/dev/null || true
    pkill -f "nodemon.*server.js" 2>/dev/null || true
    
    log_success "Frontend stopped"
}

# Status functions
status_backend() {
    local pid_file="$PID_DIR/backend.pid"
    
    if is_running "$pid_file"; then
        local pid=$(cat "$pid_file")
        log_success "Backend is running (PID: $pid)"
        log_info "API: http://localhost:$BACKEND_PORT"
        log_info "Docs: http://localhost:$BACKEND_PORT/docs"
        
        # Check if service is responding
        if curl -s "http://localhost:$BACKEND_PORT/health" > /dev/null; then
            log_success "Backend is responding to requests"
        else
            log_warning "Backend process is running but not responding"
        fi
    else
        log_warning "Backend is not running"
    fi
}

status_frontend() {
    local webpack_pid_file="$PID_DIR/frontend_webpack.pid"
    local server_pid_file="$PID_DIR/frontend_server.pid"
    
    local webpack_running=false
    local server_running=false
    
    if is_running "$webpack_pid_file"; then
        local pid=$(cat "$webpack_pid_file")
        log_success "Webpack Dev Server is running (PID: $pid)"
        log_info "App: http://localhost:$FRONTEND_DEV_PORT"
        webpack_running=true
    else
        log_warning "Webpack Dev Server is not running"
    fi
    
    if is_running "$server_pid_file"; then
        local pid=$(cat "$server_pid_file")
        log_success "Express Server is running (PID: $pid)"
        log_info "Server: http://localhost:$FRONTEND_SERVER_PORT"
        server_running=true
    else
        log_warning "Express Server is not running"
    fi
    
    if [[ "$webpack_running" == true && "$server_running" == true ]]; then
        # Check if services are responding
        if curl -s "http://localhost:$FRONTEND_DEV_PORT" > /dev/null; then
            log_success "Frontend is responding to requests"
        else
            log_warning "Frontend processes are running but not responding"
        fi
    fi
}

# Main command handlers
start_all() {
    log_info "Starting all services..."
    start_backend
    start_frontend
    log_success "All services started!"
    echo
    log_info "Access your application at: http://localhost:$FRONTEND_DEV_PORT"
}

stop_all() {
    log_info "Stopping all services..."
    stop_frontend
    stop_backend
    log_success "All services stopped!"
}

restart_all() {
    log_info "Restarting all services..."
    stop_all
    sleep 2
    start_all
}

status_all() {
    log_info "Service Status:"
    echo "=================="
    status_backend
    echo
    status_frontend
}

# Main script logic
case "${1:-}" in
    start)
        case "${2:-all}" in
            backend) start_backend ;;
            frontend) start_frontend ;;
            all) start_all ;;
            *) log_error "Invalid service: $2. Use: backend, frontend, or all" ;;
        esac
        ;;
    stop)
        case "${2:-all}" in
            backend) stop_backend ;;
            frontend) stop_frontend ;;
            all) stop_all ;;
            *) log_error "Invalid service: $2. Use: backend, frontend, or all" ;;
        esac
        ;;
    restart)
        case "${2:-all}" in
            backend) stop_backend; sleep 1; start_backend ;;
            frontend) stop_frontend; sleep 1; start_frontend ;;
            all) restart_all ;;
            *) log_error "Invalid service: $2. Use: backend, frontend, or all" ;;
        esac
        ;;
    status)
        case "${2:-all}" in
            backend) status_backend ;;
            frontend) status_frontend ;;
            all) status_all ;;
            *) log_error "Invalid service: $2. Use: backend, frontend, or all" ;;
        esac
        ;;
    *)
        echo "Stock Analytics Application Manager"
        echo "Usage: $0 [start|stop|restart|status] [backend|frontend|all]"
        echo
        echo "Commands:"
        echo "  start    - Start services"
        echo "  stop     - Stop services"
        echo "  restart  - Restart services"
        echo "  status   - Show service status"
        echo
        echo "Services:"
        echo "  backend  - Python FastAPI backend (port $BACKEND_PORT)"
        echo "  frontend - React frontend (port $FRONTEND_DEV_PORT)"
        echo "  all      - All services (default)"
        echo
        echo "Examples:"
        echo "  $0 start              # Start all services"
        echo "  $0 start backend      # Start only backend"
        echo "  $0 stop frontend      # Stop only frontend"
        echo "  $0 restart all        # Restart all services"
        echo "  $0 status             # Show status of all services"
        exit 1
        ;;
esac