"""MACD computation service with MongoDB storage."""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
import numpy as np
from pymongo.database import Database
from pymongo.errors import PyMongoError

from ..models.stock_data import StockData
from ..models.macd_data import MACDAnalysis, MACDDataPoint, MACDParameters, MACDSignal
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class MACDService:
    """Service for MACD calculation, storage, and retrieval."""
    
    def __init__(self, db: Database):
        """
        Initialize MACD service.
        
        Args:
            db: MongoDB database instance
        """
        self.db = db
        self.collection = db["macd_analysis"]
        self.logger = logging.getLogger(__name__)
        
        # Create indexes for efficient queries
        self._create_indexes()
    
    def _create_indexes(self):
        """Create MongoDB indexes for efficient queries."""
        try:
            # Compound index for symbol and parameters
            self.collection.create_index([
                ("symbol", 1),
                ("parameters.fast_period", 1),
                ("parameters.slow_period", 1),
                ("parameters.signal_period", 1)
            ])
            
            # Index for last_updated for cache management
            self.collection.create_index([("last_updated", -1)])
            
            # Index for symbol only
            self.collection.create_index([("symbol", 1)])
            
        except Exception as e:
            self.logger.warning(f"Could not create MACD indexes: {e}")
    
    def calculate_ema(self, prices: List[float], period: int) -> List[Optional[float]]:
        """
        Calculate Exponential Moving Average.
        
        Args:
            prices: List of closing prices
            period: EMA period
            
        Returns:
            List of EMA values (None for insufficient data points)
        """
        if len(prices) < period:
            return [None] * len(prices)
        
        ema_values = [None] * len(prices)
        multiplier = 2.0 / (period + 1)
        
        # Initialize with SMA for the first EMA value
        sma = sum(prices[:period]) / period
        ema_values[period - 1] = sma
        
        # Calculate EMA for remaining values
        for i in range(period, len(prices)):
            ema_values[i] = (prices[i] * multiplier) + (ema_values[i - 1] * (1 - multiplier))
        
        return ema_values
    
    def calculate_macd(self, stock_data: StockData, 
                      parameters: Optional[MACDParameters] = None) -> MACDAnalysis:
        """
        Calculate MACD using the specified logic:
        1. DIFF (MACD Line) = EMA(12) - EMA(26)
        2. DEA (Signal Line) = EMA(9) of DIFF
        3. MACD (Histogram) = DIFF - DEA
        
        Args:
            stock_data: Stock data for calculation
            parameters: MACD parameters (defaults to 12, 26, 9)
            
        Returns:
            Complete MACD analysis
        """
        if parameters is None:
            parameters = MACDParameters()
        
        if not stock_data.data:
            raise ValueError("No stock data available for MACD calculation")
        
        # Extract closing prices and dates
        dates = [point.date for point in stock_data.data]
        prices = [point.close for point in stock_data.data]
        
        self.logger.info(f"Calculating MACD for {stock_data.symbol} with {len(prices)} data points")
        self.logger.info(f"Parameters: fast={parameters.fast_period}, slow={parameters.slow_period}, signal={parameters.signal_period}")
        
        # Step 1: Calculate EMAs
        ema_12 = self.calculate_ema(prices, parameters.fast_period)
        ema_26 = self.calculate_ema(prices, parameters.slow_period)
        
        # Step 2: Calculate DIFF (MACD Line)
        diff_values = []
        for i in range(len(prices)):
            if ema_12[i] is not None and ema_26[i] is not None:
                diff_values.append(ema_12[i] - ema_26[i])
            else:
                diff_values.append(None)
        
        # Step 3: Calculate DEA (Signal Line) - EMA of DIFF values
        # First, create a list of valid DIFF values for EMA calculation
        valid_diff_values = [v for v in diff_values if v is not None]
        if len(valid_diff_values) < parameters.signal_period:
            # Not enough data for signal line
            dea_values = [None] * len(diff_values)
        else:
            # Calculate EMA of DIFF values
            dea_temp = self.calculate_ema(valid_diff_values, parameters.signal_period)
            
            # Map back to original timeline
            dea_values = [None] * len(diff_values)
            valid_index = 0
            for i in range(len(diff_values)):
                if diff_values[i] is not None:
                    if valid_index < len(dea_temp):
                        dea_values[i] = dea_temp[valid_index]
                    valid_index += 1
        
        # Step 4: Calculate MACD (Histogram)
        macd_values = []
        for i in range(len(prices)):
            if diff_values[i] is not None and dea_values[i] is not None:
                macd_values.append(diff_values[i] - dea_values[i])
            else:
                macd_values.append(None)
        
        # Create data points
        data_points = []
        for i in range(len(prices)):
            data_point = MACDDataPoint(
                date=dates[i],
                close_price=prices[i],
                ema_12=ema_12[i],
                ema_26=ema_26[i],
                diff=diff_values[i],
                dea=dea_values[i],
                macd=macd_values[i]
            )
            data_points.append(data_point)
        
        # Calculate statistics
        valid_macd_points = sum(1 for v in macd_values if v is not None)
        
        # Get latest values
        latest_diff = next((v for v in reversed(diff_values) if v is not None), None)
        latest_dea = next((v for v in reversed(dea_values) if v is not None), None)
        latest_macd = next((v for v in reversed(macd_values) if v is not None), None)
        latest_price = prices[-1] if prices else None
        
        # Analyze signal
        signal = self._analyze_signal(diff_values, dea_values, macd_values)
        
        # Create MACD analysis
        analysis = MACDAnalysis(
            symbol=stock_data.symbol,
            parameters=parameters,
            data_points=data_points,
            calculation_date=datetime.utcnow(),
            last_updated=datetime.utcnow(),
            data_source=stock_data.source,
            total_points=len(data_points),
            valid_macd_points=valid_macd_points,
            latest_diff=latest_diff,
            latest_dea=latest_dea,
            latest_macd=latest_macd,
            latest_price=latest_price,
            signal_type=signal.signal_type,
            signal_strength=signal.strength,
            signal_description=signal.description
        )
        
        self.logger.info(f"MACD calculation completed for {stock_data.symbol}")
        self.logger.info(f"Valid MACD points: {valid_macd_points}/{len(data_points)}")
        self.logger.info(f"Latest values - DIFF: {latest_diff:.4f}, DEA: {latest_dea:.4f}, MACD: {latest_macd:.4f}" 
                        if all(v is not None for v in [latest_diff, latest_dea, latest_macd]) else "Latest values contain None")
        
        return analysis
    
    def _analyze_signal(self, diff_values: List[Optional[float]], 
                       dea_values: List[Optional[float]], 
                       macd_values: List[Optional[float]]) -> MACDSignal:
        """
        Analyze MACD for trading signals.
        
        Args:
            diff_values: DIFF (MACD line) values
            dea_values: DEA (signal line) values
            macd_values: MACD (histogram) values
            
        Returns:
            MACD signal analysis
        """
        try:
            # Get recent valid values for analysis
            recent_diff = [v for v in diff_values[-10:] if v is not None]
            recent_dea = [v for v in dea_values[-10:] if v is not None]
            recent_macd = [v for v in macd_values[-10:] if v is not None]
            
            if len(recent_diff) < 2 or len(recent_dea) < 2:
                return MACDSignal(
                    signal_type="insufficient_data",
                    strength=0.0,
                    description="Insufficient data for MACD signal analysis"
                )
            
            # Current and previous values
            current_diff = recent_diff[-1]
            current_dea = recent_dea[-1]
            current_macd = recent_macd[-1] if recent_macd else None
            
            prev_diff = recent_diff[-2]
            prev_dea = recent_dea[-2]
            prev_macd = recent_macd[-2] if len(recent_macd) >= 2 else None
            
            # Check for crossovers
            if prev_diff <= prev_dea and current_diff > current_dea:
                # Bullish crossover
                strength = 0.8 if current_macd and current_macd > 0 else 0.6
                return MACDSignal(
                    signal_type="bullish_crossover",
                    strength=strength,
                    description=f"Bullish MACD crossover - DIFF crossed above DEA",
                    diff_value=current_diff,
                    dea_value=current_dea,
                    macd_value=current_macd,
                    is_crossover=True,
                    crossover_type="bullish"
                )
            
            elif prev_diff >= prev_dea and current_diff < current_dea:
                # Bearish crossover
                strength = 0.8 if current_macd and current_macd < 0 else 0.6
                return MACDSignal(
                    signal_type="bearish_crossover",
                    strength=strength,
                    description=f"Bearish MACD crossover - DIFF crossed below DEA",
                    diff_value=current_diff,
                    dea_value=current_dea,
                    macd_value=current_macd,
                    is_crossover=True,
                    crossover_type="bearish"
                )
            
            # Check histogram trend
            elif current_macd is not None and prev_macd is not None:
                if current_diff > current_dea:
                    if current_macd > prev_macd:
                        return MACDSignal(
                            signal_type="bullish_momentum",
                            strength=0.4,
                            description="DIFF above DEA with strengthening momentum",
                            diff_value=current_diff,
                            dea_value=current_dea,
                            macd_value=current_macd,
                            macd_trend="strengthening"
                        )
                    else:
                        return MACDSignal(
                            signal_type="weakening_bullish",
                            strength=0.2,
                            description="DIFF above DEA but momentum weakening",
                            diff_value=current_diff,
                            dea_value=current_dea,
                            macd_value=current_macd,
                            macd_trend="weakening"
                        )
                else:
                    if current_macd < prev_macd:
                        return MACDSignal(
                            signal_type="bearish_momentum",
                            strength=0.4,
                            description="DIFF below DEA with strengthening bearish momentum",
                            diff_value=current_diff,
                            dea_value=current_dea,
                            macd_value=current_macd,
                            macd_trend="strengthening"
                        )
                    else:
                        return MACDSignal(
                            signal_type="weakening_bearish",
                            strength=0.2,
                            description="DIFF below DEA but bearish momentum weakening",
                            diff_value=current_diff,
                            dea_value=current_dea,
                            macd_value=current_macd,
                            macd_trend="weakening"
                        )
            
            # Neutral signal
            return MACDSignal(
                signal_type="neutral",
                strength=0.1,
                description="MACD showing neutral signals",
                diff_value=current_diff,
                dea_value=current_dea,
                macd_value=current_macd
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing MACD signal: {str(e)}")
            return MACDSignal(
                signal_type="error",
                strength=0.0,
                description=f"Error analyzing MACD signal: {str(e)}"
            )
    
    def save_macd_analysis(self, analysis: MACDAnalysis) -> bool:
        """
        Save MACD analysis to MongoDB.
        
        Args:
            analysis: MACD analysis to save
            
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            # Convert to dict and remove _id if present to avoid conflicts
            data_dict = analysis.to_dict()
            data_dict.pop('_id', None)
            
            # Use upsert to update existing or insert new
            result = self.collection.replace_one(
                {
                    "symbol": analysis.symbol,
                    "parameters.fast_period": analysis.parameters.fast_period,
                    "parameters.slow_period": analysis.parameters.slow_period,
                    "parameters.signal_period": analysis.parameters.signal_period
                },
                data_dict,
                upsert=True
            )
            
            if result.upserted_id or result.modified_count > 0:
                self.logger.info(f"Successfully saved MACD analysis for {analysis.symbol}")
                return True
            else:
                self.logger.warning(f"No changes made when saving MACD analysis for {analysis.symbol}")
                return False
                
        except PyMongoError as e:
            self.logger.error(f"Error saving MACD analysis for {analysis.symbol}: {str(e)}")
            return False
    
    def get_macd_analysis(self, symbol: str, 
                         parameters: Optional[MACDParameters] = None) -> Optional[MACDAnalysis]:
        """
        Retrieve MACD analysis from MongoDB.
        
        Args:
            symbol: Stock symbol
            parameters: MACD parameters (defaults to 12, 26, 9)
            
        Returns:
            MACD analysis or None if not found
        """
        if parameters is None:
            parameters = MACDParameters()
        
        try:
            doc = self.collection.find_one({
                "symbol": symbol.upper(),
                "parameters.fast_period": parameters.fast_period,
                "parameters.slow_period": parameters.slow_period,
                "parameters.signal_period": parameters.signal_period
            })
            
            if doc:
                return MACDAnalysis.from_dict(doc)
            return None
            
        except PyMongoError as e:
            self.logger.error(f"Error retrieving MACD analysis for {symbol}: {str(e)}")
            return None
    
    def compute_and_store(self, stock_data: StockData, 
                         parameters: Optional[MACDParameters] = None,
                         force_update: bool = False) -> MACDAnalysis:
        """
        Compute MACD and store in MongoDB.
        
        Args:
            stock_data: Stock data for calculation
            parameters: MACD parameters
            force_update: Whether to force recalculation
            
        Returns:
            MACD analysis
        """
        if parameters is None:
            parameters = MACDParameters()
        
        # Check if we need to recalculate
        if not force_update:
            existing = self.get_macd_analysis(stock_data.symbol, parameters)
            if existing and self._is_analysis_fresh(existing):
                self.logger.info(f"Using cached MACD analysis for {stock_data.symbol}")
                return existing
        
        # Calculate MACD
        analysis = self.calculate_macd(stock_data, parameters)
        
        # Store in MongoDB
        if self.save_macd_analysis(analysis):
            self.logger.info(f"MACD analysis computed and stored for {stock_data.symbol}")
        else:
            self.logger.warning(f"Failed to store MACD analysis for {stock_data.symbol}")
        
        return analysis
    
    def _is_analysis_fresh(self, analysis: MACDAnalysis, max_age_hours: int = 24) -> bool:
        """
        Check if MACD analysis is fresh enough to use.
        
        Args:
            analysis: MACD analysis to check
            max_age_hours: Maximum age in hours
            
        Returns:
            True if analysis is fresh, False otherwise
        """
        age = datetime.utcnow() - analysis.last_updated
        return age < timedelta(hours=max_age_hours)
    
    def get_latest_signal(self, symbol: str, 
                         parameters: Optional[MACDParameters] = None) -> Optional[MACDSignal]:
        """
        Get the latest MACD signal for a symbol.
        
        Args:
            symbol: Stock symbol
            parameters: MACD parameters
            
        Returns:
            Latest MACD signal or None if not available
        """
        analysis = self.get_macd_analysis(symbol, parameters)
        if not analysis:
            return None
        
        return MACDSignal(
            signal_type=analysis.signal_type or "unknown",
            strength=analysis.signal_strength or 0.0,
            description=analysis.signal_description or "No signal description",
            diff_value=analysis.latest_diff,
            dea_value=analysis.latest_dea,
            macd_value=analysis.latest_macd
        )
    
    def list_symbols(self) -> List[str]:
        """
        Get list of symbols with MACD analysis.
        
        Returns:
            List of stock symbols
        """
        try:
            symbols = self.collection.distinct("symbol")
            return sorted(symbols)
        except PyMongoError as e:
            self.logger.error(f"Error retrieving MACD symbols: {str(e)}")
            return []
    
    def delete_analysis(self, symbol: str, 
                       parameters: Optional[MACDParameters] = None) -> bool:
        """
        Delete MACD analysis for a symbol.
        
        Args:
            symbol: Stock symbol
            parameters: MACD parameters
            
        Returns:
            True if deleted successfully, False otherwise
        """
        if parameters is None:
            parameters = MACDParameters()
        
        try:
            result = self.collection.delete_one({
                "symbol": symbol.upper(),
                "parameters.fast_period": parameters.fast_period,
                "parameters.slow_period": parameters.slow_period,
                "parameters.signal_period": parameters.signal_period
            })
            
            if result.deleted_count > 0:
                self.logger.info(f"Deleted MACD analysis for {symbol}")
                return True
            else:
                self.logger.warning(f"No MACD analysis found to delete for {symbol}")
                return False
                
        except PyMongoError as e:
            self.logger.error(f"Error deleting MACD analysis for {symbol}: {str(e)}")
            return False