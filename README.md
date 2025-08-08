# Stock Analytics App

A comprehensive web-based stock analytics application that provides users with visual analysis and insights for stocks based on their input. The application uses a modern tech stack with Node.js for the frontend, Python for the backend API, and MongoDB for data storage.

## Features

- Interactive stock charts and visualizations
- Technical indicator analysis (MACD, RSI, Bollinger Bands, etc.)
- KPI analysis and reporting
- Real-time stock data integration
- Responsive web design

## Tech Stack

- **Backend**: Python with FastAPI
- **Frontend**: Node.js with React
- **Database**: MongoDB
- **Data Source**: Yahoo Finance API
- **Technical Analysis**: TA-Lib

## Getting Started

### Prerequisites

- Python 3.9+
- Node.js 16+
- MongoDB
- uv package manager

### Installation

1. Clone the repository
2. Set up Python environment: `uv venv && source .venv/bin/activate`
3. Install Python dependencies: `uv pip install -e .`
4. Install Node.js dependencies: `npm install`

### MongoDB Setup and Database Initialization

The application requires MongoDB for data storage and includes comprehensive setup scripts.

#### Quick Setup (Recommended)
```bash
# Complete database setup with sample data
./scripts/setup_database.sh

# Setup without sample data
./scripts/setup_database.sh setup --no-sample-data

# Clear all data and reinitialize
./scripts/setup_database.sh clear
```

#### Manual MongoDB Management
```bash
# Start MongoDB
./scripts/mongodb.sh start

# Check status
./scripts/mongodb.sh status

# Stop MongoDB
./scripts/mongodb.sh stop

# Restart MongoDB
./scripts/mongodb.sh restart
```

#### Database Schema and Sample Data
The setup script creates:
- **5 MongoDB collections** with proper indexes
- **Sample stock data** for AAPL, GOOGL, MSFT, TSLA, AMZN (30 days each)
- **Sample KPI analyses** with technical indicators
- **Sample user sessions** and preferences
- **Sample analysis cache** for performance testing

See [Database Schema Documentation](docs/database_schema.md) for detailed information.

#### Database Configuration
Default MongoDB settings:
- **Host**: localhost:27017
- **Database**: stock_analytics
- **Collections**: stocks, kpi_analysis, user_sessions, analysis, update_logs

Modify settings in `src/stock_analytics_app/config.py` if needed.

### Running the Application

1. **Setup database**: `./scripts/setup_database.sh`
2. **Start the backend**: `python -m src.stock_analytics_app.main`
3. **Access the API**: `http://localhost:8000`
4. **View API docs**: `http://localhost:8000/docs`

## Development

This project uses uv for Python dependency management and follows modern Python development practices.

## License

MIT License