"""Unit tests for repository operations and data persistence."""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId

from src.stock_analytics_app.models import (
    StockData, StockDataPoint, KPIAnalysis, UserSession, AnalysisCache,
    DataUpdateLog, UserPreferences, IndicatorValue
)
from src.stock_analytics_app.repositories import (
    StockRepository, KPIRepository, UserSessionRepository, 
    AnalysisCacheRepository, RepositoryError
)


class TestStockRepository:
    """Test cases for StockRepository."""

    @pytest.fixture
    def stock_repo(self):
        return StockRepository()

    @pytest.fixture
    def sample_stock_data(self):
        return StockData(
            symbol="AAPL",
            company_name="Apple Inc.",
            data=[
                StockDataPoint(
                    date=datetime(2024, 1, 1),
                    open=150.0,
                    high=155.0,
                    low=149.0,
                    close=154.0,
                    volume=1000000,
                    adjusted_close=154.0
                )
            ]
        )

    @pytest.mark.asyncio
    async def test_find_by_symbol(self, stock_repo, sample_stock_data):
        """Test finding stock by symbol."""
        with patch.object(stock_repo, 'find_one', new_callable=AsyncMock) as mock_find:
            mock_find.return_value = sample_stock_data
            
            result = await stock_repo.find_by_symbol("AAPL")
            
            assert result == sample_stock_data
            mock_find.assert_called_once_with({"symbol": "AAPL"})

    @pytest.mark.asyncio
    async def test_find_symbols_like(self, stock_repo):
        """Test symbol search functionality."""
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[
            {"symbol": "AAPL"}, 
            {"symbol": "AMZN"}
        ])
        mock_cursor.limit.return_value = mock_cursor
        mock_collection.find.return_value = mock_cursor
        
        with patch.object(stock_repo, 'async_collection', new_callable=AsyncMock) as mock_async_collection:
            mock_async_collection.return_value = mock_collection
            
            result = await stock_repo.find_symbols_like("A")
            
            assert result == ["AAPL", "AMZN"]
            mock_collection.find.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_stale_stocks(self, stock_repo):
        """Test getting stale stocks that need updates."""
        mock_collection = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[
            {"symbol": "AAPL"}, 
            {"symbol": "GOOGL"}
        ])
        mock_collection.find.return_value = mock_cursor
        
        with patch.object(stock_repo, 'async_collection', new_callable=AsyncMock) as mock_async_collection:
            mock_async_collection.return_value = mock_collection
            
            result = await stock_repo.get_stale_stocks(24)
            
            assert result == ["AAPL", "GOOGL"]
            mock_collection.find.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_stock_data_new_stock(self, stock_repo):
        """Test updating stock data for new stock."""
        new_data_points = [
            StockDataPoint(
                date=datetime(2024, 1, 2),
                open=155.0,
                high=160.0,
                low=154.0,
                close=159.0,
                volume=1200000,
                adjusted_close=159.0
            )
        ]
        
        with patch.object(stock_repo, 'find_by_symbol', new_callable=AsyncMock) as mock_find:
            with patch.object(stock_repo, 'create', new_callable=AsyncMock) as mock_create:
                mock_find.return_value = None  # Stock doesn't exist
                mock_create.return_value = MagicMock()
                
                result = await stock_repo.update_stock_data("TSLA", new_data_points, "Tesla Inc.")
                
                assert result is True
                mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_stock_data_existing_stock(self, stock_repo, sample_stock_data):
        """Test updating stock data for existing stock."""
        new_data_points = [
            StockDataPoint(
                date=datetime(2024, 1, 2),
                open=155.0,
                high=160.0,
                low=154.0,
                close=159.0,
                volume=1200000,
                adjusted_close=159.0
            )
        ]
        
        with patch.object(stock_repo, 'find_by_symbol', new_callable=AsyncMock) as mock_find:
            with patch.object(stock_repo, 'update_one', new_callable=AsyncMock) as mock_update:
                mock_find.return_value = sample_stock_data
                mock_update.return_value = True
                
                result = await stock_repo.update_stock_data("AAPL", new_data_points)
                
                assert result is True
                mock_update.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_latest_data_point(self, stock_repo, sample_stock_data):
        """Test getting latest data point."""
        with patch.object(stock_repo, 'find_by_symbol', new_callable=AsyncMock) as mock_find:
            mock_find.return_value = sample_stock_data
            
            result = await stock_repo.get_latest_data_point("AAPL")
            
            assert result == sample_stock_data.data[0]

    @pytest.mark.asyncio
    async def test_repository_error_handling(self, stock_repo):
        """Test repository error handling."""
        with patch.object(stock_repo, 'find_one', new_callable=AsyncMock) as mock_find:
            mock_find.side_effect = RepositoryError("Database error")
            
            with pytest.raises(RepositoryError):
                await stock_repo.find_by_symbol("AAPL")


class TestKPIRepository:
    """Test cases for KPIRepository."""

    @pytest.fixture
    def kpi_repo(self):
        return KPIRepository()

    @pytest.fixture
    def sample_kpi_analysis(self):
        return KPIAnalysis(
            symbol="AAPL",
            calculation_date=datetime.utcnow(),
            indicators={
                "rsi": {"value": 65.5, "signal": "neutral", "interpretation": "Moderate momentum"}
            },
            overall_signal="hold",
            confidence_score=75.0,
            recommendations=["Monitor for breakout"]
        )

    @pytest.mark.asyncio
    async def test_find_by_symbol(self, kpi_repo, sample_kpi_analysis):
        """Test finding KPI analysis by symbol."""
        with patch.object(kpi_repo, 'find_many', new_callable=AsyncMock) as mock_find:
            mock_find.return_value = [sample_kpi_analysis]
            
            result = await kpi_repo.find_by_symbol("AAPL")
            
            assert result == sample_kpi_analysis
            mock_find.assert_called_once()

    @pytest.mark.asyncio
    async def test_save_kpi_analysis_new(self, kpi_repo, sample_kpi_analysis):
        """Test saving new KPI analysis."""
        with patch.object(kpi_repo, 'find_by_symbol_and_date', new_callable=AsyncMock) as mock_find:
            with patch.object(kpi_repo, 'create', new_callable=AsyncMock) as mock_create:
                mock_find.return_value = None  # No existing analysis
                mock_create.return_value = sample_kpi_analysis
                
                result = await kpi_repo.save_kpi_analysis(sample_kpi_analysis)
                
                assert result == sample_kpi_analysis
                mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_save_kpi_analysis_update(self, kpi_repo, sample_kpi_analysis):
        """Test updating existing KPI analysis."""
        existing_analysis = sample_kpi_analysis.model_copy()
        existing_analysis.id = ObjectId()
        
        with patch.object(kpi_repo, 'find_by_symbol_and_date', new_callable=AsyncMock) as mock_find:
            with patch.object(kpi_repo, 'update_by_id', new_callable=AsyncMock) as mock_update:
                mock_find.return_value = existing_analysis
                mock_update.return_value = True
                
                result = await kpi_repo.save_kpi_analysis(sample_kpi_analysis)
                
                assert result.id == existing_analysis.id
                mock_update.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_historical_kpi(self, kpi_repo, sample_kpi_analysis):
        """Test getting historical KPI data."""
        with patch.object(kpi_repo, 'find_many', new_callable=AsyncMock) as mock_find:
            mock_find.return_value = [sample_kpi_analysis]
            
            result = await kpi_repo.get_historical_kpi("AAPL", days=30)
            
            assert result == [sample_kpi_analysis]
            mock_find.assert_called_once()


class TestUserSessionRepository:
    """Test cases for UserSessionRepository."""

    @pytest.fixture
    def session_repo(self):
        return UserSessionRepository()

    @pytest.fixture
    def sample_session(self):
        return UserSession(
            session_id="test_session_123",
            search_history=["AAPL", "GOOGL"],
            preferences=UserPreferences(
                default_period="1y",
                chart_type="line"
            )
        )

    @pytest.mark.asyncio
    async def test_find_by_session_id(self, session_repo, sample_session):
        """Test finding session by ID."""
        with patch.object(session_repo, 'find_one', new_callable=AsyncMock) as mock_find:
            mock_find.return_value = sample_session
            
            result = await session_repo.find_by_session_id("test_session_123")
            
            assert result == sample_session
            mock_find.assert_called_once_with({"session_id": "test_session_123"})

    @pytest.mark.asyncio
    async def test_create_session(self, session_repo):
        """Test creating new session."""
        with patch.object(session_repo, 'create', new_callable=AsyncMock) as mock_create:
            mock_create.return_value = MagicMock()
            
            result = await session_repo.create_session(
                "new_session_456",
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0"
            )
            
            mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_search_to_history_existing_session(self, session_repo, sample_session):
        """Test adding search to existing session."""
        with patch.object(session_repo, 'find_by_session_id', new_callable=AsyncMock) as mock_find:
            with patch.object(session_repo, 'update_one', new_callable=AsyncMock) as mock_update:
                mock_find.return_value = sample_session
                mock_update.return_value = True
                
                result = await session_repo.add_search_to_history("test_session_123", "TSLA")
                
                assert result is True
                assert "TSLA" in sample_session.search_history
                mock_update.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_search_to_history_new_session(self, session_repo):
        """Test adding search to new session."""
        with patch.object(session_repo, 'find_by_session_id', new_callable=AsyncMock) as mock_find:
            with patch.object(session_repo, 'create_session', new_callable=AsyncMock) as mock_create:
                with patch.object(session_repo, 'update_one', new_callable=AsyncMock) as mock_update:
                    mock_find.return_value = None  # Session doesn't exist
                    mock_create.return_value = UserSession(session_id="new_session")
                    mock_update.return_value = True
                    
                    result = await session_repo.add_search_to_history("new_session", "MSFT")
                    
                    assert result is True
                    mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_preferences(self, session_repo, sample_session):
        """Test updating user preferences."""
        preferences = {"default_period": "6mo", "chart_type": "candlestick"}
        
        with patch.object(session_repo, 'find_by_session_id', new_callable=AsyncMock) as mock_find:
            with patch.object(session_repo, 'update_one', new_callable=AsyncMock) as mock_update:
                mock_find.return_value = sample_session
                mock_update.return_value = True
                
                result = await session_repo.update_preferences("test_session_123", preferences)
                
                assert result is True
                assert sample_session.preferences.default_period == "6mo"
                mock_update.assert_called_once()

    @pytest.mark.asyncio
    async def test_cleanup_old_sessions(self, session_repo):
        """Test cleaning up old sessions."""
        with patch.object(session_repo, 'delete_many', new_callable=AsyncMock) as mock_delete:
            mock_delete.return_value = 5
            
            result = await session_repo.cleanup_old_sessions(days=30)
            
            assert result == 5
            mock_delete.assert_called_once()


class TestAnalysisCacheRepository:
    """Test cases for AnalysisCacheRepository."""

    @pytest.fixture
    def cache_repo(self):
        return AnalysisCacheRepository()

    @pytest.fixture
    def sample_cache_entry(self):
        return AnalysisCache(
            symbol="AAPL",
            analysis_type="technical-indicators",
            period="1y",
            data={"rsi": 65.5, "macd": {"signal": "bullish"}},
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )

    @pytest.mark.asyncio
    async def test_get_cached_analysis_hit(self, cache_repo, sample_cache_entry):
        """Test cache hit scenario."""
        with patch.object(cache_repo, 'find_one', new_callable=AsyncMock) as mock_find:
            with patch.object(cache_repo, 'update_by_id', new_callable=AsyncMock) as mock_update:
                mock_find.return_value = sample_cache_entry
                mock_update.return_value = True
                
                result = await cache_repo.get_cached_analysis("AAPL", "technical-indicators", "1y")
                
                assert result == sample_cache_entry
                assert sample_cache_entry.hit_count == 1
                mock_update.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_cached_analysis_miss(self, cache_repo):
        """Test cache miss scenario."""
        with patch.object(cache_repo, 'find_one', new_callable=AsyncMock) as mock_find:
            mock_find.return_value = None
            
            result = await cache_repo.get_cached_analysis("AAPL", "technical-indicators", "1y")
            
            assert result is None

    @pytest.mark.asyncio
    async def test_cache_analysis_new_entry(self, cache_repo):
        """Test caching new analysis."""
        data = {"rsi": 70.0, "macd": {"signal": "bearish"}}
        
        with patch.object(cache_repo, 'find_one', new_callable=AsyncMock) as mock_find:
            with patch.object(cache_repo, 'create', new_callable=AsyncMock) as mock_create:
                mock_find.return_value = None  # No existing entry
                mock_create.return_value = MagicMock()
                
                result = await cache_repo.cache_analysis("GOOGL", "kpi", "6mo", data)
                
                mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_cache_analysis_update_existing(self, cache_repo, sample_cache_entry):
        """Test updating existing cache entry."""
        data = {"rsi": 75.0, "macd": {"signal": "neutral"}}
        
        with patch.object(cache_repo, 'find_one', new_callable=AsyncMock) as mock_find:
            with patch.object(cache_repo, 'update_by_id', new_callable=AsyncMock) as mock_update:
                mock_find.return_value = sample_cache_entry
                mock_update.return_value = True
                
                result = await cache_repo.cache_analysis("AAPL", "technical-indicators", "1y", data)
                
                mock_update.assert_called_once()

    @pytest.mark.asyncio
    async def test_invalidate_cache(self, cache_repo):
        """Test cache invalidation."""
        with patch.object(cache_repo, 'delete_many', new_callable=AsyncMock) as mock_delete:
            mock_delete.return_value = 3
            
            result = await cache_repo.invalidate_cache("AAPL", "technical-indicators")
            
            assert result == 3
            mock_delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_cleanup_expired_cache(self, cache_repo):
        """Test cleaning up expired cache entries."""
        with patch.object(cache_repo, 'delete_many', new_callable=AsyncMock) as mock_delete:
            mock_delete.return_value = 10
            
            result = await cache_repo.cleanup_expired_cache()
            
            assert result == 10
            mock_delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_extend_cache_expiry(self, cache_repo):
        """Test extending cache expiry."""
        with patch.object(cache_repo, 'update_one', new_callable=AsyncMock) as mock_update:
            mock_update.return_value = True
            
            result = await cache_repo.extend_cache_expiry("AAPL", "kpi", "1y", hours=48)
            
            assert result is True
            mock_update.assert_called_once()


class TestRepositoryErrorHandling:
    """Test repository error handling scenarios."""

    @pytest.mark.asyncio
    async def test_repository_error_creation(self):
        """Test RepositoryError creation."""
        original_error = Exception("Original error")
        repo_error = RepositoryError("Repository failed", original_error)
        
        assert str(repo_error) == "Repository failed"
        assert repo_error.original_error == original_error

    @pytest.mark.asyncio
    async def test_base_repository_connection_error(self):
        """Test base repository connection error handling."""
        from src.stock_analytics_app.repositories.base_repository import BaseRepository
        from src.stock_analytics_app.models.stock_data import StockData
        
        repo = BaseRepository("test_collection", StockData)
        
        with patch('src.stock_analytics_app.repositories.base_repository.get_async_database') as mock_get_db:
            mock_get_db.side_effect = Exception("Connection failed")
            
            with pytest.raises(RepositoryError):
                await repo.find_by_id(ObjectId())


if __name__ == "__main__":
    pytest.main([__file__])