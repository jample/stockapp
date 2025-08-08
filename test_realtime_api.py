#!/usr/bin/env python3
"""Test script for the realtime stock quotes API endpoint."""

import requests
import json
import sys
from datetime import datetime


def test_realtime_api():
    """Test the realtime API endpoint."""
    base_url = "http://localhost:8000"
    endpoint = "/api/stocks/realtime"
    
    # Test cases
    test_cases = [
        {
            "name": "Valid symbols",
            "symbols": "AAPL,GOOGL,MSFT,TSLA",
            "expected_status": 200
        },
        {
            "name": "Single symbol",
            "symbols": "AAPL",
            "expected_status": 200
        },
        {
            "name": "Mixed valid/invalid symbols",
            "symbols": "AAPL,INVALID,GOOGL,FAKE123",
            "expected_status": 200
        },
        {
            "name": "Empty symbols",
            "symbols": "",
            "expected_status": 400
        },
        {
            "name": "Only commas",
            "symbols": ",,,",
            "expected_status": 400
        }
    ]
    
    print(f"{'='*60}")
    print(f" Testing Realtime Stock Quotes API")
    print(f"{'='*60}")
    print(f"Base URL: {base_url}")
    print(f"Endpoint: {endpoint}")
    print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    all_passed = True
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🧪 Test {i}: {test_case['name']}")
        print(f"   Symbols: '{test_case['symbols']}'")
        
        try:
            # Make API request
            url = f"{base_url}{endpoint}"
            params = {"symbols": test_case["symbols"]}
            
            print(f"   Request: GET {url}?symbols={test_case['symbols']}")
            
            response = requests.get(url, params=params, timeout=30)
            
            print(f"   Status Code: {response.status_code}")
            
            # Check status code
            if response.status_code != test_case["expected_status"]:
                print(f"   ❌ FAILED: Expected {test_case['expected_status']}, got {response.status_code}")
                all_passed = False
                continue
            
            # Parse response
            if response.status_code == 200:
                data = response.json()
                
                print(f"   ✅ SUCCESS")
                print(f"   Total Symbols: {data.get('total_symbols', 'N/A')}")
                print(f"   Successful Fetches: {data.get('successful_fetches', 'N/A')}")
                print(f"   Fetch Duration: {data.get('fetch_duration_seconds', 'N/A')}s")
                
                # Show sample data
                if data.get('data') and len(data['data']) > 0:
                    sample = data['data'][0]
                    symbol = sample.get('symbol', 'N/A')
                    if 'error' not in sample:
                        price = sample.get('current_price', 'N/A')
                        print(f"   Sample: {symbol} @ ${price}")
                    else:
                        print(f"   Sample Error: {symbol} - {sample.get('error', 'Unknown')}")
            else:
                error_data = response.json()
                print(f"   ✅ SUCCESS (Expected Error)")
                print(f"   Error: {error_data.get('detail', {}).get('error', {}).get('message', 'Unknown')}")
                
        except requests.exceptions.ConnectionError:
            print(f"   ❌ CONNECTION ERROR: Could not connect to {base_url}")
            print(f"   Make sure the backend server is running on port 8000")
            all_passed = False
        except requests.exceptions.Timeout:
            print(f"   ❌ TIMEOUT: Request took longer than 30 seconds")
            all_passed = False
        except Exception as e:
            print(f"   ❌ ERROR: {str(e)}")
            all_passed = False
    
    print(f"\n{'='*60}")
    if all_passed:
        print("🎉 All tests passed!")
        return 0
    else:
        print("❌ Some tests failed!")
        return 1


def test_direct_service():
    """Test the realtime service directly (without API)."""
    print(f"\n{'='*60}")
    print(f" Testing Realtime Service Directly")
    print(f"{'='*60}")
    
    try:
        from src.stock_analytics_app.services.realtime_stock_service import RealtimeStockService
        
        service = RealtimeStockService(max_workers=5, timeout=15)
        symbols = ["AAPL", "GOOGL", "MSFT"]
        
        print(f"Testing symbols: {symbols}")
        
        result = service.get_realtime_quotes(symbols)
        
        print(f"✅ Direct service test successful")
        print(f"   Total: {result['total_symbols']}")
        print(f"   Successful: {result['successful_fetches']}")
        print(f"   Duration: {result['fetch_duration_seconds']}s")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Service error: {str(e)}")
        return False


if __name__ == "__main__":
    print("Starting realtime API tests...")
    
    # Test direct service first
    service_ok = test_direct_service()
    
    if service_ok:
        # Test API endpoint
        exit_code = test_realtime_api()
    else:
        print("❌ Direct service test failed, skipping API test")
        exit_code = 1
    
    sys.exit(exit_code)