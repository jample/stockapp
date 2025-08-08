"""Yahoo Finance data fetcher service for stock data retrieval."""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
import yfinance as yf
import pandas as pd
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, PyMongoError

from ..models.stock_data import StockData, StockDataPoint, StockMetadata, DataUpdateLog
from ..services.data_validator import DataValidator
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class YahooFinanceFetcher:
    """Service for fetching stock data from Yahoo Finance."""

    def __init__(self, db: Database, validator: Optional[DataValidator] = None):
        """
        Initialize Yahoo Finance fetcher.
        
        Args:
            db: MongoDB database instance
            validator: Data validator instance
        """
        self.db = db
        self.validator = validator or DataValidator()
        self.stocks_collection = db[settings.mongodb_collection_stocks]
        self.logs_collection = db[settings.mongodb_collection_logs]

    def fetch_stock_data(self, symbol: str, period: str = "1y", 
                        validate: bool = True) -> Optional[StockData]:
        """
        Fetch stock data from Yahoo Finance.
        
        Args:
            symbol: Stock symbol to fetch
            period: Time period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
            validate: Whether to validate the fetched data
            
        Returns:
            StockData object or None if fetch failed
        """
        log_entry = DataUpdateLog(
            symbol=symbol.upper(),
            update_type="manual",
            start_time=datetime.utcnow(),
            status="in_progress",
            data_source="yahoo_finance"
        )

        try:
            logger.info(f"Fetching data for {symbol} with period {period}")
            
            # Create yfinance ticker
            ticker = yf.Ticker(symbol)
            
            # Fetch historical data
            hist_data = ticker.history(period=period, auto_adjust=True, prepost=True)
            
            if hist_data.empty:
                logger.warning(f"No data found for symbol {symbol}")
                log_entry.status = "failed"
                log_entry.error_message = "No data found"
                log_entry.end_time = datetime.utcnow()
                self._save_log(log_entry)
                return None

            # Get company info
            company_info = self._get_company_info(ticker)
            
            # Convert to StockDataPoint objects
            data_points = self._convert_to_data_points(hist_data)
            
            # Create StockData object
            stock_data = StockData(
                symbol=symbol.upper(),
                company_name=company_info.get("longName"),
                data=data_points,
                last_updated=datetime.utcnow(),
                source="yahoo_finance",
                metadata=StockMetadata(
                    currency=company_info.get("currency"),
                    exchange=company_info.get("exchange"),
                    timezone=company_info.get("exchangeTimezoneName"),
                    sector=company_info.get("sector"),
                    industry=company_info.get("industry"),
                    market_cap=company_info.get("marketCap")
                )
            )

            # Validate data if requested
            if validate:
                stock_data.data_quality = self.validator.validate_data_points(data_points)
                logger.info(f"Data validation completed for {symbol}. "
                          f"Completeness: {stock_data.data_quality.completeness:.1f}%")

            # Log successful fetch
            log_entry.status = "success"
            log_entry.records_updated = len(data_points)
            log_entry.end_time = datetime.utcnow()
            self._save_log(log_entry)

            logger.info(f"Successfully fetched {len(data_points)} data points for {symbol}")
            return stock_data

        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {str(e)}")
            log_entry.status = "failed"
            log_entry.error_message = str(e)
            log_entry.end_time = datetime.utcnow()
            self._save_log(log_entry)
            return None

    def save_stock_data(self, stock_data: StockData) -> bool:
        """
        Save stock data to MongoDB.
        
        Args:
            stock_data: StockData object to save
            
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            # Convert to dict and remove _id if present to avoid conflicts
            data_dict = stock_data.to_dict()
            data_dict.pop('_id', None)  # Remove _id field if it exists
            
            # Use upsert to update existing or insert new
            result = self.stocks_collection.replace_one(
                {"symbol": stock_data.symbol},
                data_dict,
                upsert=True
            )
            
            if result.upserted_id or result.modified_count > 0:
                logger.info(f"Successfully saved data for {stock_data.symbol}")
                return True
            else:
                logger.warning(f"No changes made when saving {stock_data.symbol}")
                return False

        except PyMongoError as e:
            logger.error(f"Error saving data for {stock_data.symbol}: {str(e)}")
            return False

    def get_stock_data(self, symbol: str) -> Optional[StockData]:
        """
        Retrieve stock data from MongoDB.
        
        Args:
            symbol: Stock symbol to retrieve
            
        Returns:
            StockData object or None if not found
        """
        try:
            doc = self.stocks_collection.find_one({"symbol": symbol.upper()})
            if doc:
                return StockData.from_dict(doc)
            return None

        except PyMongoError as e:
            logger.error(f"Error retrieving data for {symbol}: {str(e)}")
            return None

    def fetch_and_save(self, symbol: str, period: str = "1y") -> bool:
        """
        Fetch stock data from Yahoo Finance and save to MongoDB.
        
        Args:
            symbol: Stock symbol to fetch and save
            period: Time period to fetch
            
        Returns:
            True if successful, False otherwise
        """
        stock_data = self.fetch_stock_data(symbol, period)
        if stock_data:
            return self.save_stock_data(stock_data)
        return False

    def update_stock_data(self, symbol: str, force: bool = False) -> bool:
        """
        Update stock data if it's stale or force update.
        
        Args:
            symbol: Stock symbol to update
            force: Force update even if data is fresh
            
        Returns:
            True if updated, False otherwise
        """
        existing_data = self.get_stock_data(symbol)
        
        # Check if update is needed
        if not force and existing_data:
            if self.validator.check_data_freshness(existing_data.last_updated):
                logger.info(f"Data for {symbol} is fresh, skipping update")
                return True

        logger.info(f"Updating data for {symbol}")
        return self.fetch_and_save(symbol)

    def get_available_symbols(self) -> List[str]:
        """
        Get list of available stock symbols in the database.
        
        Returns:
            List of stock symbols
        """
        try:
            symbols = self.stocks_collection.distinct("symbol")
            return sorted(symbols)

        except PyMongoError as e:
            logger.error(f"Error retrieving available symbols: {str(e)}")
            return []

    def search_symbols(self, query: str, limit: int = 10) -> List[Dict[str, str]]:
        """
        Search for stock symbols matching the query.
        
        Args:
            query: Search query
            limit: Maximum number of results
            
        Returns:
            List of matching symbols with company names
        """
        try:
            # Search in both symbol and company name
            regex_pattern = {"$regex": query, "$options": "i"}
            cursor = self.stocks_collection.find(
                {
                    "$or": [
                        {"symbol": regex_pattern},
                        {"company_name": regex_pattern}
                    ]
                },
                {"symbol": 1, "company_name": 1, "_id": 0}
            ).limit(limit)

            results = []
            for doc in cursor:
                results.append({
                    "symbol": doc["symbol"],
                    "company_name": doc.get("company_name", "")
                })

            return results

        except PyMongoError as e:
            logger.error(f"Error searching symbols: {str(e)}")
            return []

    def _convert_to_data_points(self, hist_data: pd.DataFrame) -> List[StockDataPoint]:
        """Convert pandas DataFrame to StockDataPoint objects."""
        data_points = []
        
        for index, row in hist_data.iterrows():
            try:
                data_point = StockDataPoint(
                    date=index.to_pydatetime(),
                    open=float(row['Open']),
                    high=float(row['High']),
                    low=float(row['Low']),
                    close=float(row['Close']),
                    volume=int(row['Volume']),
                    adjusted_close=float(row['Close'])  # Auto-adjusted is already applied
                )
                data_points.append(data_point)
                
            except (ValueError, KeyError) as e:
                logger.warning(f"Skipping invalid data point at {index}: {str(e)}")
                continue

        return data_points

    def _get_company_info(self, ticker: yf.Ticker) -> Dict[str, Any]:
        """Get company information from Yahoo Finance."""
        try:
            info = ticker.info
            return {
                "longName": info.get("longName"),
                "currency": info.get("currency"),
                "exchange": info.get("exchange"),
                "exchangeTimezoneName": info.get("exchangeTimezoneName"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "marketCap": info.get("marketCap")
            }
        except Exception as e:
            logger.warning(f"Could not fetch company info: {str(e)}")
            return {}

    def _save_log(self, log_entry: DataUpdateLog) -> None:
        """Save update log entry to MongoDB."""
        try:
            self.logs_collection.insert_one(log_entry.to_dict())
        except PyMongoError as e:
            logger.error(f"Error saving log entry: {str(e)}")

    def get_data_summary(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get summary statistics for a stock.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Summary statistics or None if not found
        """
        stock_data = self.get_stock_data(symbol)
        if not stock_data:
            return None

        summary = self.validator.get_data_summary(stock_data.data)
        summary.update({
            "symbol": stock_data.symbol,
            "company_name": stock_data.company_name,
            "last_updated": stock_data.last_updated.isoformat(),
            "data_quality": stock_data.data_quality.dict(),
            "metadata": stock_data.metadata.dict()
        })

        return summary

    def validate_symbol(self, symbol: str) -> bool:
        """
        Validate if a symbol exists on Yahoo Finance.
        
        Args:
            symbol: Stock symbol to validate
            
        Returns:
            True if symbol exists, False otherwise
        """
        try:
            ticker = yf.Ticker(symbol)
            # Try to get basic info
            info = ticker.info
            return bool(info and info.get("symbol"))
            
        except Exception:
            return False