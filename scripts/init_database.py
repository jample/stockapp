#!/usr/bin/env python3
"""
Database initialization script for Stock Analytics App.

This script initializes the MongoDB database with:
- Required collections and indexes
- Sample data for development and testing
- Data validation and schema setup
"""

import asyncio
import logging
import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.stock_analytics_app.database import init_database, close_database, db_manager
from src.stock_analytics_app.models import (
    StockData, StockDataPoint, KPIAnalysis, UserSession, AnalysisCache,
    DataUpdateLog, UserPreferences, IndicatorValue, TrendIndicators,
    MomentumIndicators, VolumeIndicators, VolumeIndicator, CalculationParams
)
from src.stock_analytics_app.repositories import (
    StockRepository, KPIRepository, UserSessionRepository, 
    AnalysisCacheRepository, DataUpdateLogRepository
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseInitializer:
    """Database initialization and sample data creation."""
    
    def __init__(self):
        self.stock_repo = StockRepository()
        self.kpi_repo = KPIRepository()
        self.session_repo = UserSessionRepository()
        self.cache_repo = AnalysisCacheRepository()
        self.log_repo = DataUpdateLogRepository()

    async def initialize_database(self, include_sample_data: bool = True):
        """Initialize database with collections, indexes, and optional sample data."""
        try:
            logger.info("🚀 Starting database initialization...")
            
            # Initialize database connections and indexes
            await init_database()
            logger.info("✅ Database connections and indexes created")
            
            if include_sample_data:
                await self._create_sample_data()
                logger.info("✅ Sample data created")
            
            await self._verify_database_setup()
            logger.info("✅ Database setup verified")
            
            logger.info("🎉 Database initialization completed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Database initialization failed: {e}")
            raise
        finally:
            await close_database()

    async def _create_sample_data(self):
        """Create comprehensive sample data for development and testing."""
        logger.info("📊 Creating sample stock data...")
        await self._create_sample_stocks()
        
        logger.info("📈 Creating sample KPI analyses...")
        await self._create_sample_kpi_analyses()
        
        logger.info("👤 Creating sample user sessions...")
        await self._create_sample_user_sessions()
        
        logger.info("💾 Creating sample analysis cache...")
        await self._create_sample_analysis_cache()
        
        logger.info("📝 Creating sample update logs...")
        await self._create_sample_update_logs()

    async def _create_sample_stocks(self):
        """Create sample stock data for popular stocks."""
        sample_stocks = [
            {
                "symbol": "AAPL",
                "company_name": "Apple Inc.",
                "data_points": self._generate_stock_data_points(150.0, 30)
            },
            {
                "symbol": "GOOGL", 
                "company_name": "Alphabet Inc.",
                "data_points": self._generate_stock_data_points(2800.0, 30)
            },
            {
                "symbol": "MSFT",
                "company_name": "Microsoft Corporation", 
                "data_points": self._generate_stock_data_points(420.0, 30)
            },
            {
                "symbol": "TSLA",
                "company_name": "Tesla, Inc.",
                "data_points": self._generate_stock_data_points(250.0, 30)
            },
            {
                "symbol": "AMZN",
                "company_name": "Amazon.com, Inc.",
                "data_points": self._generate_stock_data_points(180.0, 30)
            }
        ]
        
        for stock_info in sample_stocks:
            try:
                # Check if stock already exists
                existing = await self.stock_repo.find_by_symbol(stock_info["symbol"])
                if existing:
                    logger.info(f"  📊 Stock {stock_info['symbol']} already exists, skipping...")
                    continue
                
                stock_data = StockData(
                    symbol=stock_info["symbol"],
                    company_name=stock_info["company_name"],
                    data=stock_info["data_points"]
                )
                
                await self.stock_repo.create(stock_data)
                logger.info(f"  ✅ Created stock data for {stock_info['symbol']}")
                
            except Exception as e:
                logger.warning(f"  ⚠️ Failed to create stock {stock_info['symbol']}: {e}")

    def _generate_stock_data_points(self, base_price: float, days: int) -> List[StockDataPoint]:
        """Generate realistic stock data points for the last N days."""
        import random
        
        data_points = []
        current_price = base_price
        
        for i in range(days):
            date = datetime.utcnow() - timedelta(days=days-i)
            
            # Generate realistic price movement (±5% daily volatility)
            daily_change = random.uniform(-0.05, 0.05)
            close_price = current_price * (1 + daily_change)
            
            # Generate OHLC data with proper validation
            open_price = current_price
            
            # Ensure high is the highest and low is the lowest
            price_range = [open_price, close_price]
            base_high = max(price_range)
            base_low = min(price_range)
            
            # Add some volatility to high/low
            high = base_high * random.uniform(1.001, 1.02)
            low = base_low * random.uniform(0.98, 0.999)
            
            # Generate volume (1M to 10M shares)
            volume = random.randint(1000000, 10000000)
            
            data_point = StockDataPoint(
                date=date,
                open=round(open_price, 2),
                high=round(high, 2),
                low=round(low, 2),
                close=round(close_price, 2),
                volume=volume,
                adjusted_close=round(close_price, 2)
            )
            
            data_points.append(data_point)
            current_price = close_price
        
        return data_points

    async def _create_sample_kpi_analyses(self):
        """Create sample KPI analyses for stocks."""
        symbols = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN"]
        
        for symbol in symbols:
            try:
                # Check if KPI analysis already exists
                existing = await self.kpi_repo.find_by_symbol(symbol)
                if existing:
                    logger.info(f"  📈 KPI analysis for {symbol} already exists, skipping...")
                    continue
                
                kpi_analysis = KPIAnalysis(
                    symbol=symbol,
                    calculation_date=datetime.utcnow(),
                    indicators=self._generate_sample_indicators(),
                    trend=self._generate_trend_indicators(),
                    momentum=self._generate_momentum_indicators(),
                    volume=self._generate_volume_indicators(),
                    overall_signal=self._generate_overall_signal(),
                    confidence_score=round(random.uniform(60, 95), 1),
                    recommendations=self._generate_recommendations(),
                    calculation_params=CalculationParams(
                        periods={"rsi": 14, "macd_fast": 12, "macd_slow": 26, "sma": 20},
                        custom_settings={"volatility_threshold": 0.02}
                    )
                )
                
                await self.kpi_repo.save_kpi_analysis(kpi_analysis)
                logger.info(f"  ✅ Created KPI analysis for {symbol}")
                
            except Exception as e:
                logger.warning(f"  ⚠️ Failed to create KPI analysis for {symbol}: {e}")

    def _generate_sample_indicators(self) -> Dict[str, Any]:
        """Generate sample technical indicators."""
        import random
        
        return {
            "rsi": {
                "value": round(random.uniform(30, 70), 2),
                "signal": random.choice(["bullish", "bearish", "neutral"]),
                "interpretation": "RSI indicates moderate momentum"
            },
            "macd": {
                "macd_line": round(random.uniform(-2, 2), 3),
                "signal_line": round(random.uniform(-2, 2), 3),
                "histogram": round(random.uniform(-1, 1), 3),
                "signal": random.choice(["bullish_crossover", "bearish_crossover", "neutral"]),
                "interpretation": "MACD shows trend momentum"
            },
            "bollinger_bands": {
                "upper": round(random.uniform(160, 180), 2),
                "middle": round(random.uniform(150, 160), 2),
                "lower": round(random.uniform(140, 150), 2),
                "bandwidth": round(random.uniform(0.1, 0.3), 3),
                "signal": random.choice(["overbought", "oversold", "neutral"])
            }
        }

    def _generate_trend_indicators(self) -> TrendIndicators:
        """Generate sample trend indicators."""
        import random
        
        return TrendIndicators(
            sma_20=IndicatorValue(
                value=round(random.uniform(150, 160), 2),
                signal="bullish",
                interpretation="Price above 20-day SMA indicates uptrend"
            ),
            sma_50=IndicatorValue(
                value=round(random.uniform(145, 155), 2),
                signal="neutral",
                interpretation="Price near 50-day SMA"
            )
        )

    def _generate_momentum_indicators(self) -> MomentumIndicators:
        """Generate sample momentum indicators."""
        import random
        
        return MomentumIndicators(
            rsi=IndicatorValue(
                value=round(random.uniform(40, 60), 2),
                signal="neutral",
                interpretation="RSI in neutral range"
            )
        )

    def _generate_volume_indicators(self) -> VolumeIndicators:
        """Generate sample volume indicators."""
        import random
        
        return VolumeIndicators(
            obv=VolumeIndicator(
                value=random.randint(1000000, 5000000),
                trend="increasing",
                interpretation="Volume trend supports price movement"
            )
        )

    def _generate_overall_signal(self) -> str:
        """Generate overall trading signal."""
        import random
        return random.choice(["strong_buy", "buy", "hold", "sell", "strong_sell"])

    def _generate_recommendations(self) -> List[str]:
        """Generate sample recommendations."""
        import random
        
        all_recommendations = [
            "Monitor for breakout above resistance",
            "Watch for volume confirmation",
            "Consider taking profits at resistance levels",
            "Look for pullback entry opportunities",
            "Monitor earnings announcement impact",
            "Watch sector rotation effects",
            "Consider risk management with stop losses"
        ]
        
        return random.sample(all_recommendations, random.randint(2, 4))

    async def _create_sample_user_sessions(self):
        """Create sample user sessions."""
        sample_sessions = [
            {
                "session_id": "demo_user_001",
                "search_history": ["AAPL", "GOOGL", "MSFT"],
                "preferences": UserPreferences(
                    default_period="1y",
                    chart_type="line",
                    theme="light",
                    default_indicators=["rsi", "macd", "sma_20"],
                    auto_refresh=True
                )
            },
            {
                "session_id": "demo_user_002", 
                "search_history": ["TSLA", "AMZN", "AAPL"],
                "preferences": UserPreferences(
                    default_period="6mo",
                    chart_type="candlestick",
                    theme="dark",
                    default_indicators=["bollinger_bands", "rsi"],
                    auto_refresh=False
                )
            }
        ]
        
        for session_info in sample_sessions:
            try:
                # Check if session already exists
                existing = await self.session_repo.find_by_session_id(session_info["session_id"])
                if existing:
                    logger.info(f"  👤 Session {session_info['session_id']} already exists, skipping...")
                    continue
                
                user_session = UserSession(
                    session_id=session_info["session_id"],
                    search_history=session_info["search_history"],
                    preferences=session_info["preferences"]
                )
                
                await self.session_repo.create(user_session)
                logger.info(f"  ✅ Created user session {session_info['session_id']}")
                
            except Exception as e:
                logger.warning(f"  ⚠️ Failed to create session {session_info['session_id']}: {e}")

    async def _create_sample_analysis_cache(self):
        """Create sample analysis cache entries."""
        cache_entries = [
            {
                "symbol": "AAPL",
                "analysis_type": "technical-indicators",
                "period": "1y",
                "data": {"rsi": 65.5, "macd": {"signal": "bullish"}}
            },
            {
                "symbol": "GOOGL",
                "analysis_type": "kpi",
                "period": "6mo", 
                "data": {"overall_signal": "buy", "confidence": 78.5}
            }
        ]
        
        for entry in cache_entries:
            try:
                # Check if cache entry already exists
                existing = await self.cache_repo.get_cached_analysis(
                    entry["symbol"], entry["analysis_type"], entry["period"]
                )
                if existing:
                    logger.info(f"  💾 Cache for {entry['symbol']} {entry['analysis_type']} already exists, skipping...")
                    continue
                
                await self.cache_repo.cache_analysis(
                    entry["symbol"],
                    entry["analysis_type"], 
                    entry["period"],
                    entry["data"]
                )
                logger.info(f"  ✅ Created cache entry for {entry['symbol']} {entry['analysis_type']}")
                
            except Exception as e:
                logger.warning(f"  ⚠️ Failed to create cache entry: {e}")

    async def _create_sample_update_logs(self):
        """Create sample data update logs."""
        symbols = ["AAPL", "GOOGL", "MSFT"]
        
        for symbol in symbols:
            try:
                log_entry = await self.log_repo.create_log_entry(
                    symbol=symbol,
                    update_type="daily",
                    status="success",
                    data_source="yahoo_finance"
                )
                
                # Complete the log entry
                await self.log_repo.complete_log_entry(
                    log_entry.id,
                    status="success",
                    records_updated=30
                )
                
                logger.info(f"  ✅ Created update log for {symbol}")
                
            except Exception as e:
                logger.warning(f"  ⚠️ Failed to create update log for {symbol}: {e}")

    async def _verify_database_setup(self):
        """Verify that database setup is working correctly."""
        logger.info("🔍 Verifying database setup...")
        
        # Test database connections
        try:
            db = db_manager.async_database
            collections = await db.list_collection_names()
            logger.info(f"  ✅ Found {len(collections)} collections: {collections}")
        except Exception as e:
            logger.error(f"  ❌ Database connection test failed: {e}")
            raise
        
        # Test repository operations
        try:
            stock_count = await self.stock_repo.count()
            kpi_count = await self.kpi_repo.count()
            session_count = await self.session_repo.count()
            
            logger.info(f"  ✅ Data counts - Stocks: {stock_count}, KPIs: {kpi_count}, Sessions: {session_count}")
        except Exception as e:
            logger.error(f"  ❌ Repository test failed: {e}")
            raise

    async def clear_all_data(self):
        """Clear all data from the database (use with caution!)."""
        logger.warning("⚠️ Clearing all data from database...")
        
        try:
            await init_database()
            
            # Clear all collections
            await self.stock_repo.delete_many({})
            await self.kpi_repo.delete_many({})
            await self.session_repo.delete_many({})
            await self.cache_repo.delete_many({})
            await self.log_repo.delete_many({})
            
            logger.info("✅ All data cleared from database")
            
        except Exception as e:
            logger.error(f"❌ Failed to clear database: {e}")
            raise
        finally:
            await close_database()

    async def clear_and_initialize(self, include_sample_data: bool = True):
        """Clear all data and then initialize with fresh data."""
        try:
            logger.info("🚀 Starting database clear and initialization...")
            
            # Initialize database connections and indexes
            await init_database()
            logger.info("✅ Database connections and indexes created")
            
            # Clear existing data
            logger.warning("⚠️ Clearing existing data...")
            await self.stock_repo.delete_many({})
            await self.kpi_repo.delete_many({})
            await self.session_repo.delete_many({})
            await self.cache_repo.delete_many({})
            await self.log_repo.delete_many({})
            logger.info("✅ Existing data cleared")
            
            if include_sample_data:
                await self._create_sample_data()
                logger.info("✅ Sample data created")
            
            await self._verify_database_setup()
            logger.info("✅ Database setup verified")
            
            logger.info("🎉 Database clear and initialization completed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Database initialization failed: {e}")
            raise
        finally:
            await close_database()


async def main():
    """Main function to run database initialization."""
    import argparse
    import random
    
    # Set random seed for reproducible sample data
    random.seed(42)
    
    parser = argparse.ArgumentParser(description="Initialize Stock Analytics Database")
    parser.add_argument("--clear", action="store_true", help="Clear all existing data")
    parser.add_argument("--no-sample-data", action="store_true", help="Skip creating sample data")
    
    args = parser.parse_args()
    
    initializer = DatabaseInitializer()
    
    try:
        if args.clear:
            include_sample_data = not args.no_sample_data
            await initializer.clear_and_initialize(include_sample_data=include_sample_data)
        else:
            include_sample_data = not args.no_sample_data
            await initializer.initialize_database(include_sample_data=include_sample_data)
        
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        exit(1)


if __name__ == "__main__":
    # Import random here to avoid issues with module loading
    import random
    asyncio.run(main())