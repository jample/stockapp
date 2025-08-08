"""Pytest configuration and fixtures."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock

from src.stock_analytics_app.main import create_app
from src.stock_analytics_app.config import Settings


@pytest.fixture
def test_settings():
    """Test settings fixture."""
    return Settings(
        app_name="Test Stock Analytics App",
        debug=True,
        environment="test",
        mongodb_url="mongodb://localhost:27017",
        mongodb_database="test_stock_analytics",
        log_level="DEBUG",
    )


@pytest.fixture
def app(test_settings, monkeypatch):
    """FastAPI app fixture for testing."""
    # Mock the database initialization for tests
    import src.stock_analytics_app.database as db_module

    db_module.init_database = AsyncMock()
    db_module.close_database = AsyncMock()

    # Mock the settings to use test configuration
    monkeypatch.setattr("src.stock_analytics_app.config.settings", test_settings)
    monkeypatch.setattr("src.stock_analytics_app.main.settings", test_settings)

    return create_app()


@pytest.fixture
def client(app):
    """Test client fixture."""
    return TestClient(app)


@pytest.fixture
def mock_database():
    """Mock database fixture."""
    mock_db = MagicMock()
    return mock_db
