#!/usr/bin/env python3
"""
Demo script for technical indicator calculations.
This script demonstrates the technical indicator engine functionality.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from stock_analytics_app.services.technical_indicators import TechnicalIndicatorEngine
from stock_analytics_app.models.stock_data import StockData, StockDataPoint, StockMetadata
from datetime import datetime, timedelta
import numpy as np


def create_sample_data(symbol: str = "DEMO", days: int = 100) -> StockData:
    """Create sample stock data for demonstration."""
    print(f"Creating {days} days of sample data for {symbol}...")
    
    base_date = datetime(2023, 1, 1)
    data_points = []
    base_price = 100.0
    
    # Create realistic stock data with trend and volatility
    for i in range(days):
        date = base_date + timedelta(days=i)
        
        # Add some trend and randomness
        trend = 0.02 if i > 50 else -0.01  # Trend changes mid-period
        price_change = np.random.normal(trend, 2)
        base_price += price_change
        
        # Ensure realistic OHLC relationships
        open_price = base_price
        high_price = open_price + abs(np.random.normal(0, 1.5))
        low_price = open_price - abs(np.random.normal(0, 1.5))
        close_price = open_price + np.random.normal(0, 1)
        
        # Ensure high >= max(open, close) and low <= min(open, close)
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
        company_name=f"{symbol} Demo Company",
        data=data_points,
        last_updated=datetime.utcnow(),
        source="demo",
        metadata=StockMetadata(
            currency="USD",
            exchange="DEMO",
            timezone="America/New_York"
        )
    )


def demonstrate_individual_indicators(engine: TechnicalIndicatorEngine, stock_data: StockData):
    """Demonstrate individual technical indicator calculations."""
    print("\n" + "="*60)
    print("INDIVIDUAL TECHNICAL INDICATORS DEMONSTRATION")
    print("="*60)
    
    # Prepare data
    df = engine.prepare_data(stock_data)
    print(f"Prepared DataFrame with {len(df)} data points")
    
    # SMA calculations
    print("\n📈 Simple Moving Averages (SMA):")
    for period in [20, 50]:
        sma = engine.calculate_sma(df, period)
        latest_sma = sma[-1] if not np.isnan(sma[-1]) else "N/A"
        print(f"  SMA({period}): {latest_sma}")
    
    # EMA calculations
    print("\n📊 Exponential Moving Averages (EMA):")
    for period in [12, 26]:
        ema = engine.calculate_ema(df, period)
        latest_ema = ema[-1] if not np.isnan(ema[-1]) else "N/A"
        print(f"  EMA({period}): {latest_ema}")
    
    # MACD
    print("\n🔄 MACD (Moving Average Convergence Divergence):")
    macd_result = engine.calculate_macd(df)
    macd_line = macd_result['macd_line'][-1] if not np.isnan(macd_result['macd_line'][-1]) else "N/A"
    signal_line = macd_result['signal_line'][-1] if not np.isnan(macd_result['signal_line'][-1]) else "N/A"
    histogram = macd_result['histogram'][-1] if not np.isnan(macd_result['histogram'][-1]) else "N/A"
    
    print(f"  MACD Line: {macd_line}")
    print(f"  Signal Line: {signal_line}")
    print(f"  Histogram: {histogram}")
    
    # RSI
    print("\n⚡ RSI (Relative Strength Index):")
    rsi = engine.calculate_rsi(df)
    latest_rsi = rsi[-1] if not np.isnan(rsi[-1]) else "N/A"
    print(f"  RSI(14): {latest_rsi}")
    if isinstance(latest_rsi, (int, float)):
        if latest_rsi > 70:
            print("  📊 Signal: Potentially Overbought")
        elif latest_rsi < 30:
            print("  📊 Signal: Potentially Oversold")
        else:
            print("  📊 Signal: Neutral")
    
    # Bollinger Bands
    print("\n📏 Bollinger Bands:")
    bb_result = engine.calculate_bollinger_bands(df)
    upper = bb_result['upper_band'][-1] if not np.isnan(bb_result['upper_band'][-1]) else "N/A"
    middle = bb_result['middle_band'][-1] if not np.isnan(bb_result['middle_band'][-1]) else "N/A"
    lower = bb_result['lower_band'][-1] if not np.isnan(bb_result['lower_band'][-1]) else "N/A"
    
    print(f"  Upper Band: {upper}")
    print(f"  Middle Band (SMA): {middle}")
    print(f"  Lower Band: {lower}")
    
    # Stochastic
    print("\n🎯 Stochastic Oscillator:")
    stoch_result = engine.calculate_stochastic(df)
    k_percent = stoch_result['k_percent'][-1] if not np.isnan(stoch_result['k_percent'][-1]) else "N/A"
    d_percent = stoch_result['d_percent'][-1] if not np.isnan(stoch_result['d_percent'][-1]) else "N/A"
    
    print(f"  %K: {k_percent}")
    print(f"  %D: {d_percent}")
    
    # Williams %R
    print("\n📉 Williams %R:")
    williams_r = engine.calculate_williams_r(df)
    latest_williams = williams_r[-1] if not np.isnan(williams_r[-1]) else "N/A"
    print(f"  Williams %R(14): {latest_williams}")
    
    # CCI
    print("\n🌊 CCI (Commodity Channel Index):")
    cci = engine.calculate_cci(df)
    latest_cci = cci[-1] if not np.isnan(cci[-1]) else "N/A"
    print(f"  CCI(14): {latest_cci}")


def demonstrate_comprehensive_analysis(engine: TechnicalIndicatorEngine, stock_data: StockData):
    """Demonstrate comprehensive technical analysis."""
    print("\n" + "="*60)
    print("COMPREHENSIVE TECHNICAL ANALYSIS")
    print("="*60)
    
    # Calculate all indicators
    print("Calculating all technical indicators...")
    indicators = engine.calculate_all_indicators(stock_data)
    
    print(f"\n📊 Analysis Summary for {indicators['symbol']}:")
    print(f"  Company: {stock_data.company_name}")
    print(f"  Data Points: {indicators['data_points']}")
    print(f"  Calculation Date: {indicators['calculation_date']}")
    
    # Get latest values
    latest = engine.get_latest_values(indicators)
    
    print("\n🔍 Latest Technical Indicator Values:")
    
    # Trend indicators
    trend = latest['latest_values']['trend']
    print("\n  📈 Trend Indicators:")
    
    if 'sma' in trend:
        for sma_key, sma_value in trend['sma'].items():
            print(f"    {sma_key.upper()}: {sma_value:.2f}")
    
    if 'ema' in trend:
        for ema_key, ema_value in trend['ema'].items():
            print(f"    {ema_key.upper()}: {ema_value:.2f}")
    
    if 'macd' in trend:
        macd = trend['macd']
        print(f"    MACD Line: {macd['macd_line']:.4f}")
        print(f"    Signal Line: {macd['signal_line']:.4f}")
        print(f"    Histogram: {macd['histogram']:.4f}")
    
    if 'bollinger_bands' in trend:
        bb = trend['bollinger_bands']
        print(f"    BB Upper: {bb['upper_band']:.2f}")
        print(f"    BB Middle: {bb['middle_band']:.2f}")
        print(f"    BB Lower: {bb['lower_band']:.2f}")
    
    # Momentum indicators
    momentum = latest['latest_values']['momentum']
    print("\n  ⚡ Momentum Indicators:")
    
    if 'rsi' in momentum:
        rsi_value = momentum['rsi']
        print(f"    RSI: {rsi_value:.2f}")
        if rsi_value > 70:
            print("      🔴 Overbought condition")
        elif rsi_value < 30:
            print("      🟢 Oversold condition")
        else:
            print("      🟡 Neutral condition")
    
    if 'stochastic' in momentum:
        stoch = momentum['stochastic']
        print(f"    Stochastic %K: {stoch['k_percent']:.2f}")
        print(f"    Stochastic %D: {stoch['d_percent']:.2f}")
    
    if 'williams_r' in momentum:
        williams = momentum['williams_r']
        print(f"    Williams %R: {williams:.2f}")
    
    if 'cci' in momentum:
        cci_value = momentum['cci']
        print(f"    CCI: {cci_value:.2f}")


def demonstrate_custom_periods(engine: TechnicalIndicatorEngine, stock_data: StockData):
    """Demonstrate custom period configurations."""
    print("\n" + "="*60)
    print("CUSTOM PERIOD CONFIGURATION DEMONSTRATION")
    print("="*60)
    
    # Define custom periods
    custom_periods = {
        'sma_periods': [10, 30, 100],
        'ema_periods': [5, 21, 55],
        'rsi_period': 21,
        'macd_fast': 8,
        'macd_slow': 21,
        'macd_signal': 5,
        'bb_period': 15,
        'bb_std': 1.5,
        'stoch_k': 21,
        'stoch_d': 5
    }
    
    print("Using custom periods:")
    for key, value in custom_periods.items():
        print(f"  {key}: {value}")
    
    # Calculate with custom periods
    print("\nCalculating indicators with custom periods...")
    custom_indicators = engine.calculate_all_indicators(stock_data, custom_periods)
    custom_latest = engine.get_latest_values(custom_indicators)
    
    print("\n📊 Custom Period Results:")
    
    # Show custom SMA results
    custom_trend = custom_latest['latest_values']['trend']
    if 'sma' in custom_trend:
        print("\n  Custom SMA values:")
        for sma_key, sma_value in custom_trend['sma'].items():
            print(f"    {sma_key.upper()}: {sma_value:.2f}")
    
    # Show custom MACD results
    if 'macd' in custom_trend:
        macd = custom_trend['macd']
        print(f"\n  Custom MACD (8,21,5):")
        print(f"    MACD Line: {macd['macd_line']:.4f}")
        print(f"    Signal Line: {macd['signal_line']:.4f}")
        print(f"    Histogram: {macd['histogram']:.4f}")


def main():
    """Main demonstration function."""
    print("🚀 Technical Indicator Engine Demonstration")
    print("=" * 60)
    
    # Create sample data
    stock_data = create_sample_data("DEMO", 100)
    
    # Initialize the engine
    engine = TechnicalIndicatorEngine()
    
    # Validate data sufficiency
    df = engine.prepare_data(stock_data)
    if not engine.validate_data_sufficiency(df, min_periods=50):
        print("❌ Insufficient data for technical analysis")
        return
    
    print("✅ Data validation passed")
    
    # Run demonstrations
    try:
        demonstrate_individual_indicators(engine, stock_data)
        demonstrate_comprehensive_analysis(engine, stock_data)
        demonstrate_custom_periods(engine, stock_data)
        
        print("\n" + "="*60)
        print("✅ DEMONSTRATION COMPLETED SUCCESSFULLY!")
        print("="*60)
        print("\nThe Technical Indicator Engine supports:")
        print("• Simple Moving Averages (SMA) with configurable periods")
        print("• Exponential Moving Averages (EMA) with configurable periods")
        print("• MACD (Moving Average Convergence Divergence)")
        print("• RSI (Relative Strength Index)")
        print("• Bollinger Bands with configurable periods and standard deviations")
        print("• Stochastic Oscillator")
        print("• Williams %R")
        print("• CCI (Commodity Channel Index)")
        print("• Comprehensive analysis with all indicators")
        print("• Custom period configurations")
        print("• Latest value extraction")
        print("• Data sufficiency validation")
        
    except Exception as e:
        print(f"❌ Error during demonstration: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()