# Database Schema Documentation

## Overview

The Stock Analytics App uses MongoDB as its primary database with the following collections:

- **stocks** - Stock price data and metadata
- **kpi_analysis** - Technical analysis and KPI calculations
- **user_sessions** - User session management and preferences
- **analysis** - Analysis result caching with TTL
- **update_logs** - Data update operation logs

## Collections

### stocks

Stores historical stock price data (OHLCV) and company metadata.

**Indexes:**
- `symbol` (unique) - Primary lookup by stock symbol
- `lastUpdated` - For finding stale data
- `symbol + data.date` (compound) - Efficient date range queries

**Schema:**
```javascript
{
  _id: ObjectId,
  symbol: String,           // Stock symbol (e.g., "AAPL")
  company_name: String,     // Company name (e.g., "Apple Inc.")
  data: [                   // Array of OHLCV data points
    {
      date: Date,
      open: Number,
      high: Number,
      low: Number,
      close: Number,
      volume: Number,
      adjusted_close: Number
    }
  ],
  last_updated: Date,
  source: String,           // Data source (e.g., "yahoo_finance")
  update_frequency: String, // Update frequency (e.g., "daily")
  data_quality: {
    completeness: Number,   // Percentage 0-100
    last_validation: Date,
    anomalies_detected: [String],
    missing_dates: [Date],
    outlier_count: Number
  },
  metadata: {
    currency: String,
    exchange: String,
    timezone: String,
    sector: String,
    industry: String,
    market_cap: Number
  }
}
```

### kpi_analysis

Stores technical analysis results and KPI calculations.

**Indexes:**
- `symbol + calculationDate` (compound) - Lookup by symbol and date
- `lastUpdated` - For finding stale analyses

**Schema:**
```javascript
{
  _id: ObjectId,
  symbol: String,
  calculation_date: Date,
  indicators: Object,       // Raw indicator calculations
  trend: {                  // Trend-based indicators
    sma_20: {
      value: Number,
      signal: String,
      interpretation: String
    },
    sma_50: Object,
    sma_200: Object,
    ema_12: Object,
    ema_26: Object,
    ema_50: Object,
    macd: {
      macd_line: Number,
      signal_line: Number,
      histogram: Number,
      signal: String,
      interpretation: String
    },
    bollinger_bands: {
      upper: Number,
      middle: Number,
      lower: Number,
      bandwidth: Number,
      percent_b: Number,
      signal: String,
      interpretation: String
    }
  },
  momentum: {               // Momentum-based indicators
    rsi: Object,
    stochastic: Object,
    williams_r: Object,
    cci: Object
  },
  volume: {                 // Volume-based indicators
    obv: {
      value: Number,
      trend: String,
      interpretation: String
    },
    volume_sma: Object,
    vwap: Object
  },
  overall_signal: String,   // "strong_buy", "buy", "hold", "sell", "strong_sell"
  confidence_score: Number, // 0-100
  recommendations: [String],
  calculation_params: {
    periods: Object,        // Period settings for indicators
    custom_settings: Object
  },
  last_updated: Date
}
```

### user_sessions

Manages user sessions, search history, and preferences.

**Indexes:**
- `sessionId` (unique) - Primary session lookup
- `lastActive` - For session cleanup

**Schema:**
```javascript
{
  _id: ObjectId,
  session_id: String,       // Unique session identifier
  search_history: [String], // Recent stock symbol searches
  preferences: {
    default_period: String, // "1d", "5d", "1mo", etc.
    chart_type: String,     // "line", "candlestick"
    theme: String,          // "light", "dark"
    default_indicators: [String],
    auto_refresh: Boolean,
    notifications_enabled: Boolean
  },
  created_at: Date,
  last_active: Date,
  ip_address: String,
  user_agent: String,
  is_active: Boolean
}
```

### analysis (Cache)

Caches analysis results with TTL for performance optimization.

**Indexes:**
- `symbol + analysisType` (compound) - Cache lookup
- `expiresAt` (TTL) - Automatic expiration

**Schema:**
```javascript
{
  _id: ObjectId,
  symbol: String,
  analysis_type: String,    // "price-trends", "volume-analysis", "technical-indicators", "kpi"
  period: String,           // "1d", "5d", "1mo", etc.
  data: Object,             // Cached analysis data
  generated_at: Date,
  expires_at: Date,         // TTL expiration
  cache_key: String,        // Unique cache key
  data_size: Number,        // Size in bytes
  hit_count: Number,        // Access counter
  last_accessed: Date
}
```

### update_logs

Tracks data update operations for monitoring and debugging.

**Indexes:**
- `symbol + startTime` (compound) - Lookup by symbol and time
- `status` - Filter by operation status

**Schema:**
```javascript
{
  _id: ObjectId,
  symbol: String,
  update_type: String,      // "daily", "manual", "backfill"
  start_time: Date,
  end_time: Date,
  status: String,           // "success", "failed", "partial"
  records_updated: Number,
  data_source: String,      // "yahoo_finance"
  error_message: String,
  retry_count: Number
}
```

## Sample Data

The database initialization script creates sample data for development:

### Sample Stocks
- **AAPL** - Apple Inc. (30 days of data)
- **GOOGL** - Alphabet Inc. (30 days of data)
- **MSFT** - Microsoft Corporation (30 days of data)
- **TSLA** - Tesla, Inc. (30 days of data)
- **AMZN** - Amazon.com, Inc. (30 days of data)

### Sample KPI Analyses
- Complete technical analysis for each sample stock
- RSI, MACD, Bollinger Bands, and volume indicators
- Overall trading signals and confidence scores
- Actionable recommendations

### Sample User Sessions
- Demo user sessions with search history
- Different preference configurations
- Light/dark theme examples

### Sample Cache Entries
- Technical indicator cache for AAPL
- KPI analysis cache for GOOGL
- Performance optimization examples

## Database Management

### Initialization
```bash
# Full setup with sample data
./scripts/setup_database.sh

# Setup without sample data
./scripts/setup_database.sh setup --no-sample-data

# Clear all data and reinitialize
./scripts/setup_database.sh clear
```

### MongoDB Management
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

### Direct Database Access
```bash
# Connect to MongoDB shell (if mongosh is installed)
mongosh mongodb://localhost:27017/stock_analytics

# View collections
show collections

# Query examples
db.stocks.find({symbol: "AAPL"})
db.kpi_analysis.find({symbol: "AAPL"}).sort({calculation_date: -1}).limit(1)
db.analysis.find({symbol: "AAPL", analysis_type: "technical-indicators"})
```

## Performance Considerations

### Indexing Strategy
- All collections have appropriate indexes for common query patterns
- Compound indexes optimize multi-field queries
- TTL indexes automatically clean up expired cache entries

### Data Retention
- Stock data: Indefinite retention
- KPI analyses: 90-day retention (configurable)
- User sessions: 30-day cleanup of inactive sessions
- Cache entries: 24-hour TTL (configurable)
- Update logs: 30-day retention

### Caching Strategy
- Frequently accessed KPI calculations are cached
- Cache hit tracking for performance monitoring
- Intelligent cache invalidation on data updates
- Configurable TTL based on data volatility

## Backup and Recovery

### Backup Commands
```bash
# Backup entire database
mongodump --host localhost:27017 --db stock_analytics --out backup/

# Backup specific collection
mongodump --host localhost:27017 --db stock_analytics --collection stocks --out backup/

# Restore database
mongorestore --host localhost:27017 --db stock_analytics backup/stock_analytics/
```

### Data Migration
The database schema is designed to be forward-compatible with additional fields. New fields can be added without breaking existing functionality.