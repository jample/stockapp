#!/usr/bin/env python3
"""
Demo script for the data scheduler functionality.

This script demonstrates:
1. Starting the data scheduler
2. Adding symbols for tracking
3. Triggering manual updates
4. Checking scheduler status
5. Stopping the scheduler
"""

import asyncio
import logging
from datetime import datetime
from src.stock_analytics_app.database import init_database, close_database, get_sync_database
from src.stock_analytics_app.services.data_scheduler import DataScheduler
from src.stock_analytics_app.services.yahoo_finance_fetcher import YahooFinanceFetcher
from src.stock_analytics_app.utils.logging import setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


async def demo_scheduler():
    """Demonstrate the data scheduler functionality."""
    print("=" * 60)
    print("Stock Analytics App - Data Scheduler Demo")
    print("=" * 60)
    
    try:
        # Initialize database
        print("\n1. Initializing database...")
        await init_database()
        db = get_sync_database()
        
        # Create scheduler instance
        print("\n2. Creating data scheduler...")
        scheduler = DataScheduler(db=db)
        
        # Start the scheduler
        print("\n3. Starting scheduler...")
        await scheduler.start()
        
        # Check scheduler status
        print("\n4. Checking scheduler status...")
        status = scheduler.get_scheduler_status()
        print(f"   - Running: {status['is_running']}")
        print(f"   - Timezone: {status['timezone']}")
        print(f"   - Daily update time: {status['daily_update_time']}")
        print(f"   - Batch size: {status['batch_size']}")
        print(f"   - Rate limit delay: {status['rate_limit_delay']}s")
        print(f"   - Max retries: {status['max_retries']}")
        print(f"   - Scheduled jobs: {len(status['jobs'])}")
        
        # Add some sample data first
        print("\n5. Adding sample stock data...")
        fetcher = YahooFinanceFetcher(db)
        
        sample_symbols = ["AAPL", "GOOGL", "MSFT"]
        for symbol in sample_symbols:
            print(f"   - Fetching data for {symbol}...")
            success = fetcher.fetch_and_save(symbol, period="5d")
            if success:
                print(f"     ✓ Successfully added {symbol}")
            else:
                print(f"     ✗ Failed to add {symbol}")
        
        # Add symbols for tracking
        print("\n6. Adding symbols for daily tracking...")
        for symbol in sample_symbols:
            success = await scheduler.add_symbol_for_tracking(symbol)
            if success:
                print(f"   ✓ Added {symbol} for daily tracking")
            else:
                print(f"   ✗ Failed to add {symbol} for tracking")
        
        # Trigger a manual update
        print("\n7. Triggering manual update...")
        update_result = await scheduler.trigger_manual_update(sample_symbols)
        print(f"   - Status: {update_result['status']}")
        print(f"   - Total symbols: {update_result['total_symbols']}")
        print(f"   - Successful updates: {update_result['successful_updates']}")
        print(f"   - Failed updates: {update_result['failed_updates']}")
        print(f"   - Duration: {update_result['duration_seconds']:.2f}s")
        
        # Show update results
        if update_result['results']:
            print("\n   Update details:")
            for result in update_result['results']:
                status_icon = "✓" if result['success'] else "✗"
                print(f"     {status_icon} {result['symbol']}: {result.get('update_type', 'failed')}")
                if not result['success'] and 'error' in result:
                    print(f"       Error: {result['error']}")
        
        # Show tracked symbols
        print("\n8. Current tracked symbols:")
        tracked_symbols = scheduler._get_tracked_symbols()
        if tracked_symbols:
            for symbol in tracked_symbols:
                print(f"   - {symbol}")
        else:
            print("   No symbols currently tracked")
        
        # Remove one symbol from tracking
        if tracked_symbols:
            symbol_to_remove = tracked_symbols[0]
            print(f"\n9. Removing {symbol_to_remove} from tracking...")
            success = await scheduler.remove_symbol_from_tracking(symbol_to_remove)
            if success:
                print(f"   ✓ Removed {symbol_to_remove} from tracking")
            else:
                print(f"   ✗ Failed to remove {symbol_to_remove} from tracking")
        
        # Final status check
        print("\n10. Final scheduler status...")
        final_status = scheduler.get_scheduler_status()
        print(f"    - Still running: {final_status['is_running']}")
        print(f"    - Active jobs: {len(final_status['jobs'])}")
        
        # Stop the scheduler
        print("\n11. Stopping scheduler...")
        await scheduler.stop()
        print("    ✓ Scheduler stopped successfully")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}", exc_info=True)
        print(f"\n❌ Demo failed: {e}")
    
    finally:
        # Cleanup
        print("\n12. Cleaning up...")
        try:
            await close_database()
            print("    ✓ Database connections closed")
        except Exception as e:
            print(f"    ✗ Error closing database: {e}")
    
    print("\n" + "=" * 60)
    print("Demo completed!")
    print("=" * 60)


async def demo_scheduler_simple():
    """Simple demo showing basic scheduler operations."""
    print("\n" + "=" * 40)
    print("Simple Scheduler Demo")
    print("=" * 40)
    
    try:
        await init_database()
        db = get_sync_database()
        
        scheduler = DataScheduler(db=db)
        
        print("Starting scheduler...")
        await scheduler.start()
        
        print("Scheduler status:")
        status = scheduler.get_scheduler_status()
        print(f"  Running: {status['is_running']}")
        print(f"  Jobs: {len(status['jobs'])}")
        
        print("Stopping scheduler...")
        await scheduler.stop()
        print("Done!")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        await close_database()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "simple":
        asyncio.run(demo_scheduler_simple())
    else:
        asyncio.run(demo_scheduler())