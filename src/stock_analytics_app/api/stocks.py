"""Stock data API endpoints."""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Request, Depends
from pydantic import BaseModel

from ..services.yahoo_finance_fetcher import YahooFinanceFetcher
from ..services.data_validator import DataValidator
from ..services.realtime_stock_service import RealtimeStockService
from ..database import get_sync_database

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stocks", tags=["stocks"])


class StockSearchResult(BaseModel):
    """Stock search result model."""
    symbol: str
    company_name: str


class StockDataResponse(BaseModel):
    """Stock data response model."""
    symbol: str
    company_name: Optional[str]
    data: List[Dict[str, Any]]
    last_updated: datetime
    data_quality: Dict[str, Any]
    metadata: Dict[str, Any]


class RefreshResponse(BaseModel):
    """Stock refresh response model."""
    symbol: str
    success: bool
    message: str
    records_updated: int
    last_updated: Optional[datetime]


class RealtimeQuoteResponse(BaseModel):
    """Realtime quote response model."""
    data: List[Dict[str, Any]]
    timestamp: str
    total_symbols: int
    successful_fetches: int
    fetch_duration_seconds: float


def get_yahoo_fetcher(request: Request) -> YahooFinanceFetcher:
    """Dependency to get Yahoo Finance fetcher."""
    db = get_sync_database()
    validator = DataValidator()
    return YahooFinanceFetcher(db, validator)


def get_realtime_service() -> RealtimeStockService:
    """Dependency to get realtime stock service."""
    return RealtimeStockService(max_workers=10, timeout=30)


@router.get("/search", response_model=List[StockSearchResult])
async def search_stocks(
    query: str = Query(..., min_length=1, max_length=50, description="Search query for stock symbols"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results"),
    fetcher: YahooFinanceFetcher = Depends(get_yahoo_fetcher)
) -> List[StockSearchResult]:
    """
    Search for stock symbols with autocomplete functionality.
    
    Args:
        query: Search query string
        limit: Maximum number of results to return
        fetcher: Yahoo Finance fetcher dependency
        
    Returns:
        List of matching stock symbols with company names
    """
    try:
        logger.info(f"Searching stocks with query: {query}")
        
        # Search in database first
        results = fetcher.search_symbols(query.upper(), limit)
        
        # Convert to response model
        search_results = [
            StockSearchResult(
                symbol=result["symbol"],
                company_name=result["company_name"] or ""
            )
            for result in results
        ]
        
        logger.info(f"Found {len(search_results)} results for query: {query}")
        return search_results
        
    except Exception as e:
        logger.error(f"Error searching stocks: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "SEARCH_ERROR",
                    "message": "Failed to search stocks",
                    "details": str(e)
                }
            }
        )


@router.get("/{symbol}/data", response_model=StockDataResponse)
async def get_stock_data(
    symbol: str,
    period: str = Query("1y", description="Time period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)"),
    force_refresh: bool = Query(False, description="Force refresh data from source"),
    fetcher: YahooFinanceFetcher = Depends(get_yahoo_fetcher)
) -> StockDataResponse:
    """
    Get historical stock data for a symbol.
    
    Args:
        symbol: Stock symbol to retrieve
        period: Time period for historical data
        force_refresh: Whether to force refresh from data source
        fetcher: Yahoo Finance fetcher dependency
        
    Returns:
        Historical stock data with metadata
    """
    try:
        symbol = symbol.upper()
        logger.info(f"Getting stock data for {symbol} with period {period}")
        
        # Check if we need to fetch/update data
        existing_data = fetcher.get_stock_data(symbol)
        
        if not existing_data or force_refresh:
            # Fetch fresh data
            logger.info(f"Fetching fresh data for {symbol}")
            success = fetcher.fetch_and_save(symbol, period)
            
            if not success:
                # Try to validate symbol first
                if not fetcher.validate_symbol(symbol):
                    raise HTTPException(
                        status_code=404,
                        detail={
                            "error": {
                                "code": "INVALID_SYMBOL",
                                "message": f"Stock symbol '{symbol}' not found",
                                "details": "Please check the symbol and try again"
                            }
                        }
                    )
                else:
                    raise HTTPException(
                        status_code=500,
                        detail={
                            "error": {
                                "code": "FETCH_ERROR",
                                "message": f"Failed to fetch data for {symbol}",
                                "details": "Data source may be temporarily unavailable"
                            }
                        }
                    )
            
            # Get the updated data
            existing_data = fetcher.get_stock_data(symbol)
        
        elif existing_data:
            # Check if data needs updating (older than 1 day)
            validator = DataValidator()
            if not validator.check_data_freshness(existing_data.last_updated):
                logger.info(f"Data for {symbol} is stale, updating...")
                fetcher.update_stock_data(symbol)
                existing_data = fetcher.get_stock_data(symbol)
        
        if not existing_data:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "DATA_NOT_FOUND",
                        "message": f"No data available for symbol '{symbol}'",
                        "details": "Symbol may not exist or data may be unavailable"
                    }
                }
            )
        
        # Convert data points to dictionaries
        data_points = []
        for point in existing_data.data:
            data_points.append({
                "date": point.date.isoformat(),
                "open": point.open,
                "high": point.high,
                "low": point.low,
                "close": point.close,
                "volume": point.volume,
                "adjusted_close": point.adjusted_close
            })
        
        response = StockDataResponse(
            symbol=existing_data.symbol,
            company_name=existing_data.company_name,
            data=data_points,
            last_updated=existing_data.last_updated,
            data_quality=existing_data.data_quality.model_dump(),
            metadata=existing_data.metadata.model_dump()
        )
        
        logger.info(f"Successfully retrieved {len(data_points)} data points for {symbol}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting stock data for {symbol}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Internal server error while retrieving stock data",
                    "details": str(e)
                }
            }
        )


@router.post("/{symbol}/refresh", response_model=RefreshResponse)
async def refresh_stock_data(
    symbol: str,
    period: str = Query("1y", description="Time period to refresh"),
    fetcher: YahooFinanceFetcher = Depends(get_yahoo_fetcher)
) -> RefreshResponse:
    """
    Manually trigger data refresh for a specific stock symbol.
    
    Args:
        symbol: Stock symbol to refresh
        period: Time period for data refresh
        fetcher: Yahoo Finance fetcher dependency
        
    Returns:
        Refresh operation result
    """
    try:
        symbol = symbol.upper()
        logger.info(f"Manual refresh requested for {symbol}")
        
        # Validate symbol first
        if not fetcher.validate_symbol(symbol):
            return RefreshResponse(
                symbol=symbol,
                success=False,
                message=f"Invalid stock symbol: {symbol}",
                records_updated=0,
                last_updated=None
            )
        
        # Fetch fresh data
        stock_data = fetcher.fetch_stock_data(symbol, period, validate=True)
        
        if not stock_data:
            return RefreshResponse(
                symbol=symbol,
                success=False,
                message=f"Failed to fetch data for {symbol}",
                records_updated=0,
                last_updated=None
            )
        
        # Save the data
        save_success = fetcher.save_stock_data(stock_data)
        
        if not save_success:
            return RefreshResponse(
                symbol=symbol,
                success=False,
                message=f"Failed to save data for {symbol}",
                records_updated=len(stock_data.data),
                last_updated=stock_data.last_updated
            )
        
        logger.info(f"Successfully refreshed {len(stock_data.data)} records for {symbol}")
        
        return RefreshResponse(
            symbol=symbol,
            success=True,
            message=f"Successfully refreshed data for {symbol}",
            records_updated=len(stock_data.data),
            last_updated=stock_data.last_updated
        )
        
    except Exception as e:
        logger.error(f"Error refreshing data for {symbol}: {str(e)}")
        return RefreshResponse(
            symbol=symbol,
            success=False,
            message=f"Error refreshing data: {str(e)}",
            records_updated=0,
            last_updated=None
        )


@router.get("/realtime", response_model=RealtimeQuoteResponse)
async def get_realtime_quotes(
    symbols: str = Query(..., description="Comma-separated list of stock symbols (e.g., AAPL,GOOGL,MSFT)"),
    realtime_service: RealtimeStockService = Depends(get_realtime_service)
) -> RealtimeQuoteResponse:
    """
    Get realtime quotes for multiple stock symbols.
    
    Args:
        symbols: Comma-separated list of stock symbols
        realtime_service: Realtime stock service dependency
        
    Returns:
        Realtime quotes for the requested symbols
        
    Example:
        GET /api/stocks/realtime?symbols=AAPL,GOOGL,MSFT,TSLA
    """
    try:
        # Parse symbols from comma-separated string
        symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
        
        if not symbol_list:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "INVALID_SYMBOLS",
                        "message": "No valid symbols provided",
                        "details": "Please provide at least one valid stock symbol"
                    }
                }
            )
        
        if len(symbol_list) > 50:  # Limit to prevent abuse
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "TOO_MANY_SYMBOLS",
                        "message": "Too many symbols requested",
                        "details": "Maximum 50 symbols allowed per request"
                    }
                }
            )
        
        logger.info(f"Realtime quotes requested for {len(symbol_list)} symbols: {symbol_list}")
        
        # Fetch realtime data
        quotes_data = realtime_service.get_realtime_quotes(symbol_list)
        
        response = RealtimeQuoteResponse(
            data=quotes_data["data"],
            timestamp=quotes_data["timestamp"],
            total_symbols=quotes_data["total_symbols"],
            successful_fetches=quotes_data["successful_fetches"],
            fetch_duration_seconds=quotes_data["fetch_duration_seconds"]
        )
        
        logger.info(f"Successfully fetched realtime data for {response.successful_fetches}/{response.total_symbols} symbols")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching realtime quotes: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "REALTIME_ERROR",
                    "message": "Failed to fetch realtime quotes",
                    "details": str(e)
                }
            }
        )