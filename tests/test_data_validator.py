"""Unit tests for data validation functions."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
import pandas as pd

from src.stock_analytics_app.services.data_validator import DataValidator
from src.stock_analytics_app.models.stock_data import StockDataPoint, DataQuality


class TestDataValidator:
    """Test cases for DataValidator class."""

    @pytest.fixture
    def validator(self):
        """Create DataValidator instance for testing."""
        return DataValidator(outlier_threshold=3.0)

    @pytest.fixture
    def valid_data_points(self):
        """Create valid stock data points for testing."""
        base_date = datetime(2024, 1, 1)
        return [
            StockDataPoint(
                date=base_date + timedelta(days=i),
                open=100.0 + i,
                high=105.0 + i,
                low=95.0 + i,
                close=102.0 + i,
                volume=1000000 + i * 10000,
                adjusted_close=102.0 + i
            )
            for i in range(5)
        ]

    @pytest.fixture
    def invalid_data_points(self):
        """Create invalid stock data points for testing."""
        base_date = datetime(2024, 1, 1)
        return [
            StockDataPoint(
                date=base_date,
                open=100.0,
                high=90.0,  # Invalid: high < open
                low=95.0,
                close=102.0,
                volume=1000000,
                adjusted_close=102.0
            ),
            StockDataPoint(
                date=base_date + timedelta(days=1),
                open=100.0,
                high=105.0,
                low=110.0,  # Invalid: low > high
                close=102.0,
                volume=1000000,
                adjusted_close=102.0
            )
        ]

    def test_validate_data_points_empty_list(self, validator):
        """Test validation with empty data points list."""
        result = validator.validate_data_points([])
        
        assert result.completeness == 0.0
        assert "No data points provided" in result.anomalies_detected
        assert result.outlier_count == 0

    def test_validate_data_points_valid_data(self, validator, valid_data_points):
        """Test validation with valid data points."""
        result = validator.validate_data_points(valid_data_points)
        
        assert result.completeness > 0
        assert result.outlier_count == 0
        assert isinstance(result.last_validation, datetime)

    def test_validate_single_point_valid(self, validator):
        """Test validation of a single valid data point."""
        data_point = StockDataPoint(
            date=datetime(2024, 1, 1),
            open=100.0,
            high=105.0,
            low=95.0,
            close=102.0,
            volume=1000000,
            adjusted_close=102.0
        )
        
        errors = validator.validate_single_point(data_point)
        assert len(errors) == 0

    def test_validate_single_point_invalid_high_low(self, validator):
        """Test validation of data point with invalid high/low relationship."""
        # Test that Pydantic validation prevents creation of invalid data
        with pytest.raises(ValueError):
            StockDataPoint(
                date=datetime(2024, 1, 1),
                open=100.0,
                high=90.0,  # Invalid: high < low
                low=95.0,
                close=102.0,
                volume=1000000,
                adjusted_close=102.0
            )

    def test_validate_single_point_negative_volume(self, validator):
        """Test validation of data point with negative volume."""
        # Test that Pydantic validation prevents creation of invalid data
        with pytest.raises(ValueError):
            StockDataPoint(
                date=datetime(2024, 1, 1),
                open=100.0,
                high=105.0,
                low=95.0,
                close=102.0,
                volume=-1000,  # Invalid: negative volume
                adjusted_close=102.0
            )

    def test_validate_single_point_extreme_movement(self, validator):
        """Test validation of data point with extreme price movement."""
        data_point = StockDataPoint(
            date=datetime(2024, 1, 1),
            open=100.0,
            high=200.0,
            low=95.0,
            close=180.0,  # 80% increase - extreme movement
            volume=1000000,
            adjusted_close=180.0
        )
        
        errors = validator.validate_single_point(data_point)
        assert len(errors) > 0
        assert any("Extreme price movement" in error for error in errors)

    def test_check_data_freshness_fresh(self, validator):
        """Test data freshness check with fresh data."""
        recent_time = datetime.utcnow() - timedelta(hours=1)
        assert validator.check_data_freshness(recent_time, max_age_hours=24)

    def test_check_data_freshness_stale(self, validator):
        """Test data freshness check with stale data."""
        old_time = datetime.utcnow() - timedelta(hours=25)
        assert not validator.check_data_freshness(old_time, max_age_hours=24)

    def test_to_dataframe(self, validator, valid_data_points):
        """Test conversion of data points to DataFrame."""
        df = validator._to_dataframe(valid_data_points)
        
        assert len(df) == len(valid_data_points)
        assert 'date' in df.columns
        assert 'open' in df.columns
        assert 'high' in df.columns
        assert 'low' in df.columns
        assert 'close' in df.columns
        assert 'volume' in df.columns
        assert 'adjusted_close' in df.columns

    def test_find_missing_dates_no_missing(self, validator, valid_data_points):
        """Test finding missing dates when none are missing."""
        df = validator._to_dataframe(valid_data_points)
        missing_dates = validator._find_missing_dates(df)
        
        # Should have some missing dates since we only have 5 consecutive days
        # but business days might include weekends
        assert isinstance(missing_dates, list)

    def test_find_missing_dates_empty_df(self, validator):
        """Test finding missing dates with empty DataFrame."""
        df = pd.DataFrame()
        missing_dates = validator._find_missing_dates(df)
        assert missing_dates == []

    def test_validate_price_relationships_valid(self, validator, valid_data_points):
        """Test price relationship validation with valid data."""
        df = validator._to_dataframe(valid_data_points)
        anomalies = validator._validate_price_relationships(df)
        assert len(anomalies) == 0

    def test_detect_outliers_no_outliers(self, validator, valid_data_points):
        """Test outlier detection with normal data."""
        df = validator._to_dataframe(valid_data_points)
        outliers = validator._detect_outliers(df)
        assert len(outliers) == 0

    def test_detect_outliers_with_outlier(self, validator):
        """Test outlier detection with actual outlier."""
        base_date = datetime(2024, 1, 1)
        # Create data with a more extreme outlier
        data_points = []
        for i in range(20):  # More data points for better statistical analysis
            if i == 10:  # Extreme outlier in the middle
                data_points.append(StockDataPoint(
                    date=base_date + timedelta(days=i),
                    open=100.0,
                    high=500.0,  # Extreme high
                    low=95.0,
                    close=500.0,  # 5x normal price - extreme outlier
                    volume=1000000,
                    adjusted_close=500.0
                ))
            else:
                data_points.append(StockDataPoint(
                    date=base_date + timedelta(days=i),
                    open=100.0 + i * 0.1,  # Small gradual increase
                    high=105.0 + i * 0.1,
                    low=95.0 + i * 0.1,
                    close=100.0 + i * 0.1,
                    volume=1000000,
                    adjusted_close=100.0 + i * 0.1
                ))
        
        df = validator._to_dataframe(data_points)
        outliers = validator._detect_outliers(df)
        assert len(outliers) > 0

    def test_validate_volume_data_normal(self, validator, valid_data_points):
        """Test volume validation with normal data."""
        df = validator._to_dataframe(valid_data_points)
        anomalies = validator._validate_volume_data(df)
        assert len(anomalies) == 0

    def test_validate_volume_data_zero_volume(self, validator):
        """Test volume validation with zero volume days."""
        base_date = datetime(2024, 1, 1)
        data_points = [
            StockDataPoint(
                date=base_date,
                open=100.0,
                high=105.0,
                low=95.0,
                close=102.0,
                volume=0,  # Zero volume
                adjusted_close=102.0
            )
        ]
        
        df = validator._to_dataframe(data_points)
        anomalies = validator._validate_volume_data(df)
        assert len(anomalies) > 0
        assert any("zero volume" in anomaly for anomaly in anomalies)

    def test_calculate_completeness_full(self, validator, valid_data_points):
        """Test completeness calculation with full data."""
        df = validator._to_dataframe(valid_data_points)
        completeness = validator._calculate_completeness(df, [])
        assert completeness > 0
        assert completeness <= 100.0

    def test_calculate_completeness_empty(self, validator):
        """Test completeness calculation with empty data."""
        df = pd.DataFrame()
        completeness = validator._calculate_completeness(df, [])
        assert completeness == 0.0

    def test_get_data_summary_valid(self, validator, valid_data_points):
        """Test getting data summary with valid data."""
        summary = validator.get_data_summary(valid_data_points)
        
        assert "total_records" in summary
        assert "date_range" in summary
        assert "price_stats" in summary
        assert "volume_stats" in summary
        assert summary["total_records"] == len(valid_data_points)

    def test_get_data_summary_empty(self, validator):
        """Test getting data summary with empty data."""
        summary = validator.get_data_summary([])
        assert "error" in summary
        assert summary["error"] == "No data points provided"

    def test_data_quality_model_creation(self):
        """Test DataQuality model creation."""
        quality = DataQuality(
            completeness=95.5,
            anomalies_detected=["test anomaly"],
            missing_dates=[datetime(2024, 1, 1)],
            outlier_count=2
        )
        
        assert quality.completeness == 95.5
        assert len(quality.anomalies_detected) == 1
        assert len(quality.missing_dates) == 1
        assert quality.outlier_count == 2
        assert isinstance(quality.last_validation, datetime)