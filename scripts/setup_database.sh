#!/bin/bash

# Database setup script for Stock Analytics App
# This script handles MongoDB installation, startup, and database initialization

set -e  # Exit on any error

echo "🚀 Stock Analytics Database Setup"
echo "================================="

# Check if MongoDB is running
check_mongodb() {
    if pgrep -f mongod > /dev/null; then
        echo "✅ MongoDB is running"
        return 0
    else
        echo "❌ MongoDB is not running"
        return 1
    fi
}

# Start MongoDB if not running
start_mongodb() {
    if ! check_mongodb; then
        echo "🔄 Starting MongoDB..."
        ./scripts/mongodb.sh start
        sleep 2
        
        if check_mongodb; then
            echo "✅ MongoDB started successfully"
        else
            echo "❌ Failed to start MongoDB"
            exit 1
        fi
    fi
}

# Initialize database with sample data
init_database() {
    echo "🗄️ Initializing database..."
    python scripts/init_database.py "$@"
}

# Main setup process
main() {
    echo "📋 Starting database setup process..."
    
    # Check if MongoDB binary exists
    if [ ! -f "/usr/local/mongodb/bin/mongod" ]; then
        echo "❌ MongoDB not found. Please install MongoDB first."
        echo "   You can use: brew install mongodb-community"
        echo "   Or follow the installation guide in README.md"
        exit 1
    fi
    
    # Start MongoDB
    start_mongodb
    
    # Initialize database
    init_database "$@"
    
    echo ""
    echo "🎉 Database setup completed successfully!"
    echo ""
    echo "📊 You can now:"
    echo "   - Start the application: python -m src.stock_analytics_app.main"
    echo "   - View API docs: http://localhost:8000/docs"
    echo "   - Manage MongoDB: ./scripts/mongodb.sh {start|stop|status}"
    echo ""
}

# Handle command line arguments
case "${1:-setup}" in
    setup)
        main "${@:2}"
        ;;
    clear)
        echo "⚠️ This will clear all data from the database!"
        read -p "Are you sure? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            start_mongodb
            init_database --clear
        else
            echo "❌ Operation cancelled"
        fi
        ;;
    help|--help|-h)
        echo "Usage: $0 [command] [options]"
        echo ""
        echo "Commands:"
        echo "  setup          Initialize database with sample data (default)"
        echo "  clear          Clear all data from database"
        echo "  help           Show this help message"
        echo ""
        echo "Options for setup:"
        echo "  --no-sample-data    Skip creating sample data"
        echo ""
        echo "Examples:"
        echo "  $0                           # Full setup with sample data"
        echo "  $0 setup --no-sample-data   # Setup without sample data"
        echo "  $0 clear                     # Clear all data"
        ;;
    *)
        echo "❌ Unknown command: $1"
        echo "Use '$0 help' for usage information"
        exit 1
        ;;
esac