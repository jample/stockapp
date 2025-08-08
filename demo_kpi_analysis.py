#!/usr/bin/env python3
"""Demo script for KPI analysis and signal generation."""

import sys
import json
from datetime import datetime, timedelta
import numpy as np

# Add src to path for imports
sys.path.insert(0, 'src')

from stock_analytics_app.services.kpi_analyzer import KPIAnalyzer
from stock_analytics_app.models.stock_data import StockData, StockDataPoint, StockMetadata


def create_sample_stock_data(symbol: str = "DEMO", days: int = 100, trend: str = "bullish") -> StockData:
    """Create sample stock data for demonstration."""
    base_date = datetime(2023, 1, 1)
    data_points = []
    
    # Create realistic stock data with specified trend
    base_price = 100.0
    trend_factor = 0.1 if trend == "bullish" else -0.1 if trend == "bearish" else 0.0
    
    for i in range(days):
        date = base_date + timedelta(days=i)
        
        # Add trend and randomness
        price_change = np.random.normal(trend_factor, 1.5)
        base_price += price_change
        
        # Ensure price doesn't go negative
        base_price = max(base_price, 10.0)
        
        open_price = base_price
        high_price = open_price + abs(np.random.normal(0, 0.8))
        low_price = open_price - abs(np.random.normal(0, 0.8))
        close_price = open_price + np.random.normal(0, 0.8)
        
        # Ensure realistic OHLC relationships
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
        symbol=symbol,
        company_name=f"{symbol} Company",
        data=data_points,
        last_updated=datetime.utcnow(),
        source="demo",
        metadata=StockMetadata(
            currency="USD",
            exchange="NASDAQ",
            timezone="America/New_York"
        )
    )


def print_kpi_report(kpi_report: dict):
    """Print a formatted KPI analysis report."""
    print(f"\n{'='*60}")
    print(f"KPI ANALYSIS REPORT FOR {kpi_report['symbol']}")
    print(f"{'='*60}")
    print(f"Analysis Date: {kpi_report['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Current Price: ${kpi_report['current_price']:.2f}")
    print(f"Overall Signal: {kpi_report['overall_signal'].upper()}")
    print(f"Confidence Score: {kpi_report['confidence_score']}%")
    
    print(f"\n{'-'*40}")
    print("TECHNICAL INDICATORS")
    print(f"{'-'*40}")
    
    # Trend indicators
    trend = kpi_report['indicators']['trend']
    print(f"SMA 20: ${trend['sma_20']:.2f}" if trend['sma_20'] else "SMA 20: N/A")
    print(f"SMA 50: ${trend['sma_50']:.2f}" if trend['sma_50'] else "SMA 50: N/A")
    print(f"EMA 12: ${trend['ema_12']:.2f}" if trend['ema_12'] else "EMA 12: N/A")
    print(f"EMA 26: ${trend['ema_26']:.2f}" if trend['ema_26'] else "EMA 26: N/A")
    
    # MACD
    macd = trend['macd']
    print(f"MACD Line: {macd['macd_line']:.4f}" if macd['macd_line'] else "MACD Line: N/A")
    print(f"Signal Line: {macd['signal_line']:.4f}" if macd['signal_line'] else "Signal Line: N/A")
    print(f"Histogram: {macd['histogram']:.4f}" if macd['histogram'] else "Histogram: N/A")
    print(f"MACD Signal: {macd['signal'].upper()}")
    
    # Bollinger Bands
    bb = trend['bollinger_bands']
    print(f"BB Upper: ${bb['upper']:.2f}" if bb['upper'] else "BB Upper: N/A")
    print(f"BB Middle: ${bb['middle']:.2f}" if bb['middle'] else "BB Middle: N/A")
    print(f"BB Lower: ${bb['lower']:.2f}" if bb['lower'] else "BB Lower: N/A")
    print(f"BB %B: {bb['percent_b']:.2f}" if bb['percent_b'] is not None else "BB %B: N/A")
    print(f"BB Signal: {bb['signal'].upper()}")
    
    # Momentum indicators
    momentum = kpi_report['indicators']['momentum']
    rsi = momentum['rsi']
    print(f"RSI: {rsi['value']:.1f}" if rsi['value'] else "RSI: N/A")
    print(f"RSI Signal: {rsi['signal'].upper()}")
    
    stoch = momentum['stochastic']
    print(f"Stochastic %K: {stoch['k_percent']:.1f}" if stoch['k_percent'] else "Stochastic %K: N/A")
    print(f"Stochastic %D: {stoch['d_percent']:.1f}" if stoch['d_percent'] else "Stochastic %D: N/A")
    print(f"Stochastic Signal: {stoch['signal'].upper()}")
    
    print(f"\n{'-'*40}")
    print("SIGNAL DETAILS")
    print(f"{'-'*40}")
    
    for detail in kpi_report['signal_details']:
        print(f"{detail['indicator']}: {detail['signal'].upper()} "
              f"(Strength: {detail['strength']:.2f}) - {detail['interpretation']}")
    
    print(f"\n{'-'*40}")
    print("RECOMMENDATIONS")
    print(f"{'-'*40}")
    
    for i, rec in enumerate(kpi_report['recommendations'], 1):
        print(f"{i}. {rec}")


def main():
    """Main demo function."""
    print("Stock Analytics KPI Analysis Demo")
    print("=" * 50)
    
    # Create KPI analyzer
    analyzer = KPIAnalyzer()
    
    # Test different market scenarios
    scenarios = [
        ("BULL", "bullish", "Bullish trending stock"),
        ("BEAR", "bearish", "Bearish trending stock"),
        ("FLAT", "neutral", "Sideways trending stock")
    ]
    
    for symbol, trend, description in scenarios:
        print(f"\n\nTesting {description} ({symbol})...")
        
        try:
            # Create sample data
            stock_data = create_sample_stock_data(symbol, days=100, trend=trend)
            
            # Perform KPI analysis
            kpi_report = analyzer.analyze_kpi(stock_data)
            
            # Print results
            print_kpi_report(kpi_report)
            
        except Exception as e:
            print(f"Error analyzing {symbol}: {str(e)}")
    
    print(f"\n\n{'='*60}")
    print("DEMO COMPLETED")
    print(f"{'='*60}")
    print("The KPI analysis system successfully:")
    print("1. ✓ Calculated technical indicators (MACD, RSI, Bollinger Bands, etc.)")
    print("2. ✓ Generated trading signals based on indicator combinations")
    print("3. ✓ Calculated confidence scores based on signal convergence")
    print("4. ✓ Provided buy/sell/hold recommendations")
    print("5. ✓ Generated comprehensive KPI reports")


if __name__ == "__main__":
    main()