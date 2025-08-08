"""Analytics API endpoints for KPI and technical indicators."""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Request, Depends
from pydantic import BaseModel

from ..services.yahoo_finance_fetcher import YahooFinanceFetcher
from ..services.kpi_analyzer import KPIAnalyzer
from ..services.data_validator import DataValidator
from ..database import get_sync_database

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics", tags=["analytics"])


class KPIRequest(BaseModel):
    """KPI analysis request model."""
    indicators: Optional[List[str]] = None
    custom_periods: Optional[Dict[str, Any]] = None


class KPIResponse(BaseModel):
    """KPI analysis response model."""
    symbol: str
    timestamp: datetime
    current_price: float
    indicators: Dict[str, Any]
    overall_signal: str
    confidence_score: float
    recommendations: List[str]


def get_services(request: Request) -> tuple[YahooFinanceFetcher, KPIAnalyzer]:
    """Dependency to get required services."""
    db = get_sync_database()
    validator = DataValidator()
    fetcher = YahooFinanceFetcher(db, validator)
    analyzer = KPIAnalyzer()
    return fetcher, analyzer


@router.get("/{symbol}/kpi", response_model=KPIResponse)
async def get_kpi_analysis(
    symbol: str,
    indicators: Optional[str] = Query(None, description="Comma-separated list of indicators (macd,rsi,sma,ema,bollinger,stochastic)"),
    period: str = Query("1y", description="Time period for analysis"),
    services: tuple[YahooFinanceFetcher, KPIAnalyzer] = Depends(get_services)
) -> KPIResponse:
    """
    Get KPI analysis and technical indicators for a stock symbol.
    
    Args:
        symbol: Stock symbol to analyze
        indicators: Optional comma-separated list of specific indicators
        period: Time period for analysis
        services: Service dependencies (fetcher, analyzer)
        
    Returns:
        Complete KPI analysis with technical indicators and signals
    """
    try:
        symbol = symbol.upper()
        fetcher, analyzer = services
        
        logger.info(f"Getting KPI analysis for {symbol}")
        
        # Get stock data
        stock_data = fetcher.get_stock_data(symbol)
        
        if not stock_data:
            # Try to fetch data if not available
            logger.info(f"No data found for {symbol}, attempting to fetch...")
            success = fetcher.fetch_and_save(symbol, period)
            
            if not success:
                # Validate symbol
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
                                "code": "DATA_FETCH_ERROR",
                                "message": f"Failed to fetch data for {symbol}",
                                "details": "Data source may be temporarily unavailable"
                            }
                        }
                    )
            
            stock_data = fetcher.get_stock_data(symbol)
        
        if not stock_data or not stock_data.data:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "NO_DATA",
                        "message": f"No data available for analysis of {symbol}",
                        "details": "Insufficient data for technical analysis"
                    }
                }
            )
        
        # Check data freshness and update if needed
        validator = DataValidator()
        if not validator.check_data_freshness(stock_data.last_updated):
            logger.info(f"Data for {symbol} is stale, updating...")
            fetcher.update_stock_data(symbol)
            stock_data = fetcher.get_stock_data(symbol)
        
        # Parse requested indicators
        requested_indicators = None
        if indicators:
            requested_indicators = [ind.strip().lower() for ind in indicators.split(",")]
            logger.info(f"Specific indicators requested: {requested_indicators}")
        
        # Prepare custom periods if needed
        custom_periods = None
        if requested_indicators:
            # You could add custom period logic here based on requested indicators
            pass
        
        # Perform KPI analysis
        kpi_result = analyzer.analyze_kpi(stock_data, custom_periods)
        
        # Filter indicators if specific ones were requested
        if requested_indicators:
            filtered_indicators = {}
            
            # Filter trend indicators
            if 'trend' in kpi_result['indicators']:
                filtered_trend = {}
                for indicator in requested_indicators:
                    if indicator in ['macd'] and 'macd' in kpi_result['indicators']['trend']:
                        filtered_trend['macd'] = kpi_result['indicators']['trend']['macd']
                    elif indicator in ['sma'] and 'sma_20' in kpi_result['indicators']['trend']:
                        filtered_trend.update({
                            k: v for k, v in kpi_result['indicators']['trend'].items() 
                            if k.startswith('sma_')
                        })
                    elif indicator in ['ema'] and 'ema_12' in kpi_result['indicators']['trend']:
                        filtered_trend.update({
                            k: v for k, v in kpi_result['indicators']['trend'].items() 
                            if k.startswith('ema_')
                        })
                    elif indicator in ['bollinger', 'bollinger_bands'] and 'bollinger_bands' in kpi_result['indicators']['trend']:
                        filtered_trend['bollinger_bands'] = kpi_result['indicators']['trend']['bollinger_bands']
                
                if filtered_trend:
                    filtered_indicators['trend'] = filtered_trend
            
            # Filter momentum indicators
            if 'momentum' in kpi_result['indicators']:
                filtered_momentum = {}
                for indicator in requested_indicators:
                    if indicator in ['rsi'] and 'rsi' in kpi_result['indicators']['momentum']:
                        filtered_momentum['rsi'] = kpi_result['indicators']['momentum']['rsi']
                    elif indicator in ['stochastic'] and 'stochastic' in kpi_result['indicators']['momentum']:
                        filtered_momentum['stochastic'] = kpi_result['indicators']['momentum']['stochastic']
                
                if filtered_momentum:
                    filtered_indicators['momentum'] = filtered_momentum
            
            # Filter volume indicators
            if 'volume' in kpi_result['indicators']:
                filtered_volume = {}
                for indicator in requested_indicators:
                    if indicator in ['obv'] and 'obv' in kpi_result['indicators']['volume']:
                        filtered_volume['obv'] = kpi_result['indicators']['volume']['obv']
                    elif indicator in ['volume_sma'] and 'volume_sma' in kpi_result['indicators']['volume']:
                        filtered_volume['volume_sma'] = kpi_result['indicators']['volume']['volume_sma']
                
                if filtered_volume:
                    filtered_indicators['volume'] = filtered_volume
            
            # Use filtered indicators if any were found, otherwise use all
            if filtered_indicators:
                kpi_result['indicators'] = filtered_indicators
        
        response = KPIResponse(
            symbol=kpi_result['symbol'],
            timestamp=kpi_result['timestamp'],
            current_price=kpi_result['current_price'],
            indicators=kpi_result['indicators'],
            overall_signal=kpi_result['overall_signal'],
            confidence_score=kpi_result['confidence_score'],
            recommendations=kpi_result['recommendations']
        )
        
        logger.info(f"Successfully generated KPI analysis for {symbol} with signal: {kpi_result['overall_signal']}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating KPI analysis for {symbol}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "ANALYSIS_ERROR",
                    "message": "Failed to generate KPI analysis",
                    "details": str(e)
                }
            }
        )


@router.get("/{symbol}/price-trends")
async def get_price_trends(
    symbol: str,
    period: str = Query("1y", description="Time period for analysis"),
    services: tuple[YahooFinanceFetcher, KPIAnalyzer] = Depends(get_services)
) -> Dict[str, Any]:
    """
    Get price trend analysis with moving averages.
    
    Args:
        symbol: Stock symbol to analyze
        period: Time period for analysis
        services: Service dependencies
        
    Returns:
        Price trend analysis data
    """
    try:
        symbol = symbol.upper()
        fetcher, analyzer = services
        
        logger.info(f"Getting price trends for {symbol}")
        
        # Get stock data
        stock_data = fetcher.get_stock_data(symbol)
        if not stock_data:
            success = fetcher.fetch_and_save(symbol, period)
            if not success:
                raise HTTPException(status_code=404, detail=f"Could not fetch data for {symbol}")
            stock_data = fetcher.get_stock_data(symbol)
        
        # Get technical indicators focused on trends
        indicators = analyzer.indicator_engine.calculate_all_indicators(stock_data)
        
        # Extract trend-related data
        trend_data = {
            "symbol": symbol,
            "timestamp": datetime.utcnow(),
            "price_data": [
                {
                    "date": point.date.isoformat(),
                    "close": point.close,
                    "volume": point.volume
                }
                for point in stock_data.data[-252:]  # Last year of data
            ],
            "moving_averages": indicators['indicators']['trend']['sma'],
            "exponential_averages": indicators['indicators']['trend']['ema'],
            "trend_analysis": {
                "current_trend": "bullish" if stock_data.data[-1].close > stock_data.data[-20].close else "bearish",
                "volatility": indicators.get('volatility', 0),
                "support_resistance": {
                    "support": min(point.low for point in stock_data.data[-20:]),
                    "resistance": max(point.high for point in stock_data.data[-20:])
                }
            }
        }
        
        return trend_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting price trends for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get price trends: {str(e)}")


@router.get("/{symbol}/volume-analysis")
async def get_volume_analysis(
    symbol: str,
    period: str = Query("1y", description="Time period for analysis"),
    services: tuple[YahooFinanceFetcher, KPIAnalyzer] = Depends(get_services)
) -> Dict[str, Any]:
    """
    Get volume analysis and patterns.
    
    Args:
        symbol: Stock symbol to analyze
        period: Time period for analysis
        services: Service dependencies
        
    Returns:
        Volume analysis data
    """
    try:
        symbol = symbol.upper()
        fetcher, analyzer = services
        
        logger.info(f"Getting volume analysis for {symbol}")
        
        # Get stock data
        stock_data = fetcher.get_stock_data(symbol)
        if not stock_data:
            success = fetcher.fetch_and_save(symbol, period)
            if not success:
                raise HTTPException(status_code=404, detail=f"Could not fetch data for {symbol}")
            stock_data = fetcher.get_stock_data(symbol)
        
        # Calculate volume indicators
        indicators = analyzer.indicator_engine.calculate_all_indicators(stock_data)
        
        # Extract volume-related data
        volume_data = {
            "symbol": symbol,
            "timestamp": datetime.utcnow(),
            "volume_data": [
                {
                    "date": point.date.isoformat(),
                    "volume": point.volume,
                    "price_change": point.close - point.open
                }
                for point in stock_data.data[-252:]  # Last year of data
            ],
            "volume_indicators": indicators['indicators']['volume'],
            "volume_analysis": {
                "average_volume": sum(point.volume for point in stock_data.data[-20:]) / 20,
                "volume_trend": "increasing" if stock_data.data[-1].volume > stock_data.data[-20].volume else "decreasing",
                "high_volume_days": len([p for p in stock_data.data[-20:] if p.volume > sum(pt.volume for pt in stock_data.data[-20:]) / 20 * 1.5])
            }
        }
        
        return volume_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting volume analysis for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get volume analysis: {str(e)}")


@router.get("/{symbol}/technical-indicators")
async def get_technical_indicators(
    symbol: str,
    period: str = Query("1y", description="Time period for analysis"),
    services: tuple[YahooFinanceFetcher, KPIAnalyzer] = Depends(get_services)
) -> Dict[str, Any]:
    """
    Get comprehensive technical indicators.
    
    Args:
        symbol: Stock symbol to analyze
        period: Time period for analysis
        services: Service dependencies
        
    Returns:
        All technical indicators data
    """
    try:
        symbol = symbol.upper()
        fetcher, analyzer = services
        
        logger.info(f"Getting technical indicators for {symbol}")
        
        # Get stock data
        stock_data = fetcher.get_stock_data(symbol)
        if not stock_data:
            success = fetcher.fetch_and_save(symbol, period)
            if not success:
                raise HTTPException(status_code=404, detail=f"Could not fetch data for {symbol}")
            stock_data = fetcher.get_stock_data(symbol)
        
        # Calculate all technical indicators
        indicators = analyzer.indicator_engine.calculate_all_indicators(stock_data)
        
        # Add metadata
        indicators.update({
            "symbol": symbol,
            "timestamp": datetime.utcnow(),
            "data_period": period,
            "last_updated": stock_data.last_updated
        })
        
        return indicators
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting technical indicators for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get technical indicators: {str(e)}")