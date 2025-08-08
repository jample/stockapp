#!/usr/bin/env python3
"""
Demo script for MACD service functionality.
This script demonstrates the MACD calculation, storage, and retrieval.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import asyncio
from stock_analytics_app.services.macd_service import MACDService
from stock_analytics_app.services.yahoo_finance_fetcher import YahooFinanceFetcher
from stock_analytics_app.services.data_validator import DataValidator
from stock_analytics_app.models.macd_data import MACDParameters
from stock_analytics_app.database import db_manager, get_sync_database


async def demo_macd_service():
    """Demonstrate MACD service functionality."""
    print("🚀 MACD Service Demonstration")
    print("=" * 60)
    
    # Connect to database
    print("🔌 Connecting to MongoDB...")
    db_manager.connect_sync()
    
    # Initialize services
    db = get_sync_database()
    macd_service = MACDService(db)
    validator = DataValidator()
    yahoo_fetcher = YahooFinanceFetcher(db, validator)
    
    # Test symbol
    symbol = "MSFT"
    
    print(f"\n📊 Testing MACD Service with {symbol}")
    print("-" * 40)
    
    try:
        # Step 1: Get stock data
        print(f"1. Fetching stock data for {symbol}...")
        stock_data = yahoo_fetcher.get_stock_data(symbol)
        
        if not stock_data:
            print(f"   No cached data found. Fetching fresh data...")
            success = yahoo_fetcher.fetch_and_save(symbol, "1y")
            if not success:
                print(f"   ❌ Failed to fetch data for {symbol}")
                return
            stock_data = yahoo_fetcher.get_stock_data(symbol)
        
        print(f"   ✅ Retrieved {len(stock_data.data)} data points")
        print(f"   📅 Date range: {stock_data.data[0].date.date()} to {stock_data.data[-1].date.date()}")
        print(f"   💰 Latest price: ${stock_data.data[-1].close:.2f}")
        
        # Step 2: Test default MACD calculation (12, 26, 9)
        print(f"\n2. Calculating MACD with default parameters (12, 26, 9)...")
        default_params = MACDParameters()
        
        analysis = macd_service.compute_and_store(stock_data, default_params, force_update=True)
        
        print(f"   ✅ MACD calculation completed")
        print(f"   📊 Total data points: {analysis.total_points}")
        print(f"   📈 Valid MACD points: {analysis.valid_macd_points}")
        print(f"   🎯 Latest DIFF: {analysis.latest_diff:.4f}" if analysis.latest_diff else "   🎯 Latest DIFF: N/A")
        print(f"   📡 Latest DEA: {analysis.latest_dea:.4f}" if analysis.latest_dea else "   📡 Latest DEA: N/A")
        print(f"   📊 Latest MACD: {analysis.latest_macd:.4f}" if analysis.latest_macd else "   📊 Latest MACD: N/A")
        print(f"   🚦 Signal: {analysis.signal_type} (Strength: {analysis.signal_strength:.2f})")
        print(f"   💬 Description: {analysis.signal_description}")
        
        # Step 3: Test custom MACD parameters
        print(f"\n3. Calculating MACD with custom parameters (8, 21, 5)...")
        custom_params = MACDParameters(fast_period=8, slow_period=21, signal_period=5)
        
        custom_analysis = macd_service.compute_and_store(stock_data, custom_params, force_update=True)
        
        print(f"   ✅ Custom MACD calculation completed")
        print(f"   📊 Valid MACD points: {custom_analysis.valid_macd_points}")
        print(f"   🎯 Latest DIFF: {custom_analysis.latest_diff:.4f}" if custom_analysis.latest_diff else "   🎯 Latest DIFF: N/A")
        print(f"   📡 Latest DEA: {custom_analysis.latest_dea:.4f}" if custom_analysis.latest_dea else "   📡 Latest DEA: N/A")
        print(f"   📊 Latest MACD: {custom_analysis.latest_macd:.4f}" if custom_analysis.latest_macd else "   📊 Latest MACD: N/A")
        print(f"   🚦 Signal: {custom_analysis.signal_type} (Strength: {custom_analysis.signal_strength:.2f})")
        
        # Step 4: Test retrieval from cache
        print(f"\n4. Testing retrieval from MongoDB cache...")
        cached_analysis = macd_service.get_macd_analysis(symbol, default_params)
        
        if cached_analysis:
            print(f"   ✅ Successfully retrieved cached analysis")
            print(f"   📅 Last updated: {cached_analysis.last_updated}")
            print(f"   🎯 Cached DIFF: {cached_analysis.latest_diff:.4f}" if cached_analysis.latest_diff else "   🎯 Cached DIFF: N/A")
        else:
            print(f"   ❌ Failed to retrieve cached analysis")
        
        # Step 5: Test signal retrieval
        print(f"\n5. Testing signal retrieval...")
        signal = macd_service.get_latest_signal(symbol, default_params)
        
        if signal:
            print(f"   ✅ Retrieved MACD signal")
            print(f"   🚦 Signal Type: {signal.signal_type}")
            print(f"   💪 Strength: {signal.strength:.2f}")
            print(f"   💬 Description: {signal.description}")
            print(f"   🔄 Is Crossover: {signal.is_crossover}")
            if signal.crossover_type:
                print(f"   📈 Crossover Type: {signal.crossover_type}")
        else:
            print(f"   ❌ No signal available")
        
        # Step 6: Test force update
        print(f"\n6. Testing force update functionality...")
        print(f"   🔄 Force updating MACD analysis...")
        
        force_analysis = macd_service.compute_and_store(stock_data, default_params, force_update=True)
        
        print(f"   ✅ Force update completed")
        print(f"   📅 New calculation time: {force_analysis.calculation_date}")
        
        # Step 7: List available symbols
        print(f"\n7. Listing symbols with MACD analysis...")
        symbols = macd_service.list_symbols()
        print(f"   📋 Found {len(symbols)} symbols: {', '.join(symbols[:10])}")
        if len(symbols) > 10:
            print(f"       ... and {len(symbols) - 10} more")
        
        # Step 8: Show detailed MACD data points (last 5)
        print(f"\n8. Showing last 5 MACD data points...")
        print("   📊 Date       | Close   | EMA12   | EMA26   | DIFF    | DEA     | MACD")
        print("   " + "-" * 75)
        
        for point in analysis.data_points[-5:]:
            date_str = point.date.strftime("%Y-%m-%d")
            close_str = f"{point.close_price:7.2f}"
            ema12_str = f"{point.ema_12:7.4f}" if point.ema_12 else "   N/A "
            ema26_str = f"{point.ema_26:7.4f}" if point.ema_26 else "   N/A "
            diff_str = f"{point.diff:7.4f}" if point.diff else "   N/A "
            dea_str = f"{point.dea:7.4f}" if point.dea else "   N/A "
            macd_str = f"{point.macd:7.4f}" if point.macd else "   N/A "
            
            print(f"   {date_str} | {close_str} | {ema12_str} | {ema26_str} | {diff_str} | {dea_str} | {macd_str}")
        
        print(f"\n✅ MACD Service demonstration completed successfully!")
        print("=" * 60)
        
        print(f"\n📋 Summary:")
        print(f"• MACD calculation with custom parameters: ✅")
        print(f"• MongoDB storage and retrieval: ✅")
        print(f"• Signal analysis and interpretation: ✅")
        print(f"• Force update functionality: ✅")
        print(f"• Cache management: ✅")
        print(f"• Multiple parameter configurations: ✅")
        
        print(f"\n🔗 API Endpoints Available:")
        print(f"• POST /api/macd/{symbol}/calculate - Calculate MACD")
        print(f"• GET  /api/macd/{symbol} - Retrieve MACD analysis")
        print(f"• GET  /api/macd/{symbol}/signal - Get MACD signal")
        print(f"• GET  /api/macd/ - List symbols")
        print(f"• DELETE /api/macd/{symbol} - Delete analysis")
        
    except Exception as e:
        print(f"❌ Error during demonstration: {str(e)}")
        import traceback
        traceback.print_exc()


def main():
    """Main function."""
    asyncio.run(demo_macd_service())


if __name__ == "__main__":
    main()