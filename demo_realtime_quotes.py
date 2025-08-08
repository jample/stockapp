#!/usr/bin/env python3
"""Demo script for testing realtime stock quotes functionality."""

import asyncio
import sys
import json
from datetime import datetime
from src.stock_analytics_app.services.realtime_stock_service import RealtimeStockService


def print_separator(title: str):
    """Print a formatted separator with title."""
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}")


def format_price_change(price_change: float, price_change_percent: float) -> str:
    """Format price change with color indicators."""
    if price_change is None or price_change_percent is None:
        return "N/A"
    
    sign = "+" if price_change >= 0 else ""
    return f"{sign}{price_change:.2f} ({sign}{price_change_percent:.2f}%)"


def print_quote_data(quote: dict):
    """Print formatted quote data."""
    symbol = quote.get('symbol', 'N/A')
    company_name = quote.get('company_name', 'N/A')
    current_price = quote.get('current_price')
    price_change = quote.get('price_change')
    price_change_percent = quote.get('price_change_percent')
    volume = quote.get('volume')
    market_cap = quote.get('market_cap')
    
    print(f"\n📈 {symbol} - {company_name}")
    print(f"   Current Price: ${current_price:.2f}" if current_price else "   Current Price: N/A")
    
    if price_change is not None and price_change_percent is not None:
        change_str = format_price_change(price_change, price_change_percent)
        print(f"   Change: {change_str}")
    
    if volume:
        print(f"   Volume: {volume:,}")
    
    if market_cap:
        print(f"   Market Cap: ${market_cap:,}")
    
    day_high = quote.get('day_high')
    day_low = quote.get('day_low')
    if day_high and day_low:
        print(f"   Day Range: ${day_low:.2f} - ${day_high:.2f}")
    
    exchange = quote.get('exchange')
    currency = quote.get('currency')
    if exchange or currency:
        print(f"   Exchange: {exchange or 'N/A'} | Currency: {currency or 'N/A'}")


async def main():
    """Main demo function."""
    print_separator("Realtime Stock Quotes Demo")
    
    # Initialize the realtime service
    realtime_service = RealtimeStockService(max_workers=10, timeout=30)
    
    # Test symbols
    test_symbols = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN", "META", "NVDA", "NFLX"]
    
    print(f"Testing realtime quotes for: {', '.join(test_symbols)}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Fetch realtime quotes
        print("\n🔄 Fetching realtime data...")
        quotes_data = realtime_service.get_realtime_quotes(test_symbols)
        
        print_separator("Fetch Results Summary")
        print(f"Total Symbols Requested: {quotes_data['total_symbols']}")
        print(f"Successful Fetches: {quotes_data['successful_fetches']}")
        print(f"Fetch Duration: {quotes_data['fetch_duration_seconds']} seconds")
        print(f"Timestamp: {quotes_data['timestamp']}")
        
        print_separator("Individual Stock Quotes")
        
        # Display successful quotes
        successful_quotes = [q for q in quotes_data['data'] if 'error' not in q]
        failed_quotes = [q for q in quotes_data['data'] if 'error' in q]
        
        for quote in successful_quotes:
            print_quote_data(quote)
        
        # Display failed quotes
        if failed_quotes:
            print_separator("Failed Fetches")
            for quote in failed_quotes:
                symbol = quote.get('symbol', 'Unknown')
                error = quote.get('error', 'Unknown error')
                print(f"❌ {symbol}: {error}")
        
        # Test with invalid symbols
        print_separator("Testing Invalid Symbols")
        invalid_symbols = ["INVALID", "FAKE123", "NOTREAL"]
        print(f"Testing with invalid symbols: {', '.join(invalid_symbols)}")
        
        invalid_quotes = realtime_service.get_realtime_quotes(invalid_symbols)
        print(f"Results: {invalid_quotes['successful_fetches']}/{invalid_quotes['total_symbols']} successful")
        
        for quote in invalid_quotes['data']:
            if 'error' in quote:
                print(f"❌ {quote['symbol']}: {quote['error']}")
            else:
                print(f"✅ {quote['symbol']}: Unexpected success")
        
        # Test market status
        print_separator("Market Status")
        market_status = realtime_service.get_market_status()
        print(f"Market State: {market_status.get('market_state', 'Unknown')}")
        print(f"Exchange Timezone: {market_status.get('exchange_timezone', 'Unknown')}")
        print(f"Timestamp: {market_status.get('timestamp', 'Unknown')}")
        
        print_separator("Demo Completed Successfully")
        
    except Exception as e:
        print(f"❌ Error during demo: {str(e)}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)