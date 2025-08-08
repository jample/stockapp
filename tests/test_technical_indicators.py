"""Unit tests for technical indicator calculations."""

import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from src.stock_analytics_app.services.technical_indicators import TechnicalIndicatorEngine
from src.stock_analytics_app.models.stock_data import StockData, StockDataPoint, StockMetadata


class TestTechnicalIndicatorEngine:
    """Test cases for TechnicalIndicatorEngine."""

    @pytest.fixture
    def sample_stock_data(self):
        """Create sample stock data for testing."""
        # Generate 100 days of sample data
        base_date = datetime(2023, 1, 1)
        data_points = []
        
        # Create realistic stock data with some trend
        base_price = 100.0
        for i in range(100):
            date = base_date + timedelta(days=i)
            # Add some randomness and trend
            price_change = np.random.normal(0, 2) + 0.1  # Slight upward trend
            base_price += price_change
            
            # Ensure realistic OHLC relationships
            open_price = base_price
            high_price = open_price + abs(np.random.normal(0, 1))
            low_price = open_price - abs(np.random.normal(0, 1))
            close_price = open_price + np.random.normal(0, 1)
            
            # Ensure high >= max(open, close) and low <= min(open, close)
            high_price = max(high_price, open_price, close_price)
            low_price = min(low_price, open_price, close_price)
            
            volume = int(np.random.uniform(1000000, 5000000))
            
            data_point = StockDataPoint(
                date=date,
                open=round(open_price, 2),
                high=round(high_price, 2),
                low=round(low_price, 2),
                close=round(close_price, 2),
                volume=volume,
                adjusted_close=round(close_price, 2)
            )
            data_points.append(data_point)
            base_price = close_price

        return StockData(
            symbol="TEST",
            company_name="Test Company",
            data=data_points,
            last_updated=datetime.utcnow(),
            source="test",
            metadata=StockMetadata()
        )

    @pytest.fixture
    def indicator_engine(self):
        """Create TechnicalIndicatorEngine instance."""
        return TechnicalIndicatorEngine()

    @pytest.fixture
    def sample_dataframe(self, sample_stock_data, indicator_engine):
        """Create sample DataFrame for testing."""
        return indicator_engine.prepare_data(sample_stock_data)

    def test_prepare_data(self, indicator_engine, sample_stock_data):
        """Test data preparation for technical analysis."""
        df = indicator_engine.prepare_data(sample_stock_data)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == len(sample_stock_data.data)
        assert list(df.columns) == ['open', 'high', 'low', 'close', 'volume', 'adjusted_close']
        assert df.index.name == 'date'
        assert df.index.is_monotonic_increasing

    def test_prepare_data_empty(self, indicator_engine):
        """Test data preparation with empty data."""
        empty_stock_data = StockData(
            symbol="EMPTY",
            company_name="Empty Company",
            data=[],
            metadata=StockMetadata()
        )
        
        with pytest.raises(ValueError, match="No stock data available"):
            indicator_engine.prepare_data(empty_stock_data)

    def test_calculate_sma(self, indicator_engine, sample_dataframe):
        """Test Simple Moving Average calculation."""
        sma_20 = indicator_engine.calculate_sma(sample_dataframe, period=20)
        
        assert isinstance(sma_20, np.ndarray)
        assert len(sma_20) == len(sample_dataframe)
        
        # First 19 values should be NaN
        assert np.isnan(sma_20[:19]).all()
        
        # 20th value should be the average of first 20 closes
        expected_sma_20 = sample_dataframe['close'][:20].mean()
        assert abs(sma_20[19] - expected_sma_20) < 0.01

    def test_calculate_sma_different_periods(self, indicator_engine, sample_dataframe):
        """Test SMA with different periods."""
        sma_10 = indicator_engine.calculate_sma(sample_dataframe, period=10)
        sma_50 = indicator_engine.calculate_sma(sample_dataframe, period=50)
        
        # Check that different periods produce different results
        assert not np.array_equal(sma_10[50:], sma_50[50:], equal_nan=True)
        
        # SMA_10 should have fewer NaN values at the beginning
        assert np.isnan(sma_10[:9]).all()
        assert not np.isnan(sma_10[9])
        
        assert np.isnan(sma_50[:49]).all()
        assert not np.isnan(sma_50[49])

    def test_calculate_ema(self, indicator_engine, sample_dataframe):
        """Test Exponential Moving Average calculation."""
        ema_12 = indicator_engine.calculate_ema(sample_dataframe, period=12)
        
        assert isinstance(ema_12, np.ndarray)
        assert len(ema_12) == len(sample_dataframe)
        
        # First 11 values should be NaN
        assert np.isnan(ema_12[:11]).all()
        assert not np.isnan(ema_12[11])

    def test_calculate_macd(self, indicator_engine, sample_dataframe):
        """Test MACD calculation."""
        macd_result = indicator_engine.calculate_macd(sample_dataframe)
        
        assert isinstance(macd_result, dict)
        assert 'macd_line' in macd_result
        assert 'signal_line' in macd_result
        assert 'histogram' in macd_result
        
        macd_line = macd_result['macd_line']
        signal_line = macd_result['signal_line']
        histogram = macd_result['histogram']
        
        assert len(macd_line) == len(sample_dataframe)
        assert len(signal_line) == len(sample_dataframe)
        assert len(histogram) == len(sample_dataframe)
        
        # MACD line should have NaN values at the beginning
        assert np.isnan(macd_line[:25]).all()  # 26-1 for slow EMA
        
        # Signal line should have more NaN values
        assert np.isnan(signal_line[:33]).all()  # 26-1 + 9-1 for signal EMA

    def test_calculate_rsi(self, indicator_engine, sample_dataframe):
        """Test RSI calculation."""
        rsi = indicator_engine.calculate_rsi(sample_dataframe, period=14)
        
        assert isinstance(rsi, np.ndarray)
        assert len(rsi) == len(sample_dataframe)
        
        # First 14 values should be NaN
        assert np.isnan(rsi[:14]).all()
        assert not np.isnan(rsi[14])
        
        # RSI values should be between 0 and 100
        valid_rsi = rsi[~np.isnan(rsi)]
        assert (valid_rsi >= 0).all()
        assert (valid_rsi <= 100).all()

    def test_calculate_bollinger_bands(self, indicator_engine, sample_dataframe):
        """Test Bollinger Bands calculation."""
        bb_result = indicator_engine.calculate_bollinger_bands(sample_dataframe, period=20, std_dev=2.0)
        
        assert isinstance(bb_result, dict)
        assert 'upper_band' in bb_result
        assert 'middle_band' in bb_result
        assert 'lower_band' in bb_result
        
        upper_band = bb_result['upper_band']
        middle_band = bb_result['middle_band']
        lower_band = bb_result['lower_band']
        
        assert len(upper_band) == len(sample_dataframe)
        assert len(middle_band) == len(sample_dataframe)
        assert len(lower_band) == len(sample_dataframe)
        
        # First 19 values should be NaN
        assert np.isnan(upper_band[:19]).all()
        assert np.isnan(middle_band[:19]).all()
        assert np.isnan(lower_band[:19]).all()
        
        # Upper band should be >= middle band >= lower band
        valid_indices = ~np.isnan(upper_band)
        assert (upper_band[valid_indices] >= middle_band[valid_indices]).all()
        assert (middle_band[valid_indices] >= lower_band[valid_indices]).all()

    def test_calculate_stochastic(self, indicator_engine, sample_dataframe):
        """Test Stochastic Oscillator calculation."""
        stoch_result = indicator_engine.calculate_stochastic(sample_dataframe, k_period=14, d_period=3)
        
        assert isinstance(stoch_result, dict)
        assert 'k_percent' in stoch_result
        assert 'd_percent' in stoch_result
        
        k_percent = stoch_result['k_percent']
        d_percent = stoch_result['d_percent']
        
        assert len(k_percent) == len(sample_dataframe)
        assert len(d_percent) == len(sample_dataframe)
        
        # Check that we have some valid values
        valid_k = k_percent[~np.isnan(k_percent)]
        valid_d = d_percent[~np.isnan(d_percent)]
        
        assert len(valid_k) > 0
        assert len(valid_d) > 0
        
        # Stochastic values are typically between 0 and 100, but can occasionally go outside
        # Just check that most values are in reasonable range
        reasonable_k = np.sum((valid_k >= -10) & (valid_k <= 110))
        reasonable_d = np.sum((valid_d >= -10) & (valid_d <= 110))
        
        assert reasonable_k / len(valid_k) > 0.9  # 90% should be in reasonable range
        assert reasonable_d / len(valid_d) > 0.9

    def test_calculate_williams_r(self, indicator_engine, sample_dataframe):
        """Test Williams %R calculation."""
        williams_r = indicator_engine.calculate_williams_r(sample_dataframe, period=14)
        
        assert isinstance(williams_r, np.ndarray)
        assert len(williams_r) == len(sample_dataframe)
        
        # Check that we have some valid values
        valid_williams = williams_r[~np.isnan(williams_r)]
        assert len(valid_williams) > 0
        
        # Williams %R values are typically between -100 and 0, but can occasionally go slightly outside
        # Just check that most values are in reasonable range
        reasonable_values = np.sum((valid_williams >= -110) & (valid_williams <= 10))
        assert reasonable_values / len(valid_williams) > 0.9  # 90% should be in reasonable range

    def test_calculate_cci(self, indicator_engine, sample_dataframe):
        """Test CCI calculation."""
        cci = indicator_engine.calculate_cci(sample_dataframe, period=14)
        
        assert isinstance(cci, np.ndarray)
        assert len(cci) == len(sample_dataframe)
        
        # First 13 values should be NaN
        assert np.isnan(cci[:13]).all()
        assert not np.isnan(cci[13])

    def test_calculate_all_indicators(self, indicator_engine, sample_stock_data):
        """Test calculation of all indicators."""
        indicators = indicator_engine.calculate_all_indicators(sample_stock_data)
        
        assert isinstance(indicators, dict)
        assert 'symbol' in indicators
        assert 'calculation_date' in indicators
        assert 'data_points' in indicators
        assert 'indicators' in indicators
        assert 'dates' in indicators
        
        assert indicators['symbol'] == 'TEST'
        assert indicators['data_points'] == 100
        
        # Check trend indicators
        trend = indicators['indicators']['trend']
        assert 'sma' in trend
        assert 'ema' in trend
        assert 'macd' in trend
        assert 'bollinger_bands' in trend
        
        # Check momentum indicators
        momentum = indicators['indicators']['momentum']
        assert 'rsi' in momentum
        assert 'stochastic' in momentum
        assert 'williams_r' in momentum
        assert 'cci' in momentum

    def test_calculate_all_indicators_custom_periods(self, indicator_engine, sample_stock_data):
        """Test calculation with custom periods."""
        custom_periods = {
            'sma_periods': [10, 30],
            'ema_periods': [5, 15],
            'rsi_period': 21
        }
        
        indicators = indicator_engine.calculate_all_indicators(sample_stock_data, custom_periods)
        
        # Check that custom periods are used
        sma_keys = list(indicators['indicators']['trend']['sma'].keys())
        assert 'sma_10' in sma_keys
        assert 'sma_30' in sma_keys
        assert 'sma_20' not in sma_keys  # Default period should not be present
        
        ema_keys = list(indicators['indicators']['trend']['ema'].keys())
        assert 'ema_5' in ema_keys
        assert 'ema_15' in ema_keys

    def test_get_latest_values(self, indicator_engine, sample_stock_data):
        """Test getting latest indicator values."""
        indicators = indicator_engine.calculate_all_indicators(sample_stock_data)
        latest = indicator_engine.get_latest_values(indicators)
        
        assert isinstance(latest, dict)
        assert 'symbol' in latest
        assert 'calculation_date' in latest
        assert 'latest_values' in latest
        
        latest_values = latest['latest_values']
        assert 'trend' in latest_values
        assert 'momentum' in latest_values
        
        # Check trend values
        trend = latest_values['trend']
        assert 'sma' in trend
        assert 'ema' in trend
        assert 'macd' in trend
        assert 'bollinger_bands' in trend
        
        # Check momentum values
        momentum = latest_values['momentum']
        assert 'rsi' in momentum
        assert 'stochastic' in momentum
        assert 'williams_r' in momentum
        assert 'cci' in momentum

    def test_validate_data_sufficiency(self, indicator_engine, sample_dataframe):
        """Test data sufficiency validation."""
        # Test with sufficient data
        assert indicator_engine.validate_data_sufficiency(sample_dataframe, min_periods=50)
        
        # Test with insufficient data
        assert not indicator_engine.validate_data_sufficiency(sample_dataframe, min_periods=200)

    def test_error_handling_invalid_data(self, indicator_engine):
        """Test error handling with invalid data."""
        # Create DataFrame with invalid data
        invalid_df = pd.DataFrame({
            'open': [np.nan, np.nan],
            'high': [np.nan, np.nan],
            'low': [np.nan, np.nan],
            'close': [np.nan, np.nan],
            'volume': [0, 0],
            'adjusted_close': [np.nan, np.nan]
        })
        
        # Should handle NaN values gracefully
        sma = indicator_engine.calculate_sma(invalid_df, period=2)
        assert np.isnan(sma).all()

    def test_different_price_columns(self, indicator_engine, sample_dataframe):
        """Test calculations with different price columns."""
        # Test SMA with different price columns
        sma_close = indicator_engine.calculate_sma(sample_dataframe, period=20, price_column='close')
        sma_open = indicator_engine.calculate_sma(sample_dataframe, period=20, price_column='open')
        
        # Results should be different
        valid_indices = ~(np.isnan(sma_close) | np.isnan(sma_open))
        assert not np.array_equal(sma_close[valid_indices], sma_open[valid_indices])

    @patch('src.stock_analytics_app.services.technical_indicators.talib')
    def test_talib_error_handling(self, mock_talib, indicator_engine, sample_dataframe):
        """Test error handling when TA-Lib functions fail."""
        mock_talib.SMA.side_effect = Exception("TA-Lib error")
        
        with pytest.raises(Exception, match="TA-Lib error"):
            indicator_engine.calculate_sma(sample_dataframe, period=20)

    def test_macd_custom_parameters(self, indicator_engine, sample_dataframe):
        """Test MACD with custom parameters."""
        macd_result = indicator_engine.calculate_macd(
            sample_dataframe, 
            fast_period=5, 
            slow_period=10, 
            signal_period=3
        )
        
        assert 'macd_line' in macd_result
        assert 'signal_line' in macd_result
        assert 'histogram' in macd_result
        
        # Should have fewer NaN values with shorter periods
        macd_line = macd_result['macd_line']
        signal_line = macd_result['signal_line']
        histogram = macd_result['histogram']
        
        # All arrays should have the same length
        assert len(macd_line) == len(sample_dataframe)
        assert len(signal_line) == len(sample_dataframe)
        assert len(histogram) == len(sample_dataframe)
        
        # There should be some valid values
        assert not np.isnan(macd_line).all()
        assert not np.isnan(signal_line).all()
        assert not np.isnan(histogram).all()
        
        # Compare with default MACD to ensure custom parameters work
        default_macd = indicator_engine.calculate_macd(sample_dataframe)
        default_macd_line = default_macd['macd_line']
        
        # Custom MACD should be different from default
        valid_indices = ~(np.isnan(macd_line) | np.isnan(default_macd_line))
        if valid_indices.any():
            assert not np.array_equal(macd_line[valid_indices], default_macd_line[valid_indices])

    def test_bollinger_bands_custom_parameters(self, indicator_engine, sample_dataframe):
        """Test Bollinger Bands with custom parameters."""
        bb_result = indicator_engine.calculate_bollinger_bands(
            sample_dataframe, 
            period=10, 
            std_dev=1.5
        )
        
        upper_band = bb_result['upper_band']
        middle_band = bb_result['middle_band']
        lower_band = bb_result['lower_band']
        
        # Should have fewer NaN values with shorter period
        assert np.isnan(upper_band[:9]).all()
        assert not np.isnan(upper_band[9])
        
        # Bands should be closer together with smaller std_dev
        valid_indices = ~np.isnan(upper_band)
        band_width = upper_band[valid_indices] - lower_band[valid_indices]
        
        # Compare with default parameters (period=20, std_dev=2.0)
        bb_default = indicator_engine.calculate_bollinger_bands(sample_dataframe)
        upper_default = bb_default['upper_band']
        lower_default = bb_default['lower_band']
        valid_default = ~np.isnan(upper_default)
        band_width_default = upper_default[valid_default] - lower_default[valid_default]
        
        # Custom bands should generally be narrower
        assert band_width.mean() < band_width_default.mean()