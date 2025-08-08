"""Integration tests for Yahoo Finance data fetcher and validator."""

import pytest
from unittest.mock import Mock, patch
import pandas as pd
from datetime import datetime

from src.stock_analytics_app.services.yahoo_finance_fetcher import YahooFinanceFetcher
from src.stock_analytics_app.services.data_validator import DataValidator


class TestIntegration:
    """Integration tests for the complete data fetching and validation workflow."""

    @pytest.fixture
    def mock_db(self):
        """Create mock MongoDB database."""
        db = Mock()
        stocks_collection = Mock()
        logs_collection = Mock()
        
        def getitem_side_effect(key):
            if key == "stocks":
                return stocks_collection
            elif key == "update_logs":
                return logs_collection
            else:
                return Mock()
        
        db.__getitem__ = Mock(side_effect=getitem_side_effect)
        return db

    @pytest.fixture
    def sample_hist_data(self):
        """Create sample historical data DataFrame."""
        dates = pd.date_range(start='2024-01-01', periods=10, freq='D')
        return pd.DataFrame({
            'Open': [100.0 + i for i in range(10)],
            'High': [105.0 + i for i in range(10)],
            'Low': [95.0 + i for i in range(10)],
            'Close': [102.0 + i for i in range(10)],
            'Volume': [1000000 + i * 10000 for i in range(10)]
        }, index=dates)

    @pytest.fixture
    def sample_company_info(self):
        """Create sample company info."""
        return {
            "longName": "Apple Inc.",
            "currency": "USD",
            "exchange": "NASDAQ",
            "exchangeTimezoneName": "America/New_York",
            "sector": "Technology",
            "industry": "Consumer Electronics",
            "marketCap": 3000000000000
        }

    @patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker')
    def test_complete_fetch_validate_save_workflow(self, mock_ticker, mock_db, 
                                                  sample_hist_data, sample_company_info):
        """Test the complete workflow: fetch -> validate -> save."""
        # Setup mocks
        mock_ticker_instance = Mock()
        mock_ticker_instance.history.return_value = sample_hist_data
        mock_ticker_instance.info = sample_company_info
        mock_ticker.return_value = mock_ticker_instance

        # Create fetcher with real validator
        validator = DataValidator()
        fetcher = YahooFinanceFetcher(mock_db, validator)

        # Mock successful save
        fetcher.stocks_collection.replace_one.return_value = Mock(
            upserted_id="123",
            modified_count=0
        )

        # Test complete workflow
        result = fetcher.fetch_and_save("AAPL", "1y")

        # Assertions
        assert result is True
        
        # Verify ticker was called correctly
        mock_ticker.assert_called_once_with("AAPL")
        mock_ticker_instance.history.assert_called_once_with(
            period="1y", auto_adjust=True, prepost=True
        )

        # Verify database save was called
        fetcher.stocks_collection.replace_one.assert_called_once()
        
        # Verify the saved data structure
        call_args = fetcher.stocks_collection.replace_one.call_args
        saved_data = call_args[0][1]  # Second argument is the data
        
        assert saved_data["symbol"] == "AAPL"
        assert saved_data["company_name"] == "Apple Inc."
        assert saved_data["source"] == "yahoo_finance"
        assert len(saved_data["data"]) == 10
        assert "data_quality" in saved_data
        assert "metadata" in saved_data

    @patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker')
    def test_data_validation_during_fetch(self, mock_ticker, mock_db, sample_hist_data):
        """Test that data validation is properly integrated during fetch."""
        # Setup mocks
        mock_ticker_instance = Mock()
        mock_ticker_instance.history.return_value = sample_hist_data
        mock_ticker_instance.info = {}
        mock_ticker.return_value = mock_ticker_instance

        # Create fetcher with real validator
        validator = DataValidator()
        fetcher = YahooFinanceFetcher(mock_db, validator)

        # Test fetch with validation
        result = fetcher.fetch_stock_data("AAPL", "1y", validate=True)

        # Assertions
        assert result is not None
        assert result.data_quality is not None
        assert result.data_quality.completeness >= 0
        assert isinstance(result.data_quality.anomalies_detected, list)
        assert isinstance(result.data_quality.missing_dates, list)
        assert result.data_quality.outlier_count >= 0

    def test_validator_integration_with_real_data(self):
        """Test validator with realistic stock data patterns."""
        validator = DataValidator()
        
        # Create realistic stock data points
        from src.stock_analytics_app.models.stock_data import StockDataPoint
        from datetime import timedelta
        
        base_date = datetime(2024, 1, 1)
        data_points = []
        
        # Create 30 days of realistic stock data
        for i in range(30):
            base_price = 100.0 + i * 0.5  # Gradual upward trend
            data_points.append(StockDataPoint(
                date=base_date + timedelta(days=i),
                open=base_price,
                high=base_price + 2.0,
                low=base_price - 1.5,
                close=base_price + 0.5,
                volume=1000000 + i * 5000,
                adjusted_close=base_price + 0.5
            ))

        # Test validation
        quality = validator.validate_data_points(data_points)
        
        # Assertions
        assert quality.completeness > 0
        assert quality.outlier_count == 0  # No outliers in this realistic data
        assert len(quality.anomalies_detected) == 0  # Should be clean data
        assert isinstance(quality.last_validation, datetime)

    def test_error_handling_integration(self, mock_db):
        """Test error handling throughout the integration."""
        # Create fetcher
        validator = DataValidator()
        fetcher = YahooFinanceFetcher(mock_db, validator)

        # Test with invalid symbol (should handle gracefully)
        with patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker') as mock_ticker:
            mock_ticker.side_effect = Exception("Network error")
            
            result = fetcher.fetch_stock_data("INVALID")
            assert result is None

        # Test database error handling
        with patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker') as mock_ticker:
            mock_ticker_instance = Mock()
            mock_ticker_instance.history.return_value = pd.DataFrame()  # Empty data
            mock_ticker.return_value = mock_ticker_instance
            
            result = fetcher.fetch_stock_data("EMPTY")
            assert result is None