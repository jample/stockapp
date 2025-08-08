"""Daily data update scheduler service using APScheduler."""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
from pymongo.database import Database

from ..config import get_settings
from ..database import get_sync_database
from .yahoo_finance_fetcher import YahooFinanceFetcher
from .data_validator import DataValidator
from ..models.stock_data import DataUpdateLog

logger = logging.getLogger(__name__)
settings = get_settings()


class DataScheduler:
    """Daily data update scheduler for stock data."""

    def __init__(self, db: Optional[Database] = None):
        """
        Initialize the data scheduler.
        
        Args:
            db: MongoDB database instance
        """
        self.db = db if db is not None else get_sync_database()
        self.scheduler = AsyncIOScheduler(timezone=settings.scheduler_timezone)
        self.fetcher = YahooFinanceFetcher(self.db)
        self.validator = DataValidator()
        self.is_running = False
        self.batch_size = 10  # Process stocks in batches
        self.rate_limit_delay = 1.0  # Delay between API calls in seconds
        self.max_retries = 3
        self.retry_delay = 5  # Initial retry delay in seconds
        
        # Setup event listeners
        self.scheduler.add_listener(self._job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)

    async def start(self) -> None:
        """Start the scheduler."""
        if self.is_running:
            logger.warning("Scheduler is already running")
            return

        try:
            # Schedule daily update job
            self.scheduler.add_job(
                self.run_daily_update,
                trigger=CronTrigger(
                    hour=settings.daily_update_hour,
                    minute=settings.daily_update_minute,
                    timezone=settings.scheduler_timezone
                ),
                id="daily_stock_update",
                name="Daily Stock Data Update",
                replace_existing=True,
                max_instances=1,
                coalesce=True
            )

            self.scheduler.start()
            self.is_running = True
            logger.info(
                f"Data scheduler started. Daily updates scheduled for "
                f"{settings.daily_update_hour:02d}:{settings.daily_update_minute:02d} "
                f"{settings.scheduler_timezone}"
            )

        except Exception as e:
            logger.error(f"Failed to start scheduler: {e}")
            raise

    async def stop(self) -> None:
        """Stop the scheduler."""
        if not self.is_running:
            logger.warning("Scheduler is not running")
            return

        try:
            self.scheduler.shutdown(wait=True)
            self.is_running = False
            logger.info("Data scheduler stopped")

        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")
            raise

    async def run_daily_update(self) -> Dict[str, Any]:
        """
        Run the daily update process for all tracked stocks.
        
        Returns:
            Summary of the update process
        """
        start_time = datetime.utcnow()
        logger.info("Starting daily stock data update")

        # Get list of tracked stocks
        tracked_symbols = self._get_tracked_symbols()
        if not tracked_symbols:
            logger.warning("No tracked symbols found for daily update")
            return {
                "status": "completed",
                "total_symbols": 0,
                "successful_updates": 0,
                "failed_updates": 0,
                "duration_seconds": 0
            }

        logger.info(f"Found {len(tracked_symbols)} symbols to update")

        # Process stocks in batches
        successful_updates = 0
        failed_updates = 0
        update_results = []

        for batch_start in range(0, len(tracked_symbols), self.batch_size):
            batch_end = min(batch_start + self.batch_size, len(tracked_symbols))
            batch_symbols = tracked_symbols[batch_start:batch_end]
            
            logger.info(f"Processing batch {batch_start//self.batch_size + 1}: "
                       f"symbols {batch_start + 1}-{batch_end}")

            # Process batch with rate limiting
            batch_results = await self._process_batch(batch_symbols)
            update_results.extend(batch_results)

            # Count results
            for result in batch_results:
                if result["success"]:
                    successful_updates += 1
                else:
                    failed_updates += 1

            # Rate limiting between batches
            if batch_end < len(tracked_symbols):
                await asyncio.sleep(self.rate_limit_delay)

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        summary = {
            "status": "completed",
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_seconds": duration,
            "total_symbols": len(tracked_symbols),
            "successful_updates": successful_updates,
            "failed_updates": failed_updates,
            "batch_size": self.batch_size,
            "results": update_results
        }

        logger.info(
            f"Daily update completed. Success: {successful_updates}, "
            f"Failed: {failed_updates}, Duration: {duration:.1f}s"
        )

        # Save update summary
        await self._save_update_summary(summary)

        return summary

    async def _process_batch(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """
        Process a batch of symbols with concurrent execution.
        
        Args:
            symbols: List of stock symbols to process
            
        Returns:
            List of update results
        """
        results = []
        
        # Use ThreadPoolExecutor for concurrent processing
        with ThreadPoolExecutor(max_workers=min(len(symbols), 5)) as executor:
            # Submit all tasks
            future_to_symbol = {
                executor.submit(self._update_single_stock, symbol): symbol
                for symbol in symbols
            }

            # Collect results as they complete
            for future in as_completed(future_to_symbol):
                symbol = future_to_symbol[future]
                try:
                    result = future.result()
                    results.append(result)
                    
                    # Rate limiting between individual requests
                    time.sleep(self.rate_limit_delay)
                    
                except Exception as e:
                    logger.error(f"Unexpected error processing {symbol}: {e}")
                    results.append({
                        "symbol": symbol,
                        "success": False,
                        "error": str(e),
                        "retry_count": 0
                    })

        return results

    def _update_single_stock(self, symbol: str) -> Dict[str, Any]:
        """
        Update a single stock with retry logic.
        
        Args:
            symbol: Stock symbol to update
            
        Returns:
            Update result dictionary
        """
        retry_count = 0
        last_error = None

        while retry_count <= self.max_retries:
            try:
                # Check if incremental update is needed
                if self._needs_update(symbol):
                    success = self._perform_incremental_update(symbol)
                    
                    if success:
                        return {
                            "symbol": symbol,
                            "success": True,
                            "update_type": "incremental",
                            "retry_count": retry_count
                        }
                    else:
                        raise Exception("Incremental update failed")
                else:
                    logger.info(f"Data for {symbol} is up to date, skipping")
                    return {
                        "symbol": symbol,
                        "success": True,
                        "update_type": "skipped",
                        "retry_count": 0
                    }

            except Exception as e:
                last_error = str(e)
                retry_count += 1
                
                if retry_count <= self.max_retries:
                    delay = self.retry_delay * (2 ** (retry_count - 1))  # Exponential backoff
                    logger.warning(
                        f"Update failed for {symbol} (attempt {retry_count}): {e}. "
                        f"Retrying in {delay}s"
                    )
                    time.sleep(delay)
                else:
                    logger.error(f"Max retries exceeded for {symbol}: {e}")

        return {
            "symbol": symbol,
            "success": False,
            "error": last_error,
            "retry_count": retry_count - 1
        }

    def _needs_update(self, symbol: str) -> bool:
        """
        Check if a stock needs to be updated.
        
        Args:
            symbol: Stock symbol to check
            
        Returns:
            True if update is needed, False otherwise
        """
        try:
            stock_data = self.fetcher.get_stock_data(symbol)
            
            if not stock_data:
                logger.info(f"No existing data for {symbol}, update needed")
                return True

            # Check if data is stale (older than 1 day)
            if not self.validator.check_data_freshness(stock_data.last_updated):
                logger.info(f"Data for {symbol} is stale, update needed")
                return True

            # Check if we have data for the latest trading day
            if not self._has_latest_trading_data(stock_data):
                logger.info(f"Missing latest trading data for {symbol}, update needed")
                return True

            return False

        except Exception as e:
            logger.error(f"Error checking update need for {symbol}: {e}")
            return True  # Update on error to be safe

    def _has_latest_trading_data(self, stock_data) -> bool:
        """
        Check if we have data for the latest trading day.
        
        Args:
            stock_data: StockData object
            
        Returns:
            True if we have latest data, False otherwise
        """
        if not stock_data.data:
            return False

        # Get the latest data point date
        latest_date = max(point.date for point in stock_data.data)
        
        # Check if it's within the last 2 trading days (accounting for weekends)
        now = datetime.utcnow()
        days_diff = (now - latest_date).days
        
        # If it's Monday, we might be missing Friday's data
        if now.weekday() == 0:  # Monday
            return days_diff <= 3
        # For other days, 1-2 days is acceptable
        else:
            return days_diff <= 2

    def _perform_incremental_update(self, symbol: str) -> bool:
        """
        Perform incremental update for a stock.
        
        Args:
            symbol: Stock symbol to update
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get existing data to determine the period needed
            existing_data = self.fetcher.get_stock_data(symbol)
            
            if existing_data and existing_data.data:
                # Get data since the last update with some overlap
                latest_date = max(point.date for point in existing_data.data)
                days_since = (datetime.utcnow() - latest_date).days
                
                # Fetch with some overlap to ensure we don't miss any data
                period = f"{max(days_since + 2, 5)}d"
            else:
                # No existing data, fetch full year
                period = "1y"

            # Fetch and save the data
            return self.fetcher.fetch_and_save(symbol, period)

        except Exception as e:
            logger.error(f"Error performing incremental update for {symbol}: {e}")
            return False

    def _get_tracked_symbols(self) -> List[str]:
        """
        Get list of symbols that should be tracked for daily updates.
        
        Returns:
            List of stock symbols
        """
        try:
            # Get all symbols that have been accessed in the last 30 days
            # or have been explicitly marked for tracking
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            pipeline = [
                {
                    "$match": {
                        "$or": [
                            {"last_updated": {"$gte": cutoff_date}},
                            {"update_frequency": "daily"}
                        ]
                    }
                },
                {"$project": {"symbol": 1}},
                {"$sort": {"symbol": 1}}
            ]

            symbols = []
            for doc in self.db[settings.mongodb_collection_stocks].aggregate(pipeline):
                symbols.append(doc["symbol"])

            return symbols

        except Exception as e:
            logger.error(f"Error getting tracked symbols: {e}")
            return []

    async def _save_update_summary(self, summary: Dict[str, Any]) -> None:
        """
        Save update summary to the database.
        
        Args:
            summary: Update summary dictionary
        """
        try:
            # Create a summary log entry
            log_entry = DataUpdateLog(
                symbol="DAILY_UPDATE_SUMMARY",
                update_type="daily_batch",
                start_time=datetime.fromisoformat(summary["start_time"]),
                end_time=datetime.fromisoformat(summary["end_time"]),
                status="success" if summary["failed_updates"] == 0 else "partial",
                records_updated=summary["successful_updates"],
                data_source="yahoo_finance"
            )

            self.db[settings.mongodb_collection_logs].insert_one(log_entry.to_dict())
            logger.info("Update summary saved to database")

        except Exception as e:
            logger.error(f"Error saving update summary: {e}")

    def _job_executed(self, event) -> None:
        """Handle job execution event."""
        logger.info(f"Scheduled job '{event.job_id}' executed successfully")

    def _job_error(self, event) -> None:
        """Handle job error event."""
        logger.error(f"Scheduled job '{event.job_id}' failed: {event.exception}")

    async def add_symbol_for_tracking(self, symbol: str) -> bool:
        """
        Add a symbol for daily tracking.
        
        Args:
            symbol: Stock symbol to track
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Update the stock document to mark it for daily updates
            result = self.db[settings.mongodb_collection_stocks].update_one(
                {"symbol": symbol.upper()},
                {"$set": {"update_frequency": "daily"}},
                upsert=False
            )

            if result.matched_count > 0:
                logger.info(f"Added {symbol} for daily tracking")
                return True
            else:
                logger.warning(f"Symbol {symbol} not found in database")
                return False

        except Exception as e:
            logger.error(f"Error adding {symbol} for tracking: {e}")
            return False

    async def remove_symbol_from_tracking(self, symbol: str) -> bool:
        """
        Remove a symbol from daily tracking.
        
        Args:
            symbol: Stock symbol to stop tracking
            
        Returns:
            True if successful, False otherwise
        """
        try:
            result = self.db[settings.mongodb_collection_stocks].update_one(
                {"symbol": symbol.upper()},
                {"$set": {"update_frequency": "manual"}}
            )

            if result.matched_count > 0:
                logger.info(f"Removed {symbol} from daily tracking")
                return True
            else:
                logger.warning(f"Symbol {symbol} not found in database")
                return False

        except Exception as e:
            logger.error(f"Error removing {symbol} from tracking: {e}")
            return False

    async def trigger_manual_update(self, symbols: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Trigger a manual update for specific symbols or all tracked symbols.
        
        Args:
            symbols: List of symbols to update, or None for all tracked symbols
            
        Returns:
            Update summary
        """
        logger.info("Starting manual update")
        
        if symbols is None:
            symbols = self._get_tracked_symbols()
        
        if not symbols:
            return {
                "status": "completed",
                "total_symbols": 0,
                "successful_updates": 0,
                "failed_updates": 0
            }

        # Process the update
        start_time = datetime.utcnow()
        successful_updates = 0
        failed_updates = 0
        results = []

        for symbol in symbols:
            result = self._update_single_stock(symbol)
            results.append(result)
            
            if result["success"]:
                successful_updates += 1
            else:
                failed_updates += 1

        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()

        summary = {
            "status": "completed",
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_seconds": duration,
            "total_symbols": len(symbols),
            "successful_updates": successful_updates,
            "failed_updates": failed_updates,
            "results": results
        }

        logger.info(
            f"Manual update completed. Success: {successful_updates}, "
            f"Failed: {failed_updates}, Duration: {duration:.1f}s"
        )

        return summary

    def get_scheduler_status(self) -> Dict[str, Any]:
        """
        Get current scheduler status.
        
        Returns:
            Scheduler status information
        """
        jobs = []
        if self.is_running:
            for job in self.scheduler.get_jobs():
                jobs.append({
                    "id": job.id,
                    "name": job.name,
                    "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger)
                })

        return {
            "is_running": self.is_running,
            "timezone": settings.scheduler_timezone,
            "daily_update_time": f"{settings.daily_update_hour:02d}:{settings.daily_update_minute:02d}",
            "batch_size": self.batch_size,
            "rate_limit_delay": self.rate_limit_delay,
            "max_retries": self.max_retries,
            "jobs": jobs
        }