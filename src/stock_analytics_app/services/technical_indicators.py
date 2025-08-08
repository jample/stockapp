"""Technical indicator calculation engine using TA-Lib."""

import logging
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
import talib

from ..models.stock_data import StockData, StockDataPoint

logger = logging.getLogger(__name__)


class TechnicalIndicatorEngine:
    """Engine for calculating technical indicators using TA-Lib."""

    def __init__(self):
        """Initialize the technical indicator engine."""
        self.logger = logging.getLogger(__name__)

    def prepare_data(self, stock_data: StockData) -> pd.DataFrame:
        """
        Prepare stock data for technical analysis.
        
        Args:
            stock_data: StockData object containing OHLCV data
            
        Returns:
            DataFrame with OHLCV data indexed by date
        """
        if not stock_data.data:
            raise ValueError("No stock data available for analysis")

        # Convert to DataFrame
        data_dict = {
            'date': [point.date for point in stock_data.data],
            'open': [point.open for point in stock_data.data],
            'high': [point.high for point in stock_data.data],
            'low': [point.low for point in stock_data.data],
            'close': [point.close for point in stock_data.data],
            'volume': [point.volume for point in stock_data.data],
            'adjusted_close': [point.adjusted_close for point in stock_data.data]
        }
        
        df = pd.DataFrame(data_dict)
        df.set_index('date', inplace=True)
        df.sort_index(inplace=True)
        
        return df

    def calculate_sma(self, df: pd.DataFrame, period: int = 20, 
                     price_column: str = 'close') -> np.ndarray:
        """
        Calculate Simple Moving Average.
        
        Args:
            df: DataFrame with stock data
            period: Period for SMA calculation
            price_column: Column to use for calculation
            
        Returns:
            Array of SMA values
        """
        try:
            prices = df[price_column].values
            sma = talib.SMA(prices, timeperiod=period)
            self.logger.debug(f"Calculated SMA({period}) with {len(sma)} values")
            return sma
        except Exception as e:
            self.logger.error(f"Error calculating SMA({period}): {str(e)}")
            raise

    def calculate_ema(self, df: pd.DataFrame, period: int = 12, 
                     price_column: str = 'close') -> np.ndarray:
        """
        Calculate Exponential Moving Average.
        
        Args:
            df: DataFrame with stock data
            period: Period for EMA calculation
            price_column: Column to use for calculation
            
        Returns:
            Array of EMA values
        """
        try:
            prices = df[price_column].values
            ema = talib.EMA(prices, timeperiod=period)
            self.logger.debug(f"Calculated EMA({period}) with {len(ema)} values")
            return ema
        except Exception as e:
            self.logger.error(f"Error calculating EMA({period}): {str(e)}")
            raise

    def calculate_macd(self, df: pd.DataFrame, fast_period: int = 12, 
                      slow_period: int = 26, signal_period: int = 9,
                      price_column: str = 'close') -> Dict[str, np.ndarray]:
        """
        Calculate MACD (Moving Average Convergence Divergence).
        
        Args:
            df: DataFrame with stock data
            fast_period: Fast EMA period
            slow_period: Slow EMA period
            signal_period: Signal line EMA period
            price_column: Column to use for calculation
            
        Returns:
            Dictionary with MACD line, signal line, and histogram
        """
        try:
            prices = df[price_column].values
            macd_line, signal_line, histogram = talib.MACD(
                prices, 
                fastperiod=fast_period,
                slowperiod=slow_period, 
                signalperiod=signal_period
            )
            
            result = {
                'macd_line': macd_line,
                'signal_line': signal_line,
                'histogram': histogram
            }
            
            self.logger.debug(f"Calculated MACD({fast_period},{slow_period},{signal_period})")
            return result
        except Exception as e:
            self.logger.error(f"Error calculating MACD: {str(e)}")
            raise

    def calculate_rsi(self, df: pd.DataFrame, period: int = 14,
                     price_column: str = 'close') -> np.ndarray:
        """
        Calculate RSI (Relative Strength Index).
        
        Args:
            df: DataFrame with stock data
            period: Period for RSI calculation
            price_column: Column to use for calculation
            
        Returns:
            Array of RSI values
        """
        try:
            prices = df[price_column].values
            rsi = talib.RSI(prices, timeperiod=period)
            self.logger.debug(f"Calculated RSI({period}) with {len(rsi)} values")
            return rsi
        except Exception as e:
            self.logger.error(f"Error calculating RSI({period}): {str(e)}")
            raise

    def calculate_bollinger_bands(self, df: pd.DataFrame, period: int = 20,
                                 std_dev: float = 2.0, price_column: str = 'close') -> Dict[str, np.ndarray]:
        """
        Calculate Bollinger Bands.
        
        Args:
            df: DataFrame with stock data
            period: Period for moving average
            std_dev: Number of standard deviations
            price_column: Column to use for calculation
            
        Returns:
            Dictionary with upper band, middle band (SMA), and lower band
        """
        try:
            prices = df[price_column].values
            upper_band, middle_band, lower_band = talib.BBANDS(
                prices,
                timeperiod=period,
                nbdevup=std_dev,
                nbdevdn=std_dev,
                matype=0  # Simple Moving Average
            )
            
            result = {
                'upper_band': upper_band,
                'middle_band': middle_band,
                'lower_band': lower_band
            }
            
            self.logger.debug(f"Calculated Bollinger Bands({period},{std_dev})")
            return result
        except Exception as e:
            self.logger.error(f"Error calculating Bollinger Bands: {str(e)}")
            raise

    def calculate_stochastic(self, df: pd.DataFrame, k_period: int = 14,
                           d_period: int = 3, d_ma_type: int = 0) -> Dict[str, np.ndarray]:
        """
        Calculate Stochastic Oscillator.
        
        Args:
            df: DataFrame with stock data
            k_period: Period for %K calculation
            d_period: Period for %D calculation
            d_ma_type: Moving average type for %D (0=SMA, 1=EMA)
            
        Returns:
            Dictionary with %K and %D values
        """
        try:
            high_prices = df['high'].values
            low_prices = df['low'].values
            close_prices = df['close'].values
            
            slowk, slowd = talib.STOCH(
                high_prices,
                low_prices,
                close_prices,
                fastk_period=k_period,
                slowk_period=3,
                slowk_matype=0,
                slowd_period=d_period,
                slowd_matype=d_ma_type
            )
            
            result = {
                'k_percent': slowk,
                'd_percent': slowd
            }
            
            self.logger.debug(f"Calculated Stochastic({k_period},{d_period})")
            return result
        except Exception as e:
            self.logger.error(f"Error calculating Stochastic: {str(e)}")
            raise

    def calculate_williams_r(self, df: pd.DataFrame, period: int = 14) -> np.ndarray:
        """
        Calculate Williams %R.
        
        Args:
            df: DataFrame with stock data
            period: Period for calculation
            
        Returns:
            Array of Williams %R values
        """
        try:
            high_prices = df['high'].values
            low_prices = df['low'].values
            close_prices = df['close'].values
            
            williams_r = talib.WILLR(high_prices, low_prices, close_prices, timeperiod=period)
            self.logger.debug(f"Calculated Williams %R({period})")
            return williams_r
        except Exception as e:
            self.logger.error(f"Error calculating Williams %R: {str(e)}")
            raise

    def calculate_cci(self, df: pd.DataFrame, period: int = 14) -> np.ndarray:
        """
        Calculate CCI (Commodity Channel Index).
        
        Args:
            df: DataFrame with stock data
            period: Period for calculation
            
        Returns:
            Array of CCI values
        """
        try:
            high_prices = df['high'].values
            low_prices = df['low'].values
            close_prices = df['close'].values
            
            cci = talib.CCI(high_prices, low_prices, close_prices, timeperiod=period)
            self.logger.debug(f"Calculated CCI({period})")
            return cci
        except Exception as e:
            self.logger.error(f"Error calculating CCI: {str(e)}")
            raise

    def calculate_all_indicators(self, stock_data: StockData, 
                               custom_periods: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Calculate all technical indicators for a stock.
        
        Args:
            stock_data: StockData object
            custom_periods: Custom periods for indicators
            
        Returns:
            Dictionary containing all calculated indicators
        """
        try:
            df = self.prepare_data(stock_data)
            
            # Default periods
            periods = {
                'sma_periods': [20, 50, 100, 200],
                'ema_periods': [12, 26, 50],
                'rsi_period': 14,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9,
                'bb_period': 20,
                'bb_std': 2.0,
                'stoch_k': 14,
                'stoch_d': 3,
                'williams_r_period': 14,
                'cci_period': 14
            }
            
            # Update with custom periods if provided
            if custom_periods:
                periods.update(custom_periods)

            indicators = {
                'symbol': stock_data.symbol,
                'calculation_date': datetime.utcnow(),
                'data_points': len(df),
                'indicators': {}
            }

            # Calculate trend indicators
            trend_indicators = {}
            
            # Simple Moving Averages
            sma_values = {}
            for period in periods['sma_periods']:
                sma_values[f'sma_{period}'] = self.calculate_sma(df, period).tolist()
            trend_indicators['sma'] = sma_values

            # Exponential Moving Averages
            ema_values = {}
            for period in periods['ema_periods']:
                ema_values[f'ema_{period}'] = self.calculate_ema(df, period).tolist()
            trend_indicators['ema'] = ema_values

            # MACD
            macd_result = self.calculate_macd(
                df, 
                periods['macd_fast'], 
                periods['macd_slow'], 
                periods['macd_signal']
            )
            trend_indicators['macd'] = {
                'macd_line': macd_result['macd_line'].tolist(),
                'signal_line': macd_result['signal_line'].tolist(),
                'histogram': macd_result['histogram'].tolist()
            }

            # Bollinger Bands
            bb_result = self.calculate_bollinger_bands(df, periods['bb_period'], periods['bb_std'])
            trend_indicators['bollinger_bands'] = {
                'upper_band': bb_result['upper_band'].tolist(),
                'middle_band': bb_result['middle_band'].tolist(),
                'lower_band': bb_result['lower_band'].tolist()
            }

            indicators['indicators']['trend'] = trend_indicators

            # Calculate momentum indicators
            momentum_indicators = {}

            # RSI
            rsi_values = self.calculate_rsi(df, periods['rsi_period'])
            momentum_indicators['rsi'] = {
                'values': rsi_values.tolist(),
                'period': periods['rsi_period']
            }

            # Stochastic
            stoch_result = self.calculate_stochastic(df, periods['stoch_k'], periods['stoch_d'])
            momentum_indicators['stochastic'] = {
                'k_percent': stoch_result['k_percent'].tolist(),
                'd_percent': stoch_result['d_percent'].tolist()
            }

            # Williams %R
            williams_r_values = self.calculate_williams_r(df, periods['williams_r_period'])
            momentum_indicators['williams_r'] = {
                'values': williams_r_values.tolist(),
                'period': periods['williams_r_period']
            }

            # CCI
            cci_values = self.calculate_cci(df, periods['cci_period'])
            momentum_indicators['cci'] = {
                'values': cci_values.tolist(),
                'period': periods['cci_period']
            }

            indicators['indicators']['momentum'] = momentum_indicators

            # Add dates for reference
            indicators['dates'] = df.index.strftime('%Y-%m-%d').tolist()

            self.logger.info(f"Calculated all indicators for {stock_data.symbol}")
            return indicators

        except Exception as e:
            self.logger.error(f"Error calculating indicators for {stock_data.symbol}: {str(e)}")
            raise

    def get_latest_values(self, indicators: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get the latest values from calculated indicators.
        
        Args:
            indicators: Dictionary of calculated indicators
            
        Returns:
            Dictionary with latest indicator values
        """
        try:
            latest = {
                'symbol': indicators['symbol'],
                'calculation_date': indicators['calculation_date'],
                'latest_values': {}
            }

            # Get latest trend indicators
            trend = indicators['indicators']['trend']
            latest_trend = {}

            # Latest SMA values
            sma_latest = {}
            for key, values in trend['sma'].items():
                if values and not np.isnan(values[-1]):
                    sma_latest[key] = values[-1]
            latest_trend['sma'] = sma_latest

            # Latest EMA values
            ema_latest = {}
            for key, values in trend['ema'].items():
                if values and not np.isnan(values[-1]):
                    ema_latest[key] = values[-1]
            latest_trend['ema'] = ema_latest

            # Latest MACD values
            macd = trend['macd']
            if macd['macd_line'] and not np.isnan(macd['macd_line'][-1]):
                latest_trend['macd'] = {
                    'macd_line': macd['macd_line'][-1],
                    'signal_line': macd['signal_line'][-1],
                    'histogram': macd['histogram'][-1]
                }

            # Latest Bollinger Bands
            bb = trend['bollinger_bands']
            if bb['upper_band'] and not np.isnan(bb['upper_band'][-1]):
                latest_trend['bollinger_bands'] = {
                    'upper_band': bb['upper_band'][-1],
                    'middle_band': bb['middle_band'][-1],
                    'lower_band': bb['lower_band'][-1]
                }

            latest['latest_values']['trend'] = latest_trend

            # Get latest momentum indicators
            momentum = indicators['indicators']['momentum']
            latest_momentum = {}

            # Latest RSI
            rsi_values = momentum['rsi']['values']
            if rsi_values and not np.isnan(rsi_values[-1]):
                latest_momentum['rsi'] = rsi_values[-1]

            # Latest Stochastic
            stoch = momentum['stochastic']
            if stoch['k_percent'] and not np.isnan(stoch['k_percent'][-1]):
                latest_momentum['stochastic'] = {
                    'k_percent': stoch['k_percent'][-1],
                    'd_percent': stoch['d_percent'][-1]
                }

            # Latest Williams %R
            williams_values = momentum['williams_r']['values']
            if williams_values and not np.isnan(williams_values[-1]):
                latest_momentum['williams_r'] = williams_values[-1]

            # Latest CCI
            cci_values = momentum['cci']['values']
            if cci_values and not np.isnan(cci_values[-1]):
                latest_momentum['cci'] = cci_values[-1]

            latest['latest_values']['momentum'] = latest_momentum

            return latest

        except Exception as e:
            self.logger.error(f"Error getting latest values: {str(e)}")
            raise

    def validate_data_sufficiency(self, df: pd.DataFrame, min_periods: int = 200) -> bool:
        """
        Validate if there's sufficient data for technical analysis.
        
        Args:
            df: DataFrame with stock data
            min_periods: Minimum number of data points required
            
        Returns:
            True if sufficient data, False otherwise
        """
        if len(df) < min_periods:
            self.logger.warning(f"Insufficient data: {len(df)} points, need at least {min_periods}")
            return False
        return True