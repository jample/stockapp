"""Data validation functions for stock data quality checks."""

import logging
from datetime import datetime, timedelta
from typing import List, Tuple, Dict, Any, Optional
import pandas as pd
import numpy as np
from ..models.stock_data import StockDataPoint, DataQuality

logger = logging.getLogger(__name__)


class DataValidator:
    """Stock data validation and quality assessment."""

    def __init__(self, outlier_threshold: float = 3.0):
        """
        Initialize data validator.
        
        Args:
            outlier_threshold: Z-score threshold for outlier detection
        """
        self.outlier_threshold = outlier_threshold

    def validate_data_points(self, data_points: List[StockDataPoint]) -> DataQuality:
        """
        Validate a list of stock data points and return quality metrics.
        
        Args:
            data_points: List of stock data points to validate
            
        Returns:
            DataQuality object with validation results
        """
        if not data_points:
            return DataQuality(
                completeness=0.0,
                anomalies_detected=["No data points provided"],
                missing_dates=[],
                outlier_count=0
            )

        anomalies = []
        missing_dates = []
        outlier_count = 0

        # Convert to DataFrame for easier analysis
        df = self._to_dataframe(data_points)
        
        # Check for missing dates
        missing_dates = self._find_missing_dates(df)
        if missing_dates:
            anomalies.append(f"Missing {len(missing_dates)} trading days")

        # Check for price anomalies
        price_anomalies = self._validate_price_relationships(df)
        anomalies.extend(price_anomalies)

        # Check for outliers
        outliers = self._detect_outliers(df)
        outlier_count = len(outliers)
        if outliers:
            anomalies.append(f"Detected {outlier_count} price outliers")

        # Check for volume anomalies
        volume_anomalies = self._validate_volume_data(df)
        anomalies.extend(volume_anomalies)

        # Calculate completeness
        completeness = self._calculate_completeness(df, missing_dates)

        return DataQuality(
            completeness=completeness,
            last_validation=datetime.utcnow(),
            anomalies_detected=anomalies,
            missing_dates=missing_dates,
            outlier_count=outlier_count
        )

    def validate_single_point(self, data_point: StockDataPoint) -> List[str]:
        """
        Validate a single stock data point.
        
        Args:
            data_point: Stock data point to validate
            
        Returns:
            List of validation errors
        """
        errors = []

        # Basic price validation
        if data_point.high < data_point.low:
            errors.append("High price is less than low price")
        
        if data_point.high < data_point.open:
            errors.append("High price is less than open price")
            
        if data_point.high < data_point.close:
            errors.append("High price is less than close price")
            
        if data_point.low > data_point.open:
            errors.append("Low price is greater than open price")
            
        if data_point.low > data_point.close:
            errors.append("Low price is greater than close price")

        # Volume validation
        if data_point.volume < 0:
            errors.append("Volume cannot be negative")

        # Price reasonableness checks
        if any(price <= 0 for price in [data_point.open, data_point.high, 
                                       data_point.low, data_point.close, 
                                       data_point.adjusted_close]):
            errors.append("All prices must be positive")

        # Check for extreme price movements (>50% in a day)
        price_change = abs(data_point.close - data_point.open) / data_point.open
        if price_change > 0.5:
            errors.append(f"Extreme price movement detected: {price_change:.2%}")

        return errors

    def check_data_freshness(self, last_updated: datetime, 
                           max_age_hours: int = 24) -> bool:
        """
        Check if data is fresh enough.
        
        Args:
            last_updated: When data was last updated
            max_age_hours: Maximum age in hours before data is considered stale
            
        Returns:
            True if data is fresh, False otherwise
        """
        age = datetime.utcnow() - last_updated
        return age.total_seconds() / 3600 <= max_age_hours

    def _to_dataframe(self, data_points: List[StockDataPoint]) -> pd.DataFrame:
        """Convert stock data points to pandas DataFrame."""
        data = []
        for point in data_points:
            data.append({
                'date': point.date,
                'open': point.open,
                'high': point.high,
                'low': point.low,
                'close': point.close,
                'volume': point.volume,
                'adjusted_close': point.adjusted_close
            })
        
        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date').reset_index(drop=True)
        return df

    def _find_missing_dates(self, df: pd.DataFrame) -> List[datetime]:
        """Find missing trading days in the data."""
        if df.empty:
            return []

        # Create expected date range (weekdays only)
        start_date = df['date'].min()
        end_date = df['date'].max()
        
        expected_dates = pd.bdate_range(start=start_date, end=end_date)
        actual_dates = set(df['date'].dt.date)
        expected_dates_set = set(expected_dates.date)
        
        missing_dates = expected_dates_set - actual_dates
        return [datetime.combine(date, datetime.min.time()) for date in missing_dates]

    def _validate_price_relationships(self, df: pd.DataFrame) -> List[str]:
        """Validate price relationships within each day."""
        anomalies = []
        
        if df.empty:
            return anomalies

        # Check high >= low, open, close
        invalid_high = df[df['high'] < df[['low', 'open', 'close']].max(axis=1)]
        if not invalid_high.empty:
            anomalies.append(f"Invalid high prices on {len(invalid_high)} days")

        # Check low <= open, close
        invalid_low = df[df['low'] > df[['open', 'close']].min(axis=1)]
        if not invalid_low.empty:
            anomalies.append(f"Invalid low prices on {len(invalid_low)} days")

        return anomalies

    def _detect_outliers(self, df: pd.DataFrame) -> List[int]:
        """Detect price outliers using Z-score method."""
        if df.empty or len(df) < 3:
            return []

        outliers = []
        
        # Calculate daily returns
        df['return'] = df['close'].pct_change()
        
        # Remove NaN values
        returns = df['return'].dropna()
        
        if len(returns) < 3:
            return outliers

        # Calculate Z-scores
        z_scores = np.abs((returns - returns.mean()) / returns.std())
        
        # Find outliers
        outlier_indices = df[df['return'].notna()].index[z_scores > self.outlier_threshold].tolist()
        
        return outlier_indices

    def _validate_volume_data(self, df: pd.DataFrame) -> List[str]:
        """Validate volume data for anomalies."""
        anomalies = []
        
        if df.empty:
            return anomalies

        # Check for zero volume days
        zero_volume_days = len(df[df['volume'] == 0])
        if zero_volume_days > 0:
            anomalies.append(f"Found {zero_volume_days} days with zero volume")

        # Check for extremely high volume (>10x average)
        if len(df) > 1:
            avg_volume = df['volume'].mean()
            high_volume_days = len(df[df['volume'] > 10 * avg_volume])
            if high_volume_days > 0:
                anomalies.append(f"Found {high_volume_days} days with extremely high volume")

        return anomalies

    def _calculate_completeness(self, df: pd.DataFrame, 
                              missing_dates: List[datetime]) -> float:
        """Calculate data completeness percentage."""
        if df.empty:
            return 0.0

        start_date = df['date'].min()
        end_date = df['date'].max()
        
        # Calculate expected trading days (weekdays only)
        expected_days = len(pd.bdate_range(start=start_date, end=end_date))
        actual_days = len(df)
        
        if expected_days == 0:
            return 100.0
            
        completeness = (actual_days / expected_days) * 100
        return min(completeness, 100.0)

    def get_data_summary(self, data_points: List[StockDataPoint]) -> Dict[str, Any]:
        """Get summary statistics for stock data."""
        if not data_points:
            return {"error": "No data points provided"}

        df = self._to_dataframe(data_points)
        
        return {
            "total_records": len(df),
            "date_range": {
                "start": df['date'].min().isoformat() if not df.empty else None,
                "end": df['date'].max().isoformat() if not df.empty else None
            },
            "price_stats": {
                "min_close": float(df['close'].min()) if not df.empty else None,
                "max_close": float(df['close'].max()) if not df.empty else None,
                "avg_close": float(df['close'].mean()) if not df.empty else None,
                "latest_close": float(df['close'].iloc[-1]) if not df.empty else None
            },
            "volume_stats": {
                "min_volume": int(df['volume'].min()) if not df.empty else None,
                "max_volume": int(df['volume'].max()) if not df.empty else None,
                "avg_volume": int(df['volume'].mean()) if not df.empty else None
            }
        }