"""MACD analysis API endpoints."""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Request, Depends
from pydantic import BaseModel, Field

from ..services.macd_service import MACDService
from ..services.yahoo_finance_fetcher import YahooFinanceFetcher
from ..services.data_validator import DataValidator
from ..models.macd_data import MACDParameters, MACDSignal
from ..database import get_sync_database

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/macd", tags=["macd"])


class MACDRequest(BaseModel):
    """Request model for MACD calculation."""
    fast_period: int = Field(default=12, ge=1, le=50, description="Fast EMA period")
    slow_period: int = Field(default=26, ge=1, le=100, description="Slow EMA period")
    signal_period: int = Field(default=9, ge=1, le=50, description="Signal line EMA period")
    force_update: bool = Field(default=False, description="Force recalculation")


class MACDResponse(BaseModel):
    """Response model for MACD analysis."""
    symbol: str
    parameters: Dict[str, int]
    calculation_date: datetime
    last_updated: datetime
    total_points: int
    valid_macd_points: int
    
    # Latest values
    latest_diff: Optional[float]
    latest_dea: Optional[float]
    latest_macd: Optional[float]
    latest_price: Optional[float]
    
    # Signal information
    signal_type: Optional[str]
    signal_strength: Optional[float]
    signal_description: Optional[str]
    
    # Data points (optional, for detailed analysis)
    data_points: Optional[List[Dict[str, Any]]] = None


class MACDSignalResponse(BaseModel):
    """Response model for MACD signal."""
    symbol: str
    signal_type: str
    strength: float
    description: str
    timestamp: datetime
    
    # Current values
    diff_value: Optional[float]
    dea_value: Optional[float]
    macd_value: Optional[float]
    
    # Trend information
    diff_trend: Optional[str]
    macd_trend: Optional[str]
    is_crossover: bool
    crossover_type: Optional[str]


def get_macd_service(request: Request) -> MACDService:
    """Dependency to get MACD service."""
    db = get_sync_database()
    return MACDService(db)


def get_yahoo_fetcher(request: Request) -> YahooFinanceFetcher:
    """Dependency to get Yahoo Finance fetcher."""
    db = get_sync_database()
    validator = DataValidator()
    return YahooFinanceFetcher(db, validator)


@router.post("/{symbol}/calculate", response_model=MACDResponse)
async def calculate_macd(
    symbol: str,
    request_data: MACDRequest,
    include_data_points: bool = Query(False, description="Include detailed data points in response"),
    macd_service: MACDService = Depends(get_macd_service),
    yahoo_fetcher: YahooFinanceFetcher = Depends(get_yahoo_fetcher)
) -> MACDResponse:
    """
    Calculate MACD for a stock symbol.
    
    Args:
        symbol: Stock symbol to analyze
        request_data: MACD calculation parameters
        include_data_points: Whether to include detailed data points
        macd_service: MACD service dependency
        yahoo_fetcher: Yahoo Finance fetcher dependency
        
    Returns:
        MACD analysis result
    """
    try:
        symbol = symbol.upper()
        logger.info(f"Calculating MACD for {symbol}")
        
        # Validate parameters
        if request_data.fast_period >= request_data.slow_period:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "INVALID_PARAMETERS",
                        "message": "Fast period must be less than slow period",
                        "details": f"Fast: {request_data.fast_period}, Slow: {request_data.slow_period}"
                    }
                }
            )
        
        # Get stock data
        stock_data = yahoo_fetcher.get_stock_data(symbol)
        if not stock_data:
            # Try to fetch fresh data
            success = yahoo_fetcher.fetch_and_save(symbol, "1y")
            if not success:
                raise HTTPException(
                    status_code=404,
                    detail={
                        "error": {
                            "code": "STOCK_NOT_FOUND",
                            "message": f"Could not fetch data for symbol '{symbol}'",
                            "details": "Symbol may not exist or data may be unavailable"
                        }
                    }
                )
            stock_data = yahoo_fetcher.get_stock_data(symbol)
        
        if not stock_data or not stock_data.data:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "NO_DATA",
                        "message": f"No stock data available for symbol '{symbol}'",
                        "details": "Unable to retrieve historical data"
                    }
                }
            )
        
        # Create MACD parameters
        parameters = MACDParameters(
            fast_period=request_data.fast_period,
            slow_period=request_data.slow_period,
            signal_period=request_data.signal_period
        )
        
        # Calculate and store MACD
        analysis = macd_service.compute_and_store(
            stock_data, 
            parameters, 
            force_update=request_data.force_update
        )
        
        # Prepare response
        response_data = {
            "symbol": analysis.symbol,
            "parameters": {
                "fast_period": analysis.parameters.fast_period,
                "slow_period": analysis.parameters.slow_period,
                "signal_period": analysis.parameters.signal_period
            },
            "calculation_date": analysis.calculation_date,
            "last_updated": analysis.last_updated,
            "total_points": analysis.total_points,
            "valid_macd_points": analysis.valid_macd_points,
            "latest_diff": analysis.latest_diff,
            "latest_dea": analysis.latest_dea,
            "latest_macd": analysis.latest_macd,
            "latest_price": analysis.latest_price,
            "signal_type": analysis.signal_type,
            "signal_strength": analysis.signal_strength,
            "signal_description": analysis.signal_description
        }
        
        # Include data points if requested
        if include_data_points:
            response_data["data_points"] = [
                {
                    "date": point.date.isoformat(),
                    "close_price": point.close_price,
                    "ema_12": point.ema_12,
                    "ema_26": point.ema_26,
                    "diff": point.diff,
                    "dea": point.dea,
                    "macd": point.macd
                }
                for point in analysis.data_points
            ]
        
        logger.info(f"Successfully calculated MACD for {symbol}")
        return MACDResponse(**response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calculating MACD for {symbol}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "CALCULATION_ERROR",
                    "message": "Error calculating MACD",
                    "details": str(e)
                }
            }
        )


@router.get("/{symbol}", response_model=MACDResponse)
async def get_macd_analysis(
    symbol: str,
    fast_period: int = Query(12, ge=1, le=50, description="Fast EMA period"),
    slow_period: int = Query(26, ge=1, le=100, description="Slow EMA period"),
    signal_period: int = Query(9, ge=1, le=50, description="Signal line EMA period"),
    include_data_points: bool = Query(False, description="Include detailed data points in response"),
    macd_service: MACDService = Depends(get_macd_service)
) -> MACDResponse:
    """
    Retrieve existing MACD analysis for a stock symbol.
    
    Args:
        symbol: Stock symbol to retrieve
        fast_period: Fast EMA period
        slow_period: Slow EMA period
        signal_period: Signal line EMA period
        include_data_points: Whether to include detailed data points
        macd_service: MACD service dependency
        
    Returns:
        MACD analysis result
    """
    try:
        symbol = symbol.upper()
        logger.info(f"Retrieving MACD analysis for {symbol}")
        
        # Validate parameters
        if fast_period >= slow_period:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "INVALID_PARAMETERS",
                        "message": "Fast period must be less than slow period",
                        "details": f"Fast: {fast_period}, Slow: {slow_period}"
                    }
                }
            )
        
        # Create parameters
        parameters = MACDParameters(
            fast_period=fast_period,
            slow_period=slow_period,
            signal_period=signal_period
        )
        
        # Retrieve analysis
        analysis = macd_service.get_macd_analysis(symbol, parameters)
        if not analysis:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "ANALYSIS_NOT_FOUND",
                        "message": f"No MACD analysis found for symbol '{symbol}' with specified parameters",
                        "details": f"Parameters: fast={fast_period}, slow={slow_period}, signal={signal_period}"
                    }
                }
            )
        
        # Prepare response
        response_data = {
            "symbol": analysis.symbol,
            "parameters": {
                "fast_period": analysis.parameters.fast_period,
                "slow_period": analysis.parameters.slow_period,
                "signal_period": analysis.parameters.signal_period
            },
            "calculation_date": analysis.calculation_date,
            "last_updated": analysis.last_updated,
            "total_points": analysis.total_points,
            "valid_macd_points": analysis.valid_macd_points,
            "latest_diff": analysis.latest_diff,
            "latest_dea": analysis.latest_dea,
            "latest_macd": analysis.latest_macd,
            "latest_price": analysis.latest_price,
            "signal_type": analysis.signal_type,
            "signal_strength": analysis.signal_strength,
            "signal_description": analysis.signal_description
        }
        
        # Include data points if requested
        if include_data_points:
            response_data["data_points"] = [
                {
                    "date": point.date.isoformat(),
                    "close_price": point.close_price,
                    "ema_12": point.ema_12,
                    "ema_26": point.ema_26,
                    "diff": point.diff,
                    "dea": point.dea,
                    "macd": point.macd
                }
                for point in analysis.data_points
            ]
        
        logger.info(f"Successfully retrieved MACD analysis for {symbol}")
        return MACDResponse(**response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving MACD analysis for {symbol}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "RETRIEVAL_ERROR",
                    "message": "Error retrieving MACD analysis",
                    "details": str(e)
                }
            }
        )


@router.get("/{symbol}/signal", response_model=MACDSignalResponse)
async def get_macd_signal(
    symbol: str,
    fast_period: int = Query(12, ge=1, le=50, description="Fast EMA period"),
    slow_period: int = Query(26, ge=1, le=100, description="Slow EMA period"),
    signal_period: int = Query(9, ge=1, le=50, description="Signal line EMA period"),
    macd_service: MACDService = Depends(get_macd_service)
) -> MACDSignalResponse:
    """
    Get the latest MACD signal for a stock symbol.
    
    Args:
        symbol: Stock symbol to analyze
        fast_period: Fast EMA period
        slow_period: Slow EMA period
        signal_period: Signal line EMA period
        macd_service: MACD service dependency
        
    Returns:
        Latest MACD signal
    """
    try:
        symbol = symbol.upper()
        logger.info(f"Getting MACD signal for {symbol}")
        
        # Validate parameters
        if fast_period >= slow_period:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "INVALID_PARAMETERS",
                        "message": "Fast period must be less than slow period",
                        "details": f"Fast: {fast_period}, Slow: {slow_period}"
                    }
                }
            )
        
        # Create parameters
        parameters = MACDParameters(
            fast_period=fast_period,
            slow_period=slow_period,
            signal_period=signal_period
        )
        
        # Get signal
        signal = macd_service.get_latest_signal(symbol, parameters)
        if not signal:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "SIGNAL_NOT_FOUND",
                        "message": f"No MACD signal available for symbol '{symbol}'",
                        "details": "MACD analysis may not exist or may be incomplete"
                    }
                }
            )
        
        # Prepare response
        response = MACDSignalResponse(
            symbol=symbol,
            signal_type=signal.signal_type,
            strength=signal.strength,
            description=signal.description,
            timestamp=signal.timestamp,
            diff_value=signal.diff_value,
            dea_value=signal.dea_value,
            macd_value=signal.macd_value,
            diff_trend=signal.diff_trend,
            macd_trend=signal.macd_trend,
            is_crossover=signal.is_crossover,
            crossover_type=signal.crossover_type
        )
        
        logger.info(f"Successfully retrieved MACD signal for {symbol}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting MACD signal for {symbol}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "SIGNAL_ERROR",
                    "message": "Error retrieving MACD signal",
                    "details": str(e)
                }
            }
        )


@router.delete("/{symbol}")
async def delete_macd_analysis(
    symbol: str,
    fast_period: int = Query(12, ge=1, le=50, description="Fast EMA period"),
    slow_period: int = Query(26, ge=1, le=100, description="Slow EMA period"),
    signal_period: int = Query(9, ge=1, le=50, description="Signal line EMA period"),
    macd_service: MACDService = Depends(get_macd_service)
) -> Dict[str, str]:
    """
    Delete MACD analysis for a stock symbol.
    
    Args:
        symbol: Stock symbol to delete
        fast_period: Fast EMA period
        slow_period: Slow EMA period
        signal_period: Signal line EMA period
        macd_service: MACD service dependency
        
    Returns:
        Deletion confirmation
    """
    try:
        symbol = symbol.upper()
        logger.info(f"Deleting MACD analysis for {symbol}")
        
        # Create parameters
        parameters = MACDParameters(
            fast_period=fast_period,
            slow_period=slow_period,
            signal_period=signal_period
        )
        
        # Delete analysis
        success = macd_service.delete_analysis(symbol, parameters)
        if not success:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "ANALYSIS_NOT_FOUND",
                        "message": f"No MACD analysis found for symbol '{symbol}' with specified parameters",
                        "details": f"Parameters: fast={fast_period}, slow={slow_period}, signal={signal_period}"
                    }
                }
            )
        
        logger.info(f"Successfully deleted MACD analysis for {symbol}")
        return {"message": f"MACD analysis deleted for {symbol}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting MACD analysis for {symbol}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "DELETION_ERROR",
                    "message": "Error deleting MACD analysis",
                    "details": str(e)
                }
            }
        )


@router.get("/", response_model=List[str])
async def list_macd_symbols(
    macd_service: MACDService = Depends(get_macd_service)
) -> List[str]:
    """
    Get list of symbols with MACD analysis.
    
    Args:
        macd_service: MACD service dependency
        
    Returns:
        List of stock symbols
    """
    try:
        logger.info("Retrieving list of symbols with MACD analysis")
        symbols = macd_service.list_symbols()
        logger.info(f"Found {len(symbols)} symbols with MACD analysis")
        return symbols
        
    except Exception as e:
        logger.error(f"Error listing MACD symbols: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "LIST_ERROR",
                    "message": "Error retrieving symbol list",
                    "details": str(e)
                }
            }
        )