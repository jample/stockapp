#!/usr/bin/env python3
"""Comprehensive test for the realtime stock quotes functionality."""

import requests
import json
import time
from datetime import datetime


def test_api_endpoint():
    """Test the API endpoint with various scenarios."""
    base_url = "http://localhost:8000"
    endpoint = "/api/stocks/realtime"
    
    print("🧪 Testing API Endpoint")
    print("=" * 50)
    
    # Test 1: Valid symbols
    print("\n1. Testing valid symbols...")
    try:
        response = requests.get(f"{base_url}{endpoint}?symbols=AAPL,GOOGL,MSFT", timeout=30)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ SUCCESS: {data['successful_fetches']}/{data['total_symbols']} symbols fetched")
            print(f"   ⏱️  Duration: {data['fetch_duration_seconds']}s")
            
            # Show sample data
            if data['data']:
                sample = data['data'][0]
                if 'error' not in sample:
                    print(f"   📊 Sample: {sample['symbol']} @ ${sample['current_price']:.2f}")
                else:
                    print(f"   ❌ Sample Error: {sample['symbol']} - {sample['error']}")
        else:
            print(f"   ❌ FAILED: Status {response.status_code}")
    except Exception as e:
        print(f"   ❌ ERROR: {str(e)}")
    
    # Test 2: Single symbol
    print("\n2. Testing single symbol...")
    try:
        response = requests.get(f"{base_url}{endpoint}?symbols=TSLA", timeout=30)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ SUCCESS: {data['successful_fetches']}/{data['total_symbols']} symbols fetched")
        else:
            print(f"   ❌ FAILED: Status {response.status_code}")
    except Exception as e:
        print(f"   ❌ ERROR: {str(e)}")
    
    # Test 3: Invalid symbols
    print("\n3. Testing invalid symbols...")
    try:
        response = requests.get(f"{base_url}{endpoint}?symbols=INVALID,FAKE123", timeout=30)
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ SUCCESS: {data['successful_fetches']}/{data['total_symbols']} symbols processed")
            # Check if errors are properly handled
            errors = [item for item in data['data'] if 'error' in item]
            print(f"   ⚠️  Errors handled: {len(errors)} symbols with errors")
        else:
            print(f"   ❌ FAILED: Status {response.status_code}")
    except Exception as e:
        print(f"   ❌ ERROR: {str(e)}")
    
    # Test 4: Empty symbols (should fail)
    print("\n4. Testing empty symbols...")
    try:
        response = requests.get(f"{base_url}{endpoint}?symbols=", timeout=30)
        if response.status_code == 400:
            print("   ✅ SUCCESS: Properly rejected empty symbols")
        else:
            print(f"   ❌ FAILED: Expected 400, got {response.status_code}")
    except Exception as e:
        print(f"   ❌ ERROR: {str(e)}")


def test_performance():
    """Test performance with multiple symbols."""
    base_url = "http://localhost:8000"
    endpoint = "/api/stocks/realtime"
    
    print("\n🚀 Performance Testing")
    print("=" * 50)
    
    test_cases = [
        ("Small batch", "AAPL,GOOGL,MSFT"),
        ("Medium batch", "AAPL,GOOGL,MSFT,TSLA,AMZN,META,NVDA,NFLX"),
        ("Large batch", "AAPL,GOOGL,MSFT,TSLA,AMZN,META,NVDA,NFLX,ORCL,CRM,ADBE,INTC,AMD,QCOM,TXN")
    ]
    
    for test_name, symbols in test_cases:
        print(f"\n{test_name} ({len(symbols.split(','))} symbols):")
        try:
            start_time = time.time()
            response = requests.get(f"{base_url}{endpoint}?symbols={symbols}", timeout=60)
            end_time = time.time()
            
            if response.status_code == 200:
                data = response.json()
                total_time = end_time - start_time
                api_time = data['fetch_duration_seconds']
                
                print(f"   ✅ SUCCESS")
                print(f"   📊 Results: {data['successful_fetches']}/{data['total_symbols']} successful")
                print(f"   ⏱️  Total time: {total_time:.2f}s")
                print(f"   ⏱️  API time: {api_time:.2f}s")
                print(f"   📈 Rate: {data['total_symbols']/api_time:.1f} symbols/second")
            else:
                print(f"   ❌ FAILED: Status {response.status_code}")
        except Exception as e:
            print(f"   ❌ ERROR: {str(e)}")


def test_data_quality():
    """Test the quality and completeness of returned data."""
    base_url = "http://localhost:8000"
    endpoint = "/api/stocks/realtime"
    
    print("\n🔍 Data Quality Testing")
    print("=" * 50)
    
    try:
        response = requests.get(f"{base_url}{endpoint}?symbols=AAPL,GOOGL,MSFT", timeout=30)
        if response.status_code == 200:
            data = response.json()
            
            print(f"Response structure validation:")
            required_fields = ['data', 'timestamp', 'total_symbols', 'successful_fetches', 'fetch_duration_seconds']
            for field in required_fields:
                if field in data:
                    print(f"   ✅ {field}: Present")
                else:
                    print(f"   ❌ {field}: Missing")
            
            print(f"\nQuote data validation:")
            if data['data']:
                sample_quote = data['data'][0]
                if 'error' not in sample_quote:
                    quote_fields = ['symbol', 'company_name', 'current_price', 'volume', 'market_cap']
                    for field in quote_fields:
                        if field in sample_quote and sample_quote[field] is not None:
                            print(f"   ✅ {field}: {sample_quote[field]}")
                        else:
                            print(f"   ⚠️  {field}: Missing or null")
                else:
                    print(f"   ❌ Sample quote has error: {sample_quote['error']}")
            else:
                print("   ❌ No quote data returned")
        else:
            print(f"   ❌ FAILED: Status {response.status_code}")
    except Exception as e:
        print(f"   ❌ ERROR: {str(e)}")


def main():
    """Run all tests."""
    print("🧪 Comprehensive Realtime Stock Quotes Test")
    print("=" * 60)
    print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Testing against: http://localhost:8000")
    
    # Check if backend is running
    try:
        response = requests.get("http://localhost:8000/docs", timeout=5)
        if response.status_code == 200:
            print("✅ Backend server is running")
        else:
            print("⚠️  Backend server responded but may have issues")
    except:
        print("❌ Backend server is not accessible")
        print("Please start the backend server with: ./scripts/app_manager.sh start backend")
        return 1
    
    # Run tests
    test_api_endpoint()
    test_performance()
    test_data_quality()
    
    print("\n" + "=" * 60)
    print("🎉 All tests completed!")
    print("\nTo test the frontend:")
    print("1. Make sure frontend is running: ./scripts/app_manager.sh start frontend")
    print("2. Visit: http://localhost:8080/realtime")
    print("3. Enter symbols like: AAPL,GOOGL,MSFT,TSLA")
    print("4. Click 'Refresh Now' or enable auto-refresh")
    
    return 0


if __name__ == "__main__":
    exit(main())