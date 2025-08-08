"""Unit tests for Yahoo Finance data fetcher."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
from pymongo.errors import PyMongoError

from src.stock_analytics_app.services.yahoo_finance_fetcher import YahooFinanceFetcher
from src.stock_analytics_app.services.data_validator import DataValidator
from src.stock_analytics_app.models.stock_data import StockData, StockDataPoint, StockMetadata


class TestYahooFinanceFetcher:
    """Test cases for YahooFinanceFetcher class."""

    @pytest.fixture
    def mock_db(self):
        """Create mock MongoDB database."""
        db = Mock()
        # Mock the collection access using __getitem__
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
    def mock_validator(self):
        """Create mock DataValidator."""
        validator = Mock(spec=DataValidator)
        validator.validate_data_points.return_value = Mock(
            completeness=100.0,
            anomalies_detected=[],
            missing_dates=[],
            outlier_count=0
        )
        validator.check_data_freshness.return_value = False
        validator.get_data_summary.return_value = {
            "total_records": 5,
            "date_range": {"start": "2024-01-01", "end": "2024-01-05"}
        }
        return validator

    @pytest.fixture
    def fetcher(self, mock_db, mock_validator):
        """Create YahooFinanceFetcher instance for testing."""
        return YahooFinanceFetcher(mock_db, mock_validator)

    @pytest.fixture
    def sample_hist_data(self):
        """Create sample historical data DataFrame."""
        dates = pd.date_range(start='2024-01-01', periods=5, freq='D')
        return pd.DataFrame({
            'Open': [100.0, 101.0, 102.0, 103.0, 104.0],
            'High': [105.0, 106.0, 107.0, 108.0, 109.0],
            'Low': [95.0, 96.0, 97.0, 98.0, 99.0],
            'Close': [102.0, 103.0, 104.0, 105.0, 106.0],
            'Volume': [1000000, 1100000, 1200000, 1300000, 1400000]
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
    def test_fetch_stock_data_success(self, mock_ticker, fetcher, sample_hist_data, sample_company_info):
        """Test successful stock data fetching."""
        # Setup mocks
        mock_ticker_instance = Mock()
        mock_ticker_instance.history.return_value = sample_hist_data
        mock_ticker_instance.info = sample_company_info
        mock_ticker.return_value = mock_ticker_instance

        # Test fetch
        result = fetcher.fetch_stock_data("AAPL", "1y")

        # Assertions
        assert result is not None
        assert isinstance(result, StockData)
        assert result.symbol == "AAPL"
        assert result.company_name == "Apple Inc."
        assert len(result.data) == 5
        assert result.source == "yahoo_finance"
        assert result.metadata.currency == "USD"

    @patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker')
    def test_fetch_stock_data_no_data(self, mock_ticker, fetcher):
        """Test fetching stock data when no data is available."""
        # Setup mocks
        mock_ticker_instance = Mock()
        mock_ticker_instance.history.return_value = pd.DataFrame()  # Empty DataFrame
        mock_ticker.return_value = mock_ticker_instance

        # Test fetch
        result = fetcher.fetch_stock_data("INVALID", "1y")

        # Assertions
        assert result is None

    @patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker')
    def test_fetch_stock_data_exception(self, mock_ticker, fetcher):
        """Test fetching stock data when exception occurs."""
        # Setup mocks
        mock_ticker.side_effect = Exception("Network error")

        # Test fetch
        result = fetcher.fetch_stock_data("AAPL", "1y")

        # Assertions
        assert result is None

    def test_save_stock_data_success(self, fetcher):
        """Test successful saving of stock data."""
        # Create sample stock data
        stock_data = StockData(
            symbol="AAPL",
            company_name="Apple Inc.",
            data=[],
            metadata=StockMetadata()
        )

        # Setup mock
        fetcher.stocks_collection.replace_one.return_value = Mock(
            upserted_id="123",
            modified_count=0
        )

        # Test save
        result = fetcher.save_stock_data(stock_data)

        # Assertions
        assert result is True
        fetcher.stocks_collection.replace_one.assert_called_once()

    def test_save_stock_data_failure(self, fetcher):
        """Test saving stock data when database error occurs."""
        # Create sample stock data
        stock_data = StockData(
            symbol="AAPL",
            company_name="Apple Inc.",
            data=[],
            metadata=StockMetadata()
        )

        # Setup mock to raise exception
        fetcher.stocks_collection.replace_one.side_effect = PyMongoError("Database error")

        # Test save
        result = fetcher.save_stock_data(stock_data)

        # Assertions
        assert result is False

    def test_get_stock_data_success(self, fetcher):
        """Test successful retrieval of stock data."""
        # Setup mock
        from bson import ObjectId
        sample_doc = {
            "_id": ObjectId(),
            "symbol": "AAPL",
            "company_name": "Apple Inc.",
            "data": [],
            "last_updated": datetime.utcnow(),
            "source": "yahoo_finance",
            "update_frequency": "daily",
            "data_quality": {
                "completeness": 100.0,
                "last_validation": datetime.utcnow(),
                "anomalies_detected": [],
                "missing_dates": [],
                "outlier_count": 0
            },
            "metadata": {
                "currency": "USD",
                "exchange": "NASDAQ",
                "timezone": None,
                "sector": None,
                "industry": None,
                "market_cap": None
            }
        }
        fetcher.stocks_collection.find_one.return_value = sample_doc

        # Test get
        result = fetcher.get_stock_data("AAPL")

        # Assertions
        assert result is not None
        assert isinstance(result, StockData)
        assert result.symbol == "AAPL"

    def test_get_stock_data_not_found(self, fetcher):
        """Test retrieval when stock data is not found."""
        # Setup mock
        fetcher.stocks_collection.find_one.return_value = None

        # Test get
        result = fetcher.get_stock_data("INVALID")

        # Assertions
        assert result is None

    def test_get_stock_data_exception(self, fetcher):
        """Test retrieval when database exception occurs."""
        # Setup mock
        fetcher.stocks_collection.find_one.side_effect = PyMongoError("Database error")

        # Test get
        result = fetcher.get_stock_data("AAPL")

        # Assertions
        assert result is None

    @patch.object(YahooFinanceFetcher, 'fetch_stock_data')
    @patch.object(YahooFinanceFetcher, 'save_stock_data')
    def test_fetch_and_save_success(self, mock_save, mock_fetch, fetcher):
        """Test successful fetch and save operation."""
        # Setup mocks
        mock_stock_data = Mock(spec=StockData)
        mock_fetch.return_value = mock_stock_data
        mock_save.return_value = True

        # Test fetch and save
        result = fetcher.fetch_and_save("AAPL", "1y")

        # Assertions
        assert result is True
        mock_fetch.assert_called_once_with("AAPL", "1y")
        mock_save.assert_called_once_with(mock_stock_data)

    @patch.object(YahooFinanceFetcher, 'fetch_stock_data')
    def test_fetch_and_save_fetch_failure(self, mock_fetch, fetcher):
        """Test fetch and save when fetch fails."""
        # Setup mocks
        mock_fetch.return_value = None

        # Test fetch and save
        result = fetcher.fetch_and_save("INVALID", "1y")

        # Assertions
        assert result is False

    @patch.object(YahooFinanceFetcher, 'get_stock_data')
    @patch.object(YahooFinanceFetcher, 'fetch_and_save')
    def test_update_stock_data_fresh_no_force(self, mock_fetch_save, mock_get, fetcher):
        """Test update when data is fresh and no force."""
        # Setup mocks
        mock_stock_data = Mock(spec=StockData)
        mock_stock_data.last_updated = datetime.utcnow()
        mock_get.return_value = mock_stock_data
        fetcher.validator.check_data_freshness.return_value = True

        # Test update
        result = fetcher.update_stock_data("AAPL", force=False)

        # Assertions
        assert result is True
        mock_fetch_save.assert_not_called()

    @patch.object(YahooFinanceFetcher, 'get_stock_data')
    @patch.object(YahooFinanceFetcher, 'fetch_and_save')
    def test_update_stock_data_stale(self, mock_fetch_save, mock_get, fetcher):
        """Test update when data is stale."""
        # Setup mocks
        mock_stock_data = Mock(spec=StockData)
        mock_stock_data.last_updated = datetime.utcnow() - timedelta(days=2)
        mock_get.return_value = mock_stock_data
        fetcher.validator.check_data_freshness.return_value = False
        mock_fetch_save.return_value = True

        # Test update
        result = fetcher.update_stock_data("AAPL", force=False)

        # Assertions
        assert result is True
        mock_fetch_save.assert_called_once_with("AAPL")

    @patch.object(YahooFinanceFetcher, 'get_stock_data')
    @patch.object(YahooFinanceFetcher, 'fetch_and_save')
    def test_update_stock_data_force(self, mock_fetch_save, mock_get, fetcher):
        """Test update with force flag."""
        # Setup mocks
        mock_get.return_value = None  # No existing data
        mock_fetch_save.return_value = True

        # Test update
        result = fetcher.update_stock_data("AAPL", force=True)

        # Assertions
        assert result is True
        mock_fetch_save.assert_called_once_with("AAPL")

    def test_get_available_symbols_success(self, fetcher):
        """Test successful retrieval of available symbols."""
        # Setup mock
        fetcher.stocks_collection.distinct.return_value = ["AAPL", "GOOGL", "MSFT"]

        # Test get symbols
        result = fetcher.get_available_symbols()

        # Assertions
        assert result == ["AAPL", "GOOGL", "MSFT"]

    def test_get_available_symbols_exception(self, fetcher):
        """Test retrieval of symbols when exception occurs."""
        # Setup mock
        fetcher.stocks_collection.distinct.side_effect = PyMongoError("Database error")

        # Test get symbols
        result = fetcher.get_available_symbols()

        # Assertions
        assert result == []

    def test_search_symbols_success(self, fetcher):
        """Test successful symbol search."""
        # Setup mock
        mock_cursor = [
            {"symbol": "AAPL", "company_name": "Apple Inc."},
            {"symbol": "GOOGL", "company_name": "Alphabet Inc."}
        ]
        fetcher.stocks_collection.find.return_value.limit.return_value = mock_cursor

        # Test search
        result = fetcher.search_symbols("APP", limit=10)

        # Assertions
        assert len(result) == 2
        assert result[0]["symbol"] == "AAPL"
        assert result[0]["company_name"] == "Apple Inc."

    def test_search_symbols_exception(self, fetcher):
        """Test symbol search when exception occurs."""
        # Setup mock
        fetcher.stocks_collection.find.side_effect = PyMongoError("Database error")

        # Test search
        result = fetcher.search_symbols("APP", limit=10)

        # Assertions
        assert result == []

    def test_convert_to_data_points(self, fetcher, sample_hist_data):
        """Test conversion of DataFrame to StockDataPoint objects."""
        data_points = fetcher._convert_to_data_points(sample_hist_data)

        # Assertions
        assert len(data_points) == 5
        assert all(isinstance(point, StockDataPoint) for point in data_points)
        assert data_points[0].open == 100.0
        assert data_points[0].high == 105.0
        assert data_points[0].low == 95.0
        assert data_points[0].close == 102.0
        assert data_points[0].volume == 1000000

    def test_get_company_info_success(self, fetcher, sample_company_info):
        """Test successful company info retrieval."""
        # Create mock ticker
        mock_ticker = Mock()
        mock_ticker.info = sample_company_info

        # Test get company info
        result = fetcher._get_company_info(mock_ticker)

        # Assertions
        assert result["longName"] == "Apple Inc."
        assert result["currency"] == "USD"
        assert result["exchange"] == "NASDAQ"

    def test_get_company_info_exception(self, fetcher):
        """Test company info retrieval when exception occurs."""
        # Create mock ticker that raises exception when accessing info
        mock_ticker = Mock()
        mock_ticker.info = property(lambda self: (_ for _ in ()).throw(Exception("API error")))

        # Test get company info
        result = fetcher._get_company_info(mock_ticker)

        # Assertions
        assert result == {}

    @patch.object(YahooFinanceFetcher, 'get_stock_data')
    def test_get_data_summary_success(self, mock_get, fetcher, mock_validator):
        """Test successful data summary retrieval."""
        # Setup mocks
        mock_stock_data = Mock(spec=StockData)
        mock_stock_data.symbol = "AAPL"
        mock_stock_data.company_name = "Apple Inc."
        mock_stock_data.last_updated = datetime.utcnow()
        mock_stock_data.data_quality = Mock()
        mock_stock_data.data_quality.dict.return_value = {"completeness": 100.0}
        mock_stock_data.metadata = Mock()
        mock_stock_data.metadata.dict.return_value = {"currency": "USD"}
        mock_stock_data.data = []
        
        mock_get.return_value = mock_stock_data

        # Test get summary
        result = fetcher.get_data_summary("AAPL")

        # Assertions
        assert result is not None
        assert result["symbol"] == "AAPL"
        assert result["company_name"] == "Apple Inc."

    @patch.object(YahooFinanceFetcher, 'get_stock_data')
    def test_get_data_summary_not_found(self, mock_get, fetcher):
        """Test data summary when stock not found."""
        # Setup mock
        mock_get.return_value = None

        # Test get summary
        result = fetcher.get_data_summary("INVALID")

        # Assertions
        assert result is None

    @patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker')
    def test_validate_symbol_valid(self, mock_ticker, fetcher):
        """Test symbol validation with valid symbol."""
        # Setup mock
        mock_ticker_instance = Mock()
        mock_ticker_instance.info = {"symbol": "AAPL"}
        mock_ticker.return_value = mock_ticker_instance

        # Test validation
        result = fetcher.validate_symbol("AAPL")

        # Assertions
        assert result is True

    @patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker')
    def test_validate_symbol_invalid(self, mock_ticker, fetcher):
        """Test symbol validation with invalid symbol."""
        # Setup mock
        mock_ticker_instance = Mock()
        mock_ticker_instance.info = {}
        mock_ticker.return_value = mock_ticker_instance

        # Test validation
        result = fetcher.validate_symbol("INVALID")

        # Assertions
        assert result is False

    @patch('src.stock_analytics_app.services.yahoo_finance_fetcher.yf.Ticker')
    def test_validate_symbol_exception(self, mock_ticker, fetcher):
        """Test symbol validation when exception occurs."""
        # Setup mock
        mock_ticker.side_effect = Exception("API error")

        # Test validation
        result = fetcher.validate_symbol("AAPL")

        # Assertions
        assert result is False