# Realtime Stock Quotes API

## Overview

The Realtime Stock Quotes API provides current market data for multiple stock symbols in a single request. This endpoint fetches live stock prices, market data, and trading information using Yahoo Finance as the data source.

## Endpoint

```
GET /api/stocks/realtime
```

## Parameters

| Parameter | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `symbols` | string | Yes | Comma-separated list of stock symbols | `AAPL,GOOGL,MSFT,TSLA` |

### Parameter Details

- **symbols**: Stock symbols must be valid ticker symbols (e.g., AAPL, GOOGL, MSFT)
- Maximum 50 symbols per request
- Symbols are case-insensitive and will be converted to uppercase
- Invalid symbols will be processed but may return error information

## Request Examples

### Basic Request
```bash
curl "http://localhost:8000/api/stocks/realtime?symbols=AAPL,GOOGL,MSFT"
```

### Single Symbol
```bash
curl "http://localhost:8000/api/stocks/realtime?symbols=AAPL"
```

### Multiple Symbols
```bash
curl "http://localhost:8000/api/stocks/realtime?symbols=AAPL,GOOGL,MSFT,TSLA,AMZN,META,NVDA,NFLX"
```

## Response Format

### Success Response (200 OK)

```json
{
  "data": [
    {
      "symbol": "AAPL",
      "company_name": "Apple Inc.",
      "current_price": 203.34,
      "price_change": 0.04,
      "price_change_percent": 0.02,
      "volume": 1124546,
      "market_cap": 3017795436544,
      "pe_ratio": 30.6712,
      "day_high": 207.88,
      "day_low": 201.675,
      "fifty_two_week_high": 260.1,
      "fifty_two_week_low": 169.21,
      "currency": "USD",
      "exchange": "NMS",
      "market_state": "PREPRE",
      "timestamp": "2025-08-05T07:49:56.923530"
    }
  ],
  "timestamp": "2025-08-05T07:49:57.165245",
  "total_symbols": 1,
  "successful_fetches": 1,
  "fetch_duration_seconds": 2.21
}
```

### Response Fields

#### Root Level Fields
| Field | Type | Description |
|-------|------|-------------|
| `data` | array | Array of stock quote objects |
| `timestamp` | string | ISO timestamp when the response was generated |
| `total_symbols` | integer | Total number of symbols requested |
| `successful_fetches` | integer | Number of symbols successfully fetched |
| `fetch_duration_seconds` | number | Time taken to fetch all data in seconds |

#### Stock Quote Fields
| Field | Type | Description |
|-------|------|-------------|
| `symbol` | string | Stock ticker symbol |
| `company_name` | string | Full company name |
| `current_price` | number | Current stock price |
| `price_change` | number | Price change from previous close |
| `price_change_percent` | number | Percentage change from previous close |
| `volume` | integer | Trading volume |
| `market_cap` | integer | Market capitalization |
| `pe_ratio` | number | Price-to-earnings ratio |
| `day_high` | number | Highest price of the current trading day |
| `day_low` | number | Lowest price of the current trading day |
| `fifty_two_week_high` | number | 52-week high price |
| `fifty_two_week_low` | number | 52-week low price |
| `currency` | string | Trading currency (e.g., "USD") |
| `exchange` | string | Stock exchange code |
| `market_state` | string | Current market state (e.g., "OPEN", "CLOSED", "PREPRE") |
| `timestamp` | string | ISO timestamp when this quote was fetched |

### Error Response for Invalid Symbols

When a symbol cannot be fetched, it will be included in the response with an error field:

```json
{
  "data": [
    {
      "symbol": "INVALID",
      "error": "Failed to fetch data",
      "timestamp": "2025-08-05T07:49:56.923530"
    }
  ],
  "timestamp": "2025-08-05T07:49:57.165245",
  "total_symbols": 1,
  "successful_fetches": 0,
  "fetch_duration_seconds": 1.5
}
```

### Error Response (400 Bad Request)

```json
{
  "detail": {
    "error": {
      "code": "INVALID_SYMBOLS",
      "message": "No valid symbols provided",
      "details": "Please provide at least one valid stock symbol"
    }
  }
}
```

### Error Response (500 Internal Server Error)

```json
{
  "detail": {
    "error": {
      "code": "REALTIME_ERROR",
      "message": "Failed to fetch realtime quotes",
      "details": "Specific error message"
    }
  }
}
```

## Performance Characteristics

- **Concurrent Processing**: Uses ThreadPoolExecutor for parallel data fetching
- **Typical Response Time**: 1-3 seconds for 1-10 symbols
- **Rate**: Approximately 3-5 symbols per second
- **Timeout**: 30 seconds total request timeout
- **Rate Limiting**: Respects Yahoo Finance rate limits

## Market States

The `market_state` field can have the following values:

| State | Description |
|-------|-------------|
| `REGULAR` | Regular trading hours |
| `CLOSED` | Market is closed |
| `PRE` | Pre-market trading |
| `POST` | After-hours trading |
| `PREPRE` | Before pre-market |

## Usage Examples

### JavaScript/Frontend
```javascript
import { stockApi } from '../utils/apiUtils';

// Fetch realtime quotes
const symbols = ['AAPL', 'GOOGL', 'MSFT'];
try {
  const response = await stockApi.getRealtimeQuotes(symbols);
  console.log('Quotes:', response.data.data);
} catch (error) {
  console.error('Error:', error);
}
```

### Python
```python
import requests

response = requests.get(
    'http://localhost:8000/api/stocks/realtime',
    params={'symbols': 'AAPL,GOOGL,MSFT'}
)

if response.status_code == 200:
    data = response.json()
    for quote in data['data']:
        if 'error' not in quote:
            print(f"{quote['symbol']}: ${quote['current_price']:.2f}")
        else:
            print(f"{quote['symbol']}: {quote['error']}")
```

## Error Handling

The API implements comprehensive error handling:

1. **Invalid Symbols**: Returns error information in the quote object
2. **Network Issues**: Retries with exponential backoff
3. **Timeout**: Individual symbol timeouts to prevent blocking
4. **Rate Limiting**: Respects external API limits
5. **Validation**: Input validation for symbol format and count

## Best Practices

1. **Batch Requests**: Request multiple symbols in a single call rather than individual requests
2. **Error Handling**: Always check for error fields in individual quote objects
3. **Caching**: Consider caching results for a few seconds to avoid excessive requests
4. **Rate Limiting**: Don't make requests more frequently than every 10-30 seconds
5. **Symbol Validation**: Validate symbols on the client side when possible

## Frontend Integration

The realtime quotes functionality is integrated into the frontend application:

- **URL**: `http://localhost:8080/realtime`
- **Features**: 
  - Multi-symbol input
  - Auto-refresh capability
  - Responsive table display
  - Error handling and loading states
  - Real-time price change indicators

## Testing

Use the provided test scripts to verify functionality:

```bash
# Test the service directly
python demo_realtime_quotes.py

# Test the API endpoint
python test_realtime_api.py

# Comprehensive testing
python test_realtime_complete.py
```