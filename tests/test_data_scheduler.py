"""Integration tests for the data scheduler service."""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from pymongo.database import Database

from src.stock_analytics_app.services.data_scheduler import DataScheduler
from src.stock_analytics_app.services.yahoo_finance_fetcher import YahooFinanceFetcher
from src.stock_analytics_app.models.stock_data import StockData, StockDataPoint, DataQuality, StockMetadata


@pytest.fixture
def mock_db():
    """Create a mock database."""
    db = Mock(spec=Database)
    
    # Mock collections
    stocks_collection = Mock()
    logs_collection = Mock()
    
    db.__getitem__ = Mock(side_effect=lambda name: {
        "stocks": stocks_collection,
        "update_logs": logs_collection
    }.get(name, Mock()))
    
    return db


@pytest.fixture
def scheduler(mock_db):
    """Create a DataScheduler instance with mocked dependencies."""
    return DataScheduler(db=mock_db)


@pytest.fixture
def sample_stock_data():
    """Create sample stock data for testing."""
    data_points = [
        StockDataPoint(
            date=datetime(2024, 1, 1),
            open=100.0,
            high=105.0,
            low=95.0,
            close=102.0,
            volume=1000000,
            adjusted_close=102.0
        ),
        StockDataPoint(
            date=datetime(2024, 1, 2),
            open=102.0,
            high=108.0,
            low=101.0,
            close=106.0,
            volume=1200000,
            adjusted_close=106.0
        )
    ]
    
    return StockData(
        symbol="AAPL",
        company_name="Apple Inc.",
        data=data_points,
        last_updated=datetime.utcnow() - timedelta(days=2),  # Stale data
        source="yahoo_finance",
        data_quality=DataQuality(completeness=100.0),
        metadata=StockMetadata(currency="USD", exchange="NASDAQ")
    )


class TestDataScheduler:
    """Test cases for DataScheduler."""

    def test_scheduler_initialization(self, scheduler):
        """Test scheduler initialization."""
        assert scheduler.batch_size == 10
        assert scheduler.rate_limit_delay == 1.0
        assert scheduler.max_retries == 3
        assert scheduler.retry_delay == 5
        assert not scheduler.is_running

    @pytest.mark.asyncio
    async def test_start_scheduler(self, scheduler):
        """Test starting the scheduler."""
        with patch.object(scheduler.scheduler, 'start') as mock_start:
            await scheduler.start()
            
            assert scheduler.is_running
            mock_start.assert_called_once()

    @pytest.mark.asyncio
    async def test_stop_scheduler(self, scheduler):
        """Test stopping the scheduler."""
        scheduler.is_running = True
        
        with patch.object(scheduler.scheduler, 'shutdown') as mock_shutdown:
            await scheduler.stop()
            
            assert not scheduler.is_running
            mock_shutdown.assert_called_once_with(wait=True)

    @pytest.mark.asyncio
    async def test_start_already_running(self, scheduler, caplog):
        """Test starting scheduler when already running."""
        scheduler.is_running = True
        
        await scheduler.start()
        
        assert "Scheduler is already running" in caplog.text

    @pytest.mark.asyncio
    async def test_stop_not_running(self, scheduler, caplog):
        """Test stopping scheduler when not running."""
        await scheduler.stop()
        
        assert "Scheduler is not running" in caplog.text

    def test_get_tracked_symbols(self, scheduler, mock_db):
        """Test getting tracked symbols."""
        # Mock aggregation result
        mock_cursor = [
            {"symbol": "AAPL"},
            {"symbol": "GOOGL"},
            {"symbol": "MSFT"}
        ]
        
        mock_db["stocks"].aggregate.return_value = mock_cursor
        
        symbols = scheduler._get_tracked_symbols()
        
        assert symbols == ["AAPL", "GOOGL", "MSFT"]
        mock_db["stocks"].aggregate.assert_called_once()

    def test_get_tracked_symbols_error(self, scheduler, mock_db, caplog):
        """Test getting tracked symbols with database error."""
        mock_db["stocks"].aggregate.side_effect = Exception("Database error")
        
        symbols = scheduler._get_tracked_symbols()
        
        assert symbols == []
        assert "Error getting tracked symbols" in caplog.text

    def test_needs_update_no_existing_data(self, scheduler):
        """Test needs_update when no existing data."""
        with patch.object(scheduler.fetcher, 'get_stock_data', return_value=None):
            assert scheduler._needs_update("AAPL") is True

    def test_needs_update_stale_data(self, scheduler, sample_stock_data):
        """Test needs_update with stale data."""
        with patch.object(scheduler.fetcher, 'get_stock_data', return_value=sample_stock_data):
            with patch.object(scheduler.validator, 'check_data_freshness', return_value=False):
                assert scheduler._needs_update("AAPL") is True

    def test_needs_update_fresh_data(self, scheduler, sample_stock_data):
        """Test needs_update with fresh data."""
        # Update the sample data to be recent
        sample_stock_data.last_updated = datetime.utcnow()
        sample_stock_data.data[-1].date = datetime.utcnow() - timedelta(hours=1)
        
        with patch.object(scheduler.fetcher, 'get_stock_data', return_value=sample_stock_data):
            with patch.object(scheduler.validator, 'check_data_freshness', return_value=True):
                with patch.object(scheduler, '_has_latest_trading_data', return_value=True):
                    assert scheduler._needs_update("AAPL") is False

    def test_has_latest_trading_data_empty(self, scheduler, sample_stock_data):
        """Test has_latest_trading_data with empty data."""
        sample_stock_data.data = []
        assert scheduler._has_latest_trading_data(sample_stock_data) is False

    def test_has_latest_trading_data_recent(self, scheduler, sample_stock_data):
        """Test has_latest_trading_data with recent data."""
        # Set latest data to yesterday
        sample_stock_data.data[-1].date = datetime.utcnow() - timedelta(days=1)
        assert scheduler._has_latest_trading_data(sample_stock_data) is True

    def test_has_latest_trading_data_old(self, scheduler, sample_stock_data):
        """Test has_latest_trading_data with old data."""
        # Set latest data to a week ago
        sample_stock_data.data[-1].date = datetime.utcnow() - timedelta(days=7)
        assert scheduler._has_latest_trading_data(sample_stock_data) is False

    def test_perform_incremental_update_success(self, scheduler, sample_stock_data):
        """Test successful incremental update."""
        with patch.object(scheduler.fetcher, 'get_stock_data', return_value=sample_stock_data):
            with patch.object(scheduler.fetcher, 'fetch_and_save', return_value=True):
                assert scheduler._perform_incremental_update("AAPL") is True

    def test_perform_incremental_update_no_existing_data(self, scheduler):
        """Test incremental update with no existing data."""
        with patch.object(scheduler.fetcher, 'get_stock_data', return_value=None):
            with patch.object(scheduler.fetcher, 'fetch_and_save', return_value=True):
                result = scheduler._perform_incremental_update("AAPL")
                assert result is True

    def test_perform_incremental_update_failure(self, scheduler, sample_stock_data):
        """Test failed incremental update."""
        with patch.object(scheduler.fetcher, 'get_stock_data', return_value=sample_stock_data):
            with patch.object(scheduler.fetcher, 'fetch_and_save', return_value=False):
                assert scheduler._perform_incremental_update("AAPL") is False

    def test_perform_incremental_update_exception(self, scheduler, caplog):
        """Test incremental update with exception."""
        with patch.object(scheduler.fetcher, 'get_stock_data', side_effect=Exception("Test error")):
            assert scheduler._perform_incremental_update("AAPL") is False
            assert "Error performing incremental update" in caplog.text

    def test_update_single_stock_success(self, scheduler):
        """Test successful single stock update."""
        with patch.object(scheduler, '_needs_update', return_value=True):
            with patch.object(scheduler, '_perform_incremental_update', return_value=True):
                result = scheduler._update_single_stock("AAPL")
                
                assert result["symbol"] == "AAPL"
                assert result["success"] is True
                assert result["update_type"] == "incremental"
                assert result["retry_count"] == 0

    def test_update_single_stock_skip(self, scheduler):
        """Test skipping stock update when not needed."""
        with patch.object(scheduler, '_needs_update', return_value=False):
            result = scheduler._update_single_stock("AAPL")
            
            assert result["symbol"] == "AAPL"
            assert result["success"] is True
            assert result["update_type"] == "skipped"
            assert result["retry_count"] == 0

    def test_update_single_stock_with_retries(self, scheduler):
        """Test single stock update with retries."""
        with patch.object(scheduler, '_needs_update', return_value=True):
            with patch.object(scheduler, '_perform_incremental_update', side_effect=[False, False, True]):
                with patch('time.sleep'):  # Mock sleep to speed up test
                    result = scheduler._update_single_stock("AAPL")
                    
                    assert result["symbol"] == "AAPL"
                    assert result["success"] is True
                    assert result["retry_count"] == 2

    def test_update_single_stock_max_retries_exceeded(self, scheduler):
        """Test single stock update when max retries exceeded."""
        with patch.object(scheduler, '_needs_update', return_value=True):
            with patch.object(scheduler, '_perform_incremental_update', return_value=False):
                with patch('time.sleep'):  # Mock sleep to speed up test
                    result = scheduler._update_single_stock("AAPL")
                    
                    assert result["symbol"] == "AAPL"
                    assert result["success"] is False
                    assert result["retry_count"] == 3

    @pytest.mark.asyncio
    async def test_process_batch(self, scheduler):
        """Test processing a batch of symbols."""
        symbols = ["AAPL", "GOOGL", "MSFT"]
        
        with patch.object(scheduler, '_update_single_stock') as mock_update:
            mock_update.side_effect = [
                {"symbol": "AAPL", "success": True, "update_type": "incremental", "retry_count": 0},
                {"symbol": "GOOGL", "success": False, "error": "Test error", "retry_count": 1},
                {"symbol": "MSFT", "success": True, "update_type": "skipped", "retry_count": 0}
            ]
            
            results = await scheduler._process_batch(symbols)
            
            assert len(results) == 3
            
            # Check that all symbols are present (order may vary due to concurrent execution)
            result_symbols = {result["symbol"] for result in results}
            assert result_symbols == {"AAPL", "GOOGL", "MSFT"}
            
            # Check success/failure counts
            successful = sum(1 for result in results if result["success"])
            failed = sum(1 for result in results if not result["success"])
            assert successful == 2
            assert failed == 1

    @pytest.mark.asyncio
    async def test_run_daily_update_no_symbols(self, scheduler):
        """Test daily update with no tracked symbols."""
        with patch.object(scheduler, '_get_tracked_symbols', return_value=[]):
            result = await scheduler.run_daily_update()
            
            assert result["status"] == "completed"
            assert result["total_symbols"] == 0
            assert result["successful_updates"] == 0
            assert result["failed_updates"] == 0

    @pytest.mark.asyncio
    async def test_run_daily_update_with_symbols(self, scheduler):
        """Test daily update with tracked symbols."""
        symbols = ["AAPL", "GOOGL"]
        
        with patch.object(scheduler, '_get_tracked_symbols', return_value=symbols):
            with patch.object(scheduler, '_process_batch') as mock_process:
                mock_process.return_value = [
                    {"symbol": "AAPL", "success": True, "update_type": "incremental", "retry_count": 0},
                    {"symbol": "GOOGL", "success": False, "error": "Test error", "retry_count": 1}
                ]
                
                with patch.object(scheduler, '_save_update_summary'):
                    result = await scheduler.run_daily_update()
                    
                    assert result["status"] == "completed"
                    assert result["total_symbols"] == 2
                    assert result["successful_updates"] == 1
                    assert result["failed_updates"] == 1

    @pytest.mark.asyncio
    async def test_save_update_summary(self, scheduler, mock_db):
        """Test saving update summary."""
        summary = {
            "start_time": "2024-01-01T10:00:00",
            "end_time": "2024-01-01T10:05:00",
            "successful_updates": 5,
            "failed_updates": 1
        }
        
        await scheduler._save_update_summary(summary)
        
        mock_db["update_logs"].insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_symbol_for_tracking(self, scheduler, mock_db):
        """Test adding symbol for tracking."""
        mock_db["stocks"].update_one.return_value.matched_count = 1
        
        result = await scheduler.add_symbol_for_tracking("AAPL")
        
        assert result is True
        mock_db["stocks"].update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_symbol_for_tracking_not_found(self, scheduler, mock_db):
        """Test adding symbol for tracking when symbol not found."""
        mock_db["stocks"].update_one.return_value.matched_count = 0
        
        result = await scheduler.add_symbol_for_tracking("INVALID")
        
        assert result is False

    @pytest.mark.asyncio
    async def test_remove_symbol_from_tracking(self, scheduler, mock_db):
        """Test removing symbol from tracking."""
        mock_db["stocks"].update_one.return_value.matched_count = 1
        
        result = await scheduler.remove_symbol_from_tracking("AAPL")
        
        assert result is True
        mock_db["stocks"].update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_trigger_manual_update(self, scheduler):
        """Test triggering manual update."""
        symbols = ["AAPL", "GOOGL"]
        
        with patch.object(scheduler, '_update_single_stock') as mock_update:
            mock_update.side_effect = [
                {"symbol": "AAPL", "success": True, "update_type": "incremental", "retry_count": 0},
                {"symbol": "GOOGL", "success": False, "error": "Test error", "retry_count": 1}
            ]
            
            result = await scheduler.trigger_manual_update(symbols)
            
            assert result["status"] == "completed"
            assert result["total_symbols"] == 2
            assert result["successful_updates"] == 1
            assert result["failed_updates"] == 1

    @pytest.mark.asyncio
    async def test_trigger_manual_update_no_symbols(self, scheduler):
        """Test triggering manual update with no symbols."""
        with patch.object(scheduler, '_get_tracked_symbols', return_value=[]):
            result = await scheduler.trigger_manual_update()
            
            assert result["status"] == "completed"
            assert result["total_symbols"] == 0

    def test_get_scheduler_status_running(self, scheduler):
        """Test getting scheduler status when running."""
        scheduler.is_running = True
        
        # Mock a job
        mock_job = Mock()
        mock_job.id = "daily_stock_update"
        mock_job.name = "Daily Stock Data Update"
        mock_job.next_run_time = datetime(2024, 1, 1, 18, 0)
        mock_job.trigger = "cron"
        
        with patch.object(scheduler.scheduler, 'get_jobs', return_value=[mock_job]):
            status = scheduler.get_scheduler_status()
            
            assert status["is_running"] is True
            assert len(status["jobs"]) == 1
            assert status["jobs"][0]["id"] == "daily_stock_update"

    def test_get_scheduler_status_not_running(self, scheduler):
        """Test getting scheduler status when not running."""
        status = scheduler.get_scheduler_status()
        
        assert status["is_running"] is False
        assert status["jobs"] == []

    def test_job_executed_event(self, scheduler, caplog):
        """Test job executed event handler."""
        event = Mock()
        event.job_id = "test_job"
        
        scheduler._job_executed(event)
        
        assert "Scheduled job 'test_job' executed successfully" in caplog.text

    def test_job_error_event(self, scheduler, caplog):
        """Test job error event handler."""
        event = Mock()
        event.job_id = "test_job"
        event.exception = Exception("Test error")
        
        scheduler._job_error(event)
        
        assert "Scheduled job 'test_job' failed" in caplog.text


@pytest.mark.integration
class TestDataSchedulerIntegration:
    """Integration tests for DataScheduler with real components."""

    @pytest.fixture
    def real_scheduler(self, mock_db):
        """Create scheduler with real components but mocked database."""
        scheduler = DataScheduler(db=mock_db)
        # Reduce delays for faster testing
        scheduler.rate_limit_delay = 0.1
        scheduler.retry_delay = 0.1
        return scheduler

    @pytest.mark.asyncio
    async def test_full_update_workflow(self, real_scheduler, mock_db):
        """Test the complete update workflow."""
        # Mock tracked symbols
        mock_db["stocks"].aggregate.return_value = [
            {"symbol": "AAPL"},
            {"symbol": "GOOGL"}
        ]
        
        # Mock the entire update process to avoid complex mocking
        with patch.object(real_scheduler, '_update_single_stock') as mock_update:
            mock_update.side_effect = [
                {"symbol": "AAPL", "success": True, "update_type": "incremental", "retry_count": 0},
                {"symbol": "GOOGL", "success": True, "update_type": "skipped", "retry_count": 0}
            ]
            
            with patch.object(real_scheduler, '_save_update_summary'):
                result = await real_scheduler.run_daily_update()
                
                assert result["status"] == "completed"
                assert result["total_symbols"] == 2
                assert result["successful_updates"] == 2
                assert result["failed_updates"] == 0

    @pytest.mark.asyncio
    async def test_scheduler_lifecycle(self, real_scheduler):
        """Test complete scheduler lifecycle."""
        # Start scheduler
        await real_scheduler.start()
        assert real_scheduler.is_running
        
        # Check status
        status = real_scheduler.get_scheduler_status()
        assert status["is_running"] is True
        assert len(status["jobs"]) == 1
        
        # Stop scheduler
        await real_scheduler.stop()
        assert not real_scheduler.is_running