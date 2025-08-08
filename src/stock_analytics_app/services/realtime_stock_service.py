"""Realtime stock data service using Yahoo Finance."""

import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

logger = logging.getLogger(__name__)


class RealtimeStockService:
    """Service for fetching realtime stock data from Yahoo Finance."""

    def __init__(self, max_workers: int = 10, timeout: int = 30):
        """
        Initialize realtime stock service.
        
        Args:
            max_workers: Maximum number of concurrent threads for fetching data
            timeout: Timeout in seconds for each stock fetch operation
        """
        self.max_workers = max_workers
        self.timeout = timeout

    def get_realtime_quotes(self, symbols: List[str]) -> Dict[str, Any]:
        """
        Get realtime quotes for multiple stock symbols.
        
        Args:
            symbols: List of stock symbols to fetch
            
        Returns:
            Dictionary containing realtime data for each symbol
        """
        if not symbols:
            return {"data": [], "timestamp": datetime.utcnow().isoformat(), "total_symbols": 0}

        # Clean and validate symbols
        clean_symbols = [symbol.upper().strip() for symbol in symbols if symbol.strip()]
        
        if not clean_symbols:
            return {"data": [], "timestamp": datetime.utcnow().isoformat(), "total_symbols": 0}

        logger.info(f"Fetching realtime data for {len(clean_symbols)} symbols: {clean_symbols}")
        
        start_time = time.time()
        results = []
        
        # Use ThreadPoolExecutor for concurrent fetching
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_symbol = {
                executor.submit(self._fetch_single_quote, symbol): symbol 
                for symbol in clean_symbols
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_symbol, timeout=self.timeout):
                symbol = future_to_symbol[future]
                try:
                    quote_data = future.result(timeout=5)  # Individual timeout
                    if quote_data:
                        results.append(quote_data)
                    else:
                        # Add error entry for failed symbol
                        results.append({
                            "symbol": symbol,
                            "error": "Failed to fetch data",
                            "timestamp": datetime.utcnow().isoformat()
                        })
                except Exception as e:
                    logger.error(f"Error fetching data for {symbol}: {str(e)}")
                    results.append({
                        "symbol": symbol,
                        "error": str(e),
                        "timestamp": datetime.utcnow().isoformat()
                    })

        end_time = time.time()
        fetch_duration = end_time - start_time
        
        logger.info(f"Completed fetching {len(results)} symbols in {fetch_duration:.2f} seconds")
        
        return {
            "data": results,
            "timestamp": datetime.utcnow().isoformat(),
            "total_symbols": len(clean_symbols),
            "successful_fetches": len([r for r in results if "error" not in r]),
            "fetch_duration_seconds": round(fetch_duration, 2)
        }

    def _fetch_single_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Fetch realtime quote for a single symbol.
        
        Args:
            symbol: Stock symbol to fetch
            
        Returns:
            Dictionary containing quote data or None if failed
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # Get current info (includes realtime data)
            info = ticker.info
            
            # Get recent price data (last few days to get current price)
            hist = ticker.history(period="5d", interval="1m")
            
            if hist.empty and not info:
                logger.warning(f"No data available for {symbol}")
                return None
            
            # Extract current price from the most recent data
            current_price = None
            current_volume = None
            price_change = None
            price_change_percent = None
            
            if not hist.empty:
                latest_data = hist.iloc[-1]
                current_price = float(latest_data['Close'])
                current_volume = int(latest_data['Volume'])
                
                # Calculate price change if we have enough data
                if len(hist) > 1:
                    previous_close = float(hist.iloc[-2]['Close'])
                    price_change = current_price - previous_close
                    price_change_percent = (price_change / previous_close) * 100
            
            # Fallback to info data if historical data is not available
            if current_price is None and info:
                current_price = info.get('currentPrice') or info.get('regularMarketPrice')
                current_volume = info.get('volume') or info.get('regularMarketVolume')
                price_change = info.get('regularMarketChange')
                price_change_percent = info.get('regularMarketChangePercent')
                if price_change_percent:
                    price_change_percent = price_change_percent * 100  # Convert to percentage
            
            # Build response data
            quote_data = {
                "symbol": symbol,
                "company_name": info.get('longName') or info.get('shortName'),
                "current_price": current_price,
                "price_change": price_change,
                "price_change_percent": round(price_change_percent, 2) if price_change_percent else None,
                "volume": current_volume,
                "market_cap": info.get('marketCap'),
                "pe_ratio": info.get('trailingPE'),
                "day_high": info.get('dayHigh') or info.get('regularMarketDayHigh'),
                "day_low": info.get('dayLow') or info.get('regularMarketDayLow'),
                "fifty_two_week_high": info.get('fiftyTwoWeekHigh'),
                "fifty_two_week_low": info.get('fiftyTwoWeekLow'),
                "currency": info.get('currency'),
                "exchange": info.get('exchange'),
                "market_state": info.get('marketState'),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Clean up None values and format numbers
            cleaned_data = {}
            for key, value in quote_data.items():
                if value is not None:
                    if isinstance(value, float):
                        cleaned_data[key] = round(value, 4)
                    else:
                        cleaned_data[key] = value
                else:
                    cleaned_data[key] = None
            
            return cleaned_data
            
        except Exception as e:
            logger.error(f"Error fetching quote for {symbol}: {str(e)}")
            return None

    def get_market_status(self) -> Dict[str, Any]:
        """
        Get current market status information.
        
        Returns:
            Dictionary containing market status information
        """
        try:
            # Use a major index to get market status
            spy = yf.Ticker("SPY")
            info = spy.info
            
            return {
                "market_state": info.get('marketState'),
                "exchange_timezone": info.get('exchangeTimezoneName'),
                "regular_market_time": info.get('regularMarketTime'),
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting market status: {str(e)}")
            return {
                "market_state": "unknown",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }