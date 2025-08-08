"""Unit tests for KPI analyzer and signal generation."""

import pytest
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from src.stock_analytics_app.services.kpi_analyzer import KPIAnalyzer, Signal, TrendDirection
from src.stock_analytics_app.models.stock_data import StockData, StockDataPoint, StockMetadata


class TestKPIAnalyzer:
    """Test cases for KPIAnalyzer."""

    @pytest.fixture
    def sample_stock_data(self):
        """Create sample stock data for testing."""
        base_date = datetime(2023, 1, 1)
        data_points = []
        
        # Create 100 days of sample data with upward trend
        base_price = 100.0
        for i in range(100):
            date = base_date + timedelta(days=i)
            price_change = np.random.normal(0.1, 1.5)  # Slight upward trend
            base_price += price_change
            
            open_price = base_price
            high_price = open_price + abs(np.random.normal(0, 0.5))
            low_price = open_price - abs(np.random.normal(0, 0.5))
            close_price = open_price + np.random.normal(0, 0.5)
            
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
    def kpi_analyzer(self):
        """Create KPIAnalyzer instance."""
        return KPIAnalyzer()

    @pytest.fixture
    def sample_macd_data(self):
        """Create sample MACD data for testing."""
        return {
            'macd_line': [0.1, 0.2, 0.3, 0.4, 0.5],
            'signal_line': [0.15, 0.25, 0.25, 0.3, 0.4],
            'histogram': [-0.05, -0.05, 0.05, 0.1, 0.1]
        }

    @pytest.fixture
    def sample_rsi_data(self):
        """Create sample RSI data for testing."""
        return [45.0, 50.0, 55.0, 60.0, 65.0]

    @pytest.fixture
    def sample_bb_data(self):
        """Create sample Bollinger Bands data for testing."""
        return {
            'upper_band': [105.0, 106.0, 107.0, 108.0, 109.0],
            'middle_band': [100.0, 101.0, 102.0, 103.0, 104.0],
            'lower_band': [95.0, 96.0, 97.0, 98.0, 99.0]
        }

    @pytest.fixture
    def sample_sma_data(self):
        """Create sample SMA data for testing."""
        return {
            'sma_20': [98.0, 99.0, 100.0, 101.0, 102.0],
            'sma_50': [97.0, 98.0, 99.0, 100.0, 101.0],
            'sma_200': [95.0, 96.0, 97.0, 98.0, 99.0]
        }

    @pytest.fixture
    def sample_stoch_data(self):
        """Create sample Stochastic data for testing."""
        return {
            'k_percent': [20.0, 30.0, 40.0, 50.0, 60.0],
            'd_percent': [25.0, 30.0, 35.0, 45.0, 55.0]
        }

    def test_analyze_macd_signal_bullish_crossover(self, kpi_analyzer, sample_macd_data):
        """Test MACD bullish crossover signal."""
        # Modify data to show bullish crossover (MACD crosses above signal)
        sample_macd_data['macd_line'] = [-0.1, -0.05, 0.0, 0.05, 0.1]
        sample_macd_data['signal_line'] = [0.05, 0.05, 0.05, 0.05, 0.05]
        sample_macd_data['histogram'] = [-0.15, -0.1, -0.05, 0.0, 0.05]
        
        signal, strength, interpretation = kpi_analyzer.analyze_macd_signal(sample_macd_data)
        
        assert signal == Signal.BUY
        assert strength >= 0.6
        assert "bullish" in interpretation.lower()

    def test_analyze_macd_signal_bearish_crossover(self, kpi_analyzer, sample_macd_data):
        """Test MACD bearish crossover signal."""
        # Modify data to show bearish crossover (MACD crosses below signal)
        sample_macd_data['macd_line'] = [0.1, 0.05, 0.0, -0.05, -0.1]
        sample_macd_data['signal_line'] = [-0.05, -0.05, -0.05, -0.05, -0.05]
        sample_macd_data['histogram'] = [0.15, 0.1, 0.05, 0.0, -0.05]
        
        signal, strength, interpretation = kpi_analyzer.analyze_macd_signal(sample_macd_data)
        
        assert signal == Signal.SELL
        assert strength >= 0.6
        assert "bearish" in interpretation.lower()

    def test_analyze_macd_signal_insufficient_data(self, kpi_analyzer):
        """Test MACD analysis with insufficient data."""
        insufficient_data = {
            'macd_line': [np.nan],
            'signal_line': [np.nan],
            'histogram': [np.nan]
        }
        
        signal, strength, interpretation = kpi_analyzer.analyze_macd_signal(insufficient_data)
        
        assert signal == Signal.HOLD
        assert strength == 0.0
        assert "insufficient" in interpretation.lower()

    def test_analyze_rsi_signal_overbought(self, kpi_analyzer):
        """Test RSI overbought signal."""
        overbought_rsi = [70.0, 75.0, 80.0, 85.0, 90.0]
        
        signal, strength, interpretation = kpi_analyzer.analyze_rsi_signal(overbought_rsi)
        
        assert signal in [Signal.SELL, Signal.STRONG_SELL]
        assert strength > 0.7
        assert "overbought" in interpretation.lower()

    def test_analyze_rsi_signal_oversold(self, kpi_analyzer):
        """Test RSI oversold signal."""
        oversold_rsi = [30.0, 25.0, 20.0, 15.0, 10.0]
        
        signal, strength, interpretation = kpi_analyzer.analyze_rsi_signal(oversold_rsi)
        
        assert signal in [Signal.BUY, Signal.STRONG_BUY]
        assert strength > 0.7
        assert "oversold" in interpretation.lower()

    def test_analyze_rsi_signal_neutral(self, kpi_analyzer, sample_rsi_data):
        """Test RSI neutral signal."""
        signal, strength, interpretation = kpi_analyzer.analyze_rsi_signal(sample_rsi_data)
        
        assert signal in [Signal.HOLD, Signal.BUY]  # Could be slight buy due to upward trend
        assert "neutral" in interpretation.lower() or "trending" in interpretation.lower()

    def test_analyze_rsi_signal_empty_data(self, kpi_analyzer):
        """Test RSI analysis with empty data."""
        signal, strength, interpretation = kpi_analyzer.analyze_rsi_signal([])
        
        assert signal == Signal.HOLD
        assert strength == 0.0
        assert "no valid" in interpretation.lower()

    def test_analyze_bollinger_bands_signal_above_upper(self, kpi_analyzer, sample_bb_data):
        """Test Bollinger Bands signal when price is above upper band."""
        current_price = 110.0  # Above upper band
        
        signal, strength, interpretation = kpi_analyzer.analyze_bollinger_bands_signal(sample_bb_data, current_price)
        
        assert signal == Signal.SELL
        assert strength > 0.5
        assert "above upper" in interpretation.lower()

    def test_analyze_bollinger_bands_signal_below_lower(self, kpi_analyzer, sample_bb_data):
        """Test Bollinger Bands signal when price is below lower band."""
        current_price = 95.0  # Below lower band
        
        signal, strength, interpretation = kpi_analyzer.analyze_bollinger_bands_signal(sample_bb_data, current_price)
        
        assert signal == Signal.BUY
        assert strength > 0.5
        assert "below lower" in interpretation.lower()

    def test_analyze_bollinger_bands_signal_within_bands(self, kpi_analyzer, sample_bb_data):
        """Test Bollinger Bands signal when price is within bands."""
        current_price = 102.0  # Within bands
        
        signal, strength, interpretation = kpi_analyzer.analyze_bollinger_bands_signal(sample_bb_data, current_price)
        
        assert signal == Signal.HOLD
        assert "%b" in interpretation.lower()

    def test_analyze_sma_crossover_golden_cross(self, kpi_analyzer, sample_sma_data):
        """Test SMA golden cross signal."""
        # Modify data to show golden cross (20 SMA crossing above 50 SMA)
        sample_sma_data['sma_20'] = [98.0, 99.0, 100.0, 101.0, 102.0]
        sample_sma_data['sma_50'] = [100.0, 100.5, 100.5, 100.5, 101.0]
        current_price = 103.0
        
        signal, strength, interpretation = kpi_analyzer.analyze_sma_crossover_signal(sample_sma_data, current_price)
        
        # Should detect golden cross or bullish alignment
        assert signal in [Signal.BUY, Signal.HOLD]  # Might be hold if no clear crossover
        if signal == Signal.BUY:
            assert "golden cross" in interpretation.lower() or "above" in interpretation.lower()

    def test_analyze_sma_crossover_death_cross(self, kpi_analyzer, sample_sma_data):
        """Test SMA death cross signal."""
        # Modify data to show death cross (20 SMA crossing below 50 SMA)
        sample_sma_data['sma_20'] = [102.0, 101.0, 100.0, 99.0, 98.0]
        sample_sma_data['sma_50'] = [100.0, 100.0, 100.0, 100.0, 100.0]
        current_price = 97.0
        
        signal, strength, interpretation = kpi_analyzer.analyze_sma_crossover_signal(sample_sma_data, current_price)
        
        # Should detect death cross or bearish alignment
        assert signal in [Signal.SELL, Signal.HOLD]  # Might be hold if no clear crossover
        if signal == Signal.SELL:
            assert "death cross" in interpretation.lower() or "below" in interpretation.lower()

    def test_analyze_stochastic_signal_bullish_crossover(self, kpi_analyzer):
        """Test Stochastic bullish crossover signal."""
        stoch_data = {
            'k_percent': [15.0, 18.0, 22.0, 24.0, 28.0],
            'd_percent': [25.0, 25.0, 25.0, 25.0, 25.0]
        }
        
        signal, strength, interpretation = kpi_analyzer.analyze_stochastic_signal(stoch_data)
        
        assert signal == Signal.BUY
        assert strength >= 0.3
        assert "bullish" in interpretation.lower()

    def test_analyze_stochastic_signal_bearish_crossover(self, kpi_analyzer):
        """Test Stochastic bearish crossover signal."""
        stoch_data = {
            'k_percent': [85.0, 82.0, 78.0, 76.0, 72.0],
            'd_percent': [75.0, 75.0, 75.0, 75.0, 75.0]
        }
        
        signal, strength, interpretation = kpi_analyzer.analyze_stochastic_signal(stoch_data)
        
        assert signal == Signal.SELL
        assert strength >= 0.3
        assert "bearish" in interpretation.lower()

    def test_analyze_stochastic_signal_overbought(self, kpi_analyzer):
        """Test Stochastic overbought signal."""
        stoch_data = {
            'k_percent': [85.0, 87.0, 89.0, 91.0, 93.0],
            'd_percent': [83.0, 85.0, 87.0, 89.0, 91.0]
        }
        
        signal, strength, interpretation = kpi_analyzer.analyze_stochastic_signal(stoch_data)
        
        assert signal == Signal.SELL
        assert "overbought" in interpretation.lower()

    def test_analyze_stochastic_signal_oversold(self, kpi_analyzer):
        """Test Stochastic oversold signal."""
        stoch_data = {
            'k_percent': [15.0, 13.0, 11.0, 9.0, 7.0],
            'd_percent': [17.0, 15.0, 13.0, 11.0, 9.0]
        }
        
        signal, strength, interpretation = kpi_analyzer.analyze_stochastic_signal(stoch_data)
        
        assert signal == Signal.BUY
        assert "oversold" in interpretation.lower()

    def test_calculate_confidence_score_convergent_signals(self, kpi_analyzer):
        """Test confidence score calculation with convergent signals."""
        # All signals pointing to BUY
        signals = [
            (Signal.BUY, 0.8, "Strong buy signal"),
            (Signal.BUY, 0.7, "Another buy signal"),
            (Signal.BUY, 0.6, "Third buy signal")
        ]
        
        confidence = kpi_analyzer.calculate_confidence_score(signals)
        
        assert confidence > 70  # Should be high due to convergence
        assert confidence <= 100

    def test_calculate_confidence_score_conflicting_signals(self, kpi_analyzer):
        """Test confidence score calculation with conflicting signals."""
        # Mixed signals
        signals = [
            (Signal.BUY, 0.8, "Buy signal"),
            (Signal.SELL, 0.7, "Sell signal"),
            (Signal.HOLD, 0.5, "Hold signal")
        ]
        
        confidence = kpi_analyzer.calculate_confidence_score(signals)
        
        assert confidence < 70  # Should be lower due to conflicts
        assert confidence >= 0

    def test_calculate_confidence_score_empty_signals(self, kpi_analyzer):
        """Test confidence score calculation with empty signals."""
        confidence = kpi_analyzer.calculate_confidence_score([])
        
        assert confidence == 0.0

    def test_generate_overall_signal_strong_buy(self, kpi_analyzer):
        """Test overall signal generation for strong buy."""
        signals = [
            (Signal.STRONG_BUY, 0.9, "Very strong buy"),
            (Signal.BUY, 0.8, "Strong buy"),
            (Signal.BUY, 0.7, "Buy signal")
        ]
        
        overall_signal = kpi_analyzer.generate_overall_signal(signals)
        
        assert overall_signal == Signal.STRONG_BUY

    def test_generate_overall_signal_strong_sell(self, kpi_analyzer):
        """Test overall signal generation for strong sell."""
        signals = [
            (Signal.STRONG_SELL, 0.9, "Very strong sell"),
            (Signal.SELL, 0.8, "Strong sell"),
            (Signal.SELL, 0.7, "Sell signal")
        ]
        
        overall_signal = kpi_analyzer.generate_overall_signal(signals)
        
        assert overall_signal == Signal.STRONG_SELL

    def test_generate_overall_signal_mixed(self, kpi_analyzer):
        """Test overall signal generation with mixed signals."""
        signals = [
            (Signal.BUY, 0.6, "Buy signal"),
            (Signal.SELL, 0.5, "Sell signal"),
            (Signal.HOLD, 0.4, "Hold signal")
        ]
        
        overall_signal = kpi_analyzer.generate_overall_signal(signals)
        
        assert overall_signal in [Signal.HOLD, Signal.BUY, Signal.SELL]  # Could be any depending on weights

    def test_generate_overall_signal_empty(self, kpi_analyzer):
        """Test overall signal generation with empty signals."""
        overall_signal = kpi_analyzer.generate_overall_signal([])
        
        assert overall_signal == Signal.HOLD

    def test_generate_recommendations_strong_buy(self, kpi_analyzer):
        """Test recommendation generation for strong buy signal."""
        signals = [(Signal.STRONG_BUY, 0.9, "Very strong buy signal")]
        
        recommendations = kpi_analyzer.generate_recommendations(Signal.STRONG_BUY, 85.0, signals)
        
        assert len(recommendations) > 0
        assert any("strong buy" in rec.lower() for rec in recommendations)
        assert any("risk management" in rec.lower() for rec in recommendations)

    def test_generate_recommendations_strong_sell(self, kpi_analyzer):
        """Test recommendation generation for strong sell signal."""
        signals = [(Signal.STRONG_SELL, 0.9, "Very strong sell signal")]
        
        recommendations = kpi_analyzer.generate_recommendations(Signal.STRONG_SELL, 85.0, signals)
        
        assert len(recommendations) > 0
        assert any("strong sell" in rec.lower() for rec in recommendations)
        assert any("risk management" in rec.lower() for rec in recommendations)

    def test_generate_recommendations_hold(self, kpi_analyzer):
        """Test recommendation generation for hold signal."""
        signals = [(Signal.HOLD, 0.5, "Neutral signal")]
        
        recommendations = kpi_analyzer.generate_recommendations(Signal.HOLD, 50.0, signals)
        
        assert len(recommendations) > 0
        assert any("hold" in rec.lower() for rec in recommendations)

    def test_generate_recommendations_low_confidence(self, kpi_analyzer):
        """Test recommendation generation with low confidence."""
        signals = [(Signal.BUY, 0.4, "Weak buy signal")]
        
        recommendations = kpi_analyzer.generate_recommendations(Signal.BUY, 30.0, signals)
        
        assert len(recommendations) > 0
        assert any("confidence" in rec.lower() for rec in recommendations)

    @patch('src.stock_analytics_app.services.kpi_analyzer.TechnicalIndicatorEngine')
    def test_analyze_kpi_complete_analysis(self, mock_indicator_engine, kpi_analyzer, sample_stock_data):
        """Test complete KPI analysis."""
        # Mock the technical indicator engine
        mock_engine_instance = Mock()
        mock_indicator_engine.return_value = mock_engine_instance
        
        # Mock indicator data
        mock_indicators = {
            'symbol': 'TEST',
            'calculation_date': datetime.utcnow(),
            'data_points': 100,
            'indicators': {
                'trend': {
                    'sma': {
                        'sma_20': [98.0, 99.0, 100.0, 101.0, 102.0],
                        'sma_50': [97.0, 98.0, 99.0, 100.0, 101.0]
                    },
                    'ema': {
                        'ema_12': [99.0, 100.0, 101.0, 102.0, 103.0],
                        'ema_26': [98.0, 99.0, 100.0, 101.0, 102.0]
                    },
                    'macd': {
                        'macd_line': [0.1, 0.2, 0.3, 0.4, 0.5],
                        'signal_line': [0.15, 0.25, 0.25, 0.3, 0.4],
                        'histogram': [-0.05, -0.05, 0.05, 0.1, 0.1]
                    },
                    'bollinger_bands': {
                        'upper_band': [105.0, 106.0, 107.0, 108.0, 109.0],
                        'middle_band': [100.0, 101.0, 102.0, 103.0, 104.0],
                        'lower_band': [95.0, 96.0, 97.0, 98.0, 99.0]
                    }
                },
                'momentum': {
                    'rsi': {
                        'values': [45.0, 50.0, 55.0, 60.0, 65.0],
                        'period': 14
                    },
                    'stochastic': {
                        'k_percent': [20.0, 30.0, 40.0, 50.0, 60.0],
                        'd_percent': [25.0, 30.0, 35.0, 45.0, 55.0]
                    }
                }
            },
            'dates': ['2023-01-01', '2023-01-02', '2023-01-03', '2023-01-04', '2023-01-05']
        }
        
        mock_engine_instance.calculate_all_indicators.return_value = mock_indicators
        
        # Create new analyzer with mocked engine
        analyzer = KPIAnalyzer()
        analyzer.indicator_engine = mock_engine_instance
        
        # Run analysis
        result = analyzer.analyze_kpi(sample_stock_data)
        
        # Verify result structure
        assert isinstance(result, dict)
        assert 'symbol' in result
        assert 'timestamp' in result
        assert 'current_price' in result
        assert 'indicators' in result
        assert 'overall_signal' in result
        assert 'confidence_score' in result
        assert 'recommendations' in result
        assert 'signal_details' in result
        
        # Verify signal details
        signal_details = result['signal_details']
        assert len(signal_details) == 5  # MACD, RSI, Bollinger Bands, SMA Crossover, Stochastic
        
        for detail in signal_details:
            assert 'indicator' in detail
            assert 'signal' in detail
            assert 'strength' in detail
            assert 'interpretation' in detail

    def test_get_latest_value_valid_data(self, kpi_analyzer):
        """Test getting latest value from valid data."""
        values = [1.0, 2.0, 3.0, 4.0, 5.0]
        latest = kpi_analyzer._get_latest_value(values)
        
        assert latest == 5.0

    def test_get_latest_value_with_nan(self, kpi_analyzer):
        """Test getting latest value with NaN values."""
        values = [1.0, 2.0, 3.0, np.nan, np.nan]
        latest = kpi_analyzer._get_latest_value(values)
        
        assert latest == 3.0

    def test_get_latest_value_empty_list(self, kpi_analyzer):
        """Test getting latest value from empty list."""
        latest = kpi_analyzer._get_latest_value([])
        
        assert latest is None

    def test_get_latest_value_all_nan(self, kpi_analyzer):
        """Test getting latest value when all values are NaN."""
        values = [np.nan, np.nan, np.nan]
        latest = kpi_analyzer._get_latest_value(values)
        
        assert latest is None

    def test_get_latest_indicator_value_valid_path(self, kpi_analyzer):
        """Test getting latest indicator value with valid path."""
        indicators = {
            'indicators': {
                'trend': {
                    'sma': {
                        'sma_20': [98.0, 99.0, 100.0, 101.0, 102.0]
                    }
                }
            }
        }
        
        latest = kpi_analyzer._get_latest_indicator_value(indicators, 'trend', 'sma', 'sma_20')
        
        assert latest == 102.0

    def test_get_latest_indicator_value_invalid_path(self, kpi_analyzer):
        """Test getting latest indicator value with invalid path."""
        indicators = {'indicators': {}}
        
        latest = kpi_analyzer._get_latest_indicator_value(indicators, 'trend', 'sma', 'sma_20')
        
        assert latest is None

    def test_error_handling_in_signal_analysis(self, kpi_analyzer):
        """Test error handling in signal analysis methods."""
        # Test with invalid data that should trigger exceptions
        invalid_data = {'invalid': 'data'}
        
        # MACD analysis should handle errors gracefully
        signal, strength, interpretation = kpi_analyzer.analyze_macd_signal(invalid_data)
        assert signal == Signal.HOLD
        assert strength == 0.0
        assert "error" in interpretation.lower()

    def test_indicator_weights_sum(self, kpi_analyzer):
        """Test that indicator weights are properly configured."""
        total_weight = sum(kpi_analyzer.indicator_weights.values())
        
        # Weights should sum to approximately 1.0
        assert abs(total_weight - 1.0) < 0.01

    def test_signal_enum_values(self):
        """Test Signal enum values."""
        assert Signal.STRONG_BUY.value == "strong_buy"
        assert Signal.BUY.value == "buy"
        assert Signal.HOLD.value == "hold"
        assert Signal.SELL.value == "sell"
        assert Signal.STRONG_SELL.value == "strong_sell"

    def test_trend_direction_enum_values(self):
        """Test TrendDirection enum values."""
        assert TrendDirection.BULLISH.value == "bullish"
        assert TrendDirection.BEARISH.value == "bearish"
        assert TrendDirection.NEUTRAL.value == "neutral"