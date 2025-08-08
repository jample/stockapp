"""Stock data repository for MongoDB operations."""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from bson import ObjectId

from .base_repository import BaseRepository, RepositoryError
from ..models.stock_data import StockData, StockDataPoint, DataUpdateLog
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class StockRepository(BaseRepository[StockData]):
    """Repository for stock data operations."""
    
    def __init__(self):
        super().__init__(settings.mongodb_collection_stocks, StockData)

    async def find_by_symbol(self, symbol: str) -> Optional[StockData]:
        """Find stock data by symbol."""
        return await self.find_one({"symbol": symbol.upper()})

    async def find_symbols_like(self, query: str, limit: int = 10) -> List[str]:
        """Find stock symbols matching query for autocomplete."""
        try:
            collection = await self.async_collection()
            
            # Use regex for partial matching
            cursor = collection.find(
                {"symbol": {"$regex": f"^{query.upper()}", "$options": "i"}},
                {"symbol": 1, "company_name": 1}
            ).limit(limit)
            
            documents = await cursor.to_list(length=limit)
            return [doc["symbol"] for doc in documents]
            
        except Exception as e:
            logger.error(f"Error finding symbols like '{query}': {e}")
            raise RepositoryError(f"Failed to search symbols", e)

    async def get_stale_stocks(self, hours: int = 24) -> List[str]:
        """Get list of stock symbols that need data updates."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            collection = await self.async_collection()
            cursor = collection.find(
                {"last_updated": {"$lt": cutoff_time}},
                {"symbol": 1}
            )
            
            documents = await cursor.to_list(length=None)
            return [doc["symbol"] for doc in documents]
            
        except Exception as e:
            logger.error(f"Error finding stale stocks: {e}")
            raise RepositoryError(f"Failed to find stale stocks", e)

    async def update_stock_data(
        self, 
        symbol: str, 
        new_data_points: List[StockDataPoint],
        company_name: Optional[str] = None
    ) -> bool:
        """Update stock data with new data points."""
        try:
            existing_stock = await self.find_by_symbol(symbol)
            
            if existing_stock:
                # Merge new data points with existing ones
                existing_dates = {point.date for point in existing_stock.data}
                new_points = [point for point in new_data_points if point.date not in existing_dates]
                
                if new_points:
                    # Add new points and sort by date
                    all_data = existing_stock.data + new_points
                    all_data.sort(key=lambda x: x.date)
                    
                    update_dict = {
                        "data": [point.model_dump() for point in all_data],
                        "last_updated": datetime.utcnow()
                    }
                    
                    if company_name:
                        update_dict["company_name"] = company_name
                    
                    return await self.update_one({"symbol": symbol}, update_dict)
                return True  # No new data to add
            else:
                # Create new stock entry
                new_stock = StockData(
                    symbol=symbol,
                    company_name=company_name,
                    data=new_data_points
                )
                await self.create(new_stock)
                return True
                
        except Exception as e:
            logger.error(f"Error updating stock data for {symbol}: {e}")
            raise RepositoryError(f"Failed to update stock data for {symbol}", e)

    async def get_stock_data_range(
        self, 
        symbol: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[StockDataPoint]:
        """Get stock data points within date range."""
        try:
            stock = await self.find_by_symbol(symbol)
            if not stock:
                return []
            
            # Filter data points by date range
            filtered_data = [
                point for point in stock.data
                if start_date <= point.date <= end_date
            ]
            
            return sorted(filtered_data, key=lambda x: x.date)
            
        except Exception as e:
            logger.error(f"Error getting stock data range for {symbol}: {e}")
            raise RepositoryError(f"Failed to get stock data range for {symbol}", e)

    async def get_latest_data_point(self, symbol: str) -> Optional[StockDataPoint]:
        """Get the most recent data point for a stock."""
        try:
            stock = await self.find_by_symbol(symbol)
            if not stock or not stock.data:
                return None
            
            # Return the most recent data point
            return max(stock.data, key=lambda x: x.date)
            
        except Exception as e:
            logger.error(f"Error getting latest data point for {symbol}: {e}")
            raise RepositoryError(f"Failed to get latest data point for {symbol}", e)

    async def bulk_update_last_updated(self, symbols: List[str]) -> int:
        """Bulk update last_updated timestamp for multiple symbols."""
        try:
            collection = await self.async_collection()
            
            result = await collection.update_many(
                {"symbol": {"$in": [s.upper() for s in symbols]}},
                {"$set": {"last_updated": datetime.utcnow()}}
            )
            
            logger.info(f"Bulk updated {result.modified_count} stock records")
            return result.modified_count
            
        except Exception as e:
            logger.error(f"Error bulk updating stocks: {e}")
            raise RepositoryError(f"Failed to bulk update stocks", e)


class DataUpdateLogRepository(BaseRepository[DataUpdateLog]):
    """Repository for data update log operations."""
    
    def __init__(self):
        super().__init__(settings.mongodb_collection_logs, DataUpdateLog)

    async def create_log_entry(
        self,
        symbol: str,
        update_type: str,
        status: str = "started",
        data_source: str = "yahoo_finance"
    ) -> DataUpdateLog:
        """Create a new log entry for data update operation."""
        log_entry = DataUpdateLog(
            symbol=symbol.upper(),
            update_type=update_type,
            start_time=datetime.utcnow(),
            status=status,
            data_source=data_source
        )
        
        return await self.create(log_entry)

    async def complete_log_entry(
        self,
        log_id: ObjectId,
        status: str,
        records_updated: int = 0,
        error_message: Optional[str] = None
    ) -> bool:
        """Complete a log entry with final status."""
        update_dict = {
            "end_time": datetime.utcnow(),
            "status": status,
            "records_updated": records_updated
        }
        
        if error_message:
            update_dict["error_message"] = error_message
        
        return await self.update_by_id(log_id, update_dict)

    async def get_recent_logs(
        self, 
        symbol: Optional[str] = None, 
        hours: int = 24,
        limit: int = 100
    ) -> List[DataUpdateLog]:
        """Get recent update logs."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        filter_dict = {"start_time": {"$gte": cutoff_time}}
        if symbol:
            filter_dict["symbol"] = symbol.upper()
        
        return await self.find_many(
            filter_dict,
            limit=limit,
            sort=[("start_time", -1)]
        )

    async def get_failed_updates(self, hours: int = 24) -> List[DataUpdateLog]:
        """Get failed update attempts."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        return await self.find_many(
            {
                "status": "failed",
                "start_time": {"$gte": cutoff_time}
            },
            sort=[("start_time", -1)]
        )