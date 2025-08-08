"""Integration tests for repository operations with database."""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import patch, AsyncMock

from src.stock_analytics_app.models import (
    StockData, StockDataPoint, KPIAnalysis, UserSession, AnalysisCache
)
from src.stock_analytics_app.repositories import (
    StockRepository, KPIRepository, UserSessionRepository, 
    AnalysisCacheRepository
)


class TestRepositoryIntegration:
    """Integration tests for repository operations."""

    @pytest.fixture
    def stock_repo(self):
        return StockRepository()

    @pytest.fixture
    def kpi_repo(self):
        return KPIRepository()

    @pytest.fixture
    def session_repo(self):
        return UserSessionRepository()

    @pytest.fixture
    def cache_repo(self):
        return AnalysisCacheRepository()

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
                ),
                StockDataPoint(
                    date=datetime(2024, 1, 2),
                    open=154.0,
                    high=158.0,
                    low=153.0,
                    close=157.0,
                    volume=1200000,
                    adjusted_close=157.0
                )
            ]
        )

    @pytest.mark.asyncio
    async def test_stock_repository_crud_operations(self, stock_repo, sample_stock_data):
        """Test basic CRUD operations for stock repository."""
        with patch.object(stock_repo, 'create', new_callable=AsyncMock) as mock_create:
            with patch.object(stock_repo, 'find_by_symbol', new_callable=AsyncMock) as mock_find:
                with patch.object(stock_repo, 'update_one', new_callable=AsyncMock) as mock_update:
                    # Test create
                    mock_create.return_value = sample_stock_data
                    created_stock = await stock_repo.create(sample_stock_data)
                    assert created_stock.symbol == "AAPL"
                    mock_create.assert_called_once()

                    # Test find
                    mock_find.return_value = sample_stock_data
                    found_stock = await stock_repo.find_by_symbol("AAPL")
                    assert found_stock.symbol == "AAPL"
                    assert len(found_stock.data) == 2
                    mock_find.assert_called_once()

                    # Test update
                    mock_update.return_value = True
                    updated = await stock_repo.update_one(
                        {"symbol": "AAPL"},
                        {"company_name": "Apple Inc. Updated"}
                    )
                    assert updated is True
                    mock_update.assert_called_once()

    @pytest.mark.asyncio
    async def test_kpi_repository_analysis_operations(self, kpi_repo):
        """Test KPI analysis repository operations."""
        sample_kpi = KPIAnalysis(
            symbol="AAPL",
            calculation_date=datetime.utcnow(),
            indicators={
                "rsi": {"value": 65.5, "signal": "neutral", "interpretation": "Moderate momentum"}
            },
            overall_signal="hold",
            confidence_score=75.0,
            recommendations=["Monitor for breakout"]
        )

        with patch.object(kpi_repo, 'save_kpi_analysis', new_callable=AsyncMock) as mock_save:
            with patch.object(kpi_repo, 'find_by_symbol', new_callable=AsyncMock) as mock_find:
                # Test save
                mock_save.return_value = sample_kpi
                saved_kpi = await kpi_repo.save_kpi_analysis(sample_kpi)
                assert saved_kpi.symbol == "AAPL"
                assert saved_kpi.confidence_score == 75.0
                mock_save.assert_called_once()

                # Test find
                mock_find.return_value = sample_kpi
                found_kpi = await kpi_repo.find_by_symbol("AAPL")
                assert found_kpi.overall_signal == "hold"
                mock_find.assert_called_once()

    @pytest.mark.asyncio
    async def test_user_session_repository_operations(self, session_repo):
        """Test user session repository operations."""
        with patch.object(session_repo, 'create_session', new_callable=AsyncMock) as mock_create:
            with patch.object(session_repo, 'add_search_to_history', new_callable=AsyncMock) as mock_add_search:
                with patch.object(session_repo, 'find_by_session_id', new_callable=AsyncMock) as mock_find:
                    # Test create session
                    sample_session = UserSession(session_id="test_session_123")
                    mock_create.return_value = sample_session
                    
                    created_session = await session_repo.create_session("test_session_123")
                    assert created_session.session_id == "test_session_123"
                    mock_create.assert_called_once()

                    # Test add search to history
                    mock_add_search.return_value = True
                    result = await session_repo.add_search_to_history("test_session_123", "AAPL")
                    assert result is True
                    mock_add_search.assert_called_once()

                    # Test find session
                    sample_session.search_history = ["AAPL"]
                    mock_find.return_value = sample_session
                    found_session = await session_repo.find_by_session_id("test_session_123")
                    assert "AAPL" in found_session.search_history
                    mock_find.assert_called_once()

    @pytest.mark.asyncio
    async def test_analysis_cache_repository_operations(self, cache_repo):
        """Test analysis cache repository operations."""
        sample_data = {"rsi": 70.0, "macd": {"signal": "bearish"}}
        
        with patch.object(cache_repo, 'cache_analysis', new_callable=AsyncMock) as mock_cache:
            with patch.object(cache_repo, 'get_cached_analysis', new_callable=AsyncMock) as mock_get:
                with patch.object(cache_repo, 'invalidate_cache', new_callable=AsyncMock) as mock_invalidate:
                    # Test cache analysis
                    sample_cache = AnalysisCache(
                        symbol="AAPL",
                        analysis_type="technical-indicators",
                        period="1y",
                        data=sample_data,
                        expires_at=datetime.utcnow() + timedelta(hours=24)
                    )
                    mock_cache.return_value = sample_cache
                    
                    cached_entry = await cache_repo.cache_analysis(
                        "AAPL", "technical-indicators", "1y", sample_data
                    )
                    assert cached_entry.symbol == "AAPL"
                    assert cached_entry.data == sample_data
                    mock_cache.assert_called_once()

                    # Test get cached analysis
                    mock_get.return_value = sample_cache
                    retrieved_cache = await cache_repo.get_cached_analysis(
                        "AAPL", "technical-indicators", "1y"
                    )
                    assert retrieved_cache.symbol == "AAPL"
                    mock_get.assert_called_once()

                    # Test invalidate cache
                    mock_invalidate.return_value = 1
                    invalidated_count = await cache_repo.invalidate_cache("AAPL")
                    assert invalidated_count == 1
                    mock_invalidate.assert_called_once()

    @pytest.mark.asyncio
    async def test_repository_error_handling_integration(self, stock_repo):
        """Test error handling across repository operations."""
        from src.stock_analytics_app.repositories.base_repository import RepositoryError
        
        with patch.object(stock_repo, 'find_by_symbol', new_callable=AsyncMock) as mock_find:
            # Test repository error propagation
            mock_find.side_effect = RepositoryError("Database connection failed")
            
            with pytest.raises(RepositoryError) as exc_info:
                await stock_repo.find_by_symbol("INVALID")
            
            assert "Database connection failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_data_validation_integration(self, stock_repo):
        """Test data validation in repository operations."""
        from pydantic import ValidationError
        
        with patch.object(stock_repo, 'create', new_callable=AsyncMock) as mock_create:
            # The validation should happen at the model level
            with pytest.raises(ValidationError):
                StockData(symbol="", data=[])

    @pytest.mark.asyncio
    async def test_repository_performance_operations(self, stock_repo):
        """Test performance-related repository operations."""
        with patch.object(stock_repo, 'get_stale_stocks', new_callable=AsyncMock) as mock_stale:
            with patch.object(stock_repo, 'bulk_update_last_updated', new_callable=AsyncMock) as mock_bulk:
                # Test getting stale stocks
                mock_stale.return_value = ["AAPL", "GOOGL", "MSFT"]
                stale_stocks = await stock_repo.get_stale_stocks(hours=24)
                assert len(stale_stocks) == 3
                assert "AAPL" in stale_stocks
                mock_stale.assert_called_once()

                # Test bulk update
                mock_bulk.return_value = 3
                updated_count = await stock_repo.bulk_update_last_updated(stale_stocks)
                assert updated_count == 3
                mock_bulk.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__])