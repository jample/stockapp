#!/usr/bin/env python3
"""
Test script to verify MACD frontend integration.
"""

import requests
import json

def test_frontend_integration():
    """Test MACD frontend integration."""
    print("🧪 Testing MACD Frontend Integration")
    print("=" * 50)
    
    base_url = "http://localhost:3000"  # Frontend proxy
    
    tests = [
        {
            "name": "Frontend Health Check",
            "url": f"{base_url}/health",
            "expected_status": 200
        },
        {
            "name": "MACD API via Frontend Proxy",
            "url": f"{base_url}/api/macd/MSFT",
            "expected_status": 200
        },
        {
            "name": "MACD Signal via Frontend Proxy",
            "url": f"{base_url}/api/macd/MSFT/signal",
            "expected_status": 200
        },
        {
            "name": "MACD List via Frontend Proxy",
            "url": f"{base_url}/api/macd/",
            "expected_status": 200
        }
    ]
    
    results = []
    
    for test in tests:
        try:
            print(f"\n🔍 Testing: {test['name']}")
            response = requests.get(test['url'], timeout=10)
            
            if response.status_code == test['expected_status']:
                print(f"   ✅ Status: {response.status_code}")
                
                # Try to parse JSON if possible
                try:
                    data = response.json()
                    if 'symbol' in data:
                        print(f"   📊 Symbol: {data['symbol']}")
                    if 'signal_type' in data:
                        print(f"   🚦 Signal: {data['signal_type']}")
                    if isinstance(data, list):
                        print(f"   📋 Items: {len(data)}")
                except:
                    print(f"   📄 Response: {response.text[:100]}...")
                
                results.append({"test": test['name'], "status": "PASS"})
            else:
                print(f"   ❌ Status: {response.status_code} (expected {test['expected_status']})")
                results.append({"test": test['name'], "status": "FAIL"})
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Error: {str(e)}")
            results.append({"test": test['name'], "status": "ERROR"})
    
    # Summary
    print(f"\n📋 Test Summary:")
    print("=" * 50)
    
    passed = sum(1 for r in results if r['status'] == 'PASS')
    total = len(results)
    
    for result in results:
        status_icon = "✅" if result['status'] == 'PASS' else "❌"
        print(f"   {status_icon} {result['test']}: {result['status']}")
    
    print(f"\n🎯 Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! MACD frontend integration is working correctly.")
        return True
    else:
        print("⚠️  Some tests failed. Check the frontend and backend services.")
        return False

if __name__ == "__main__":
    test_frontend_integration()