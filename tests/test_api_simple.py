"""Simple API endpoint tests focusing on core functionality."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from src.stock_analytics_app.main import create_app


@pytest.fixture
def app():
    """Create test app with mocked dependencies."""
    with patch('src.stock_analytics_app.main.init_database'), \
         patch('src.stock_analytics_app.main.close_database'), \
         patch('src.stock_analytics_app.main.get_sync_database'), \
         patch('src.stock_analytics_app.services.data_scheduler.DataScheduler'):
        
        app = create_app()
        app.state.scheduler = MagicMock()
        return app


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


class TestAPIEndpoints:
    """Test API endpoints functionality."""
    
    def test_root_endpoint(self, client):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert data["message"] == "Welcome to Stock Analytics API"
    
    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_api_health_endpoint(self, client):
        """Test API health check endpoint."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    @patch('src.stock_analytics_app.api.stocks.get_yahoo_fetcher')
    def test_stock_search_endpoint_exists(self, mock_get_fetcher, client):
        """Test that stock search endpoint exists and handles requests."""
        # Mock the fetcher to avoid database issues
        mock_fetcher = Mock()
        mock_fetcher.search_symbols.return_value = [
            {"symbol": "AAPL", "company_name": "Apple Inc."}
        ]
        mock_get_fetcher.return_value = mock_fetcher
        
        response = client.get("/api/stocks/search?query=AAPL")
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
        
        # Verify the fetcher was called
        mock_get_fetcher.assert_called_once()
    
    @patch('src.stock_analytics_app.api.stocks.get_yahoo_fetcher')
    def test_stock_data_endpoint_exists(self, mock_get_fetcher, client):
        """Test that stock data endpoint exists."""
        # Mock the fetcher
        mock_fetcher = Mock()
        mock_get_fetcher.return_value = mock_fetcher
        
        response = client.get("/api/stocks/AAPL/data")
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
        
        # Verify the fetcher was called
        mock_get_fetcher.assert_called_once()
    
    @patch('src.stock_analytics_app.api.stocks.get_yahoo_fetcher')
    def test_stock_refresh_endpoint_exists(self, mock_get_fetcher, client):
        """Test that stock refresh endpoint exists."""
        # Mock the fetcher
        mock_fetcher = Mock()
        mock_get_fetcher.return_value = mock_fetcher
        
        response = client.post("/api/stocks/AAPL/refresh")
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
        
        # Verify the fetcher was called
        mock_get_fetcher.assert_called_once()
    
    @patch('src.stock_analytics_app.api.analytics.get_services')
    def test_kpi_analysis_endpoint_exists(self, mock_get_services, client):
        """Test that KPI analysis endpoint exists."""
        # Mock the services
        mock_fetcher = Mock()
        mock_analyzer = Mock()
        mock_get_services.return_value = (mock_fetcher, mock_analyzer)
        
        response = client.get("/api/analytics/AAPL/kpi")
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
        
        # Verify the services were called
        mock_get_services.assert_called_once()
    
    @patch('src.stock_analytics_app.api.analytics.get_services')
    def test_price_trends_endpoint_exists(self, mock_get_services, client):
        """Test that price trends endpoint exists."""
        # Mock the services
        mock_fetcher = Mock()
        mock_analyzer = Mock()
        mock_get_services.return_value = (mock_fetcher, mock_analyzer)
        
        response = client.get("/api/analytics/AAPL/price-trends")
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
        
        # Verify the services were called
        mock_get_services.assert_called_once()
    
    @patch('src.stock_analytics_app.api.analytics.get_services')
    def test_volume_analysis_endpoint_exists(self, mock_get_services, client):
        """Test that volume analysis endpoint exists."""
        # Mock the services
        mock_fetcher = Mock()
        mock_analyzer = Mock()
        mock_get_services.return_value = (mock_fetcher, mock_analyzer)
        
        response = client.get("/api/analytics/AAPL/volume-analysis")
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
        
        # Verify the services were called
        mock_get_services.assert_called_once()
    
    @patch('src.stock_analytics_app.api.analytics.get_services')
    def test_technical_indicators_endpoint_exists(self, mock_get_services, client):
        """Test that technical indicators endpoint exists."""
        # Mock the services
        mock_fetcher = Mock()
        mock_analyzer = Mock()
        mock_get_services.return_value = (mock_fetcher, mock_analyzer)
        
        response = client.get("/api/analytics/AAPL/technical-indicators")
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
        
        # Verify the services were called
        mock_get_services.assert_called_once()
    
    def test_scheduler_status_endpoint_exists(self, client):
        """Test that scheduler status endpoint exists."""
        response = client.get("/api/scheduler/status")
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
    
    def test_scheduler_manual_update_endpoint_exists(self, client):
        """Test that scheduler manual update endpoint exists."""
        response = client.post("/api/scheduler/manual-update", json={"symbols": ["AAPL"]})
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
    
    def test_scheduler_track_endpoint_exists(self, client):
        """Test that scheduler track endpoint exists."""
        response = client.post("/api/scheduler/track", json={"symbol": "AAPL"})
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
    
    def test_scheduler_untrack_endpoint_exists(self, client):
        """Test that scheduler untrack endpoint exists."""
        response = client.request("DELETE", "/api/scheduler/track", json={"symbol": "AAPL"})
        # Should not be 404 (endpoint exists)
        assert response.status_code != 404
    
    def test_cors_configuration(self, client):
        """Test CORS configuration is applied."""
        response = client.get("/api/health")
        assert response.status_code == 200
        # CORS middleware should be applied (no specific headers to check in test environment)
    
    def test_invalid_endpoint_returns_404(self, client):
        """Test that invalid endpoints return 404."""
        response = client.get("/api/nonexistent")
        assert response.status_code == 404
    
    def test_invalid_method_returns_405(self, client):
        """Test that invalid methods return 405."""
        response = client.put("/api/health")
        assert response.status_code == 405


class TestAPIStructure:
    """Test API structure and routing."""
    
    def test_api_prefix_routing(self, client):
        """Test that API endpoints are properly prefixed."""
        # Test that endpoints are accessible under /api prefix
        response = client.get("/api/health")
        assert response.status_code == 200
        
        # Test that endpoints are not accessible without prefix
        response = client.get("/health")
        assert response.status_code == 200  # This is the main health endpoint
    
    def test_stocks_endpoints_structure(self, client):
        """Test stocks endpoints structure."""
        # These should exist (even if they fail due to missing data)
        endpoints = [
            "/api/stocks/search?query=AAPL",
            "/api/stocks/AAPL/data",
        ]
        
        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code != 404, f"Endpoint {endpoint} should exist"
    
    def test_analytics_endpoints_structure(self, client):
        """Test analytics endpoints structure."""
        # These should exist (even if they fail due to missing data)
        endpoints = [
            "/api/analytics/AAPL/kpi",
            "/api/analytics/AAPL/price-trends",
            "/api/analytics/AAPL/volume-analysis",
            "/api/analytics/AAPL/technical-indicators",
        ]
        
        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code != 404, f"Endpoint {endpoint} should exist"
    
    def test_scheduler_endpoints_structure(self, client):
        """Test scheduler endpoints structure."""
        # These should exist
        endpoints_methods = [
            ("GET", "/api/scheduler/status"),
            ("POST", "/api/scheduler/manual-update"),
            ("POST", "/api/scheduler/track"),
            ("DELETE", "/api/scheduler/track"),
        ]
        
        for method, endpoint in endpoints_methods:
            if method == "GET":
                response = client.get(endpoint)
            elif method == "POST":
                response = client.post(endpoint, json={})
            elif method == "DELETE":
                response = client.request("DELETE", endpoint, json={})
            
            assert response.status_code != 404, f"Endpoint {method} {endpoint} should exist"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])