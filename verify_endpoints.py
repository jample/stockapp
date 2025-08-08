#!/usr/bin/env python3
"""Script to verify API endpoints are properly configured."""

from src.stock_analytics_app.main import app

def verify_endpoints():
    """Verify that all required endpoints are configured."""
    
    # Get all routes from the FastAPI app
    routes = []
    for route in app.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            for method in route.methods:
                if method != 'HEAD':  # Skip HEAD methods
                    routes.append(f"{method} {route.path}")
    
    # Expected endpoints based on task requirements
    expected_endpoints = [
        # Health endpoints
        "GET /",
        "GET /health",
        "GET /api/health",
        
        # Stock endpoints
        "GET /api/stocks/search",
        "GET /api/stocks/{symbol}/data",
        "POST /api/stocks/{symbol}/refresh",
        
        # Analytics endpoints
        "GET /api/analytics/{symbol}/kpi",
        "GET /api/analytics/{symbol}/price-trends",
        "GET /api/analytics/{symbol}/volume-analysis", 
        "GET /api/analytics/{symbol}/technical-indicators",
        
        # Scheduler endpoints
        "GET /api/scheduler/status",
        "POST /api/scheduler/manual-update",
        "POST /api/scheduler/track",
        "DELETE /api/scheduler/track",
    ]
    
    print("=== Configured Routes ===")
    for route in sorted(routes):
        print(f"✓ {route}")
    
    print(f"\n=== Verification Results ===")
    print(f"Total routes configured: {len(routes)}")
    
    # Check if all expected endpoints are present
    missing_endpoints = []
    for expected in expected_endpoints:
        found = False
        for route in routes:
            # Handle path parameters in comparison
            if expected.replace("{symbol}", "{symbol}") in route or \
               expected.replace("{symbol}", "symbol") in route:
                found = True
                break
        
        if found:
            print(f"✓ {expected}")
        else:
            print(f"✗ {expected}")
            missing_endpoints.append(expected)
    
    if missing_endpoints:
        print(f"\n❌ Missing {len(missing_endpoints)} endpoints:")
        for endpoint in missing_endpoints:
            print(f"   - {endpoint}")
        return False
    else:
        print(f"\n✅ All {len(expected_endpoints)} required endpoints are configured!")
        return True

if __name__ == "__main__":
    success = verify_endpoints()
    exit(0 if success else 1)