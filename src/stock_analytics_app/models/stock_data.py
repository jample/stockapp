"""Stock data models for MongoDB storage."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Annotated
from pydantic import BaseModel, Field, field_validator, ConfigDict
from pydantic.functional_validators import BeforeValidator
from bson import ObjectId


def validate_object_id(v: Any) -> ObjectId:
    """Validate ObjectId."""
    if isinstance(v, ObjectId):
        return v
    if ObjectId.is_valid(v):
        return ObjectId(v)
    raise ValueError("Invalid ObjectId")


PyObjectId = Annotated[ObjectId, BeforeValidator(validate_object_id)]


class StockDataPoint(BaseModel):
    """Individual stock data point (OHLCV)."""

    date: datetime
    open: float = Field(..., gt=0, description="Opening price")
    high: float = Field(..., gt=0, description="Highest price")
    low: float = Field(..., gt=0, description="Lowest price")
    close: float = Field(..., gt=0, description="Closing price")
    volume: int = Field(..., ge=0, description="Trading volume")
    adjusted_close: float = Field(..., gt=0, description="Adjusted closing price")

    @field_validator("high")
    @classmethod
    def validate_high_price(cls, v, info):
        """Validate that high price is >= low, open, close."""
        if info.data:
            if "low" in info.data and v < info.data["low"]:
                raise ValueError("High price must be >= low price")
            if "open" in info.data and v < info.data["open"]:
                raise ValueError("High price must be >= open price")
            if "close" in info.data and v < info.data["close"]:
                raise ValueError("High price must be >= close price")
        return v

    @field_validator("low")
    @classmethod
    def validate_low_price(cls, v, info):
        """Validate that low price is <= open, close."""
        if info.data:
            if "open" in info.data and v > info.data["open"]:
                raise ValueError("Low price must be <= open price")
            if "close" in info.data and v > info.data["close"]:
                raise ValueError("Low price must be <= close price")
        return v


class DataQuality(BaseModel):
    """Data quality metrics."""

    completeness: float = Field(default=0.0, ge=0, le=100, description="Percentage of expected data points")
    last_validation: datetime = Field(default_factory=datetime.utcnow)
    anomalies_detected: List[str] = Field(default_factory=list)
    missing_dates: List[datetime] = Field(default_factory=list)
    outlier_count: int = Field(default=0, ge=0)


class StockMetadata(BaseModel):
    """Stock metadata information."""

    currency: Optional[str] = None
    exchange: Optional[str] = None
    timezone: Optional[str] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    market_cap: Optional[float] = None


class StockData(BaseModel):
    """Complete stock data model for MongoDB storage."""

    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    symbol: str = Field(..., min_length=1, max_length=10, description="Stock symbol")
    company_name: Optional[str] = None
    data: List[StockDataPoint] = Field(default_factory=list)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    source: str = Field(default="yahoo_finance", description="Data source")
    update_frequency: str = Field(default="daily", description="Update frequency")
    data_quality: DataQuality = Field(default_factory=DataQuality)
    metadata: StockMetadata = Field(default_factory=StockMetadata)

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v):
        """Validate stock symbol format."""
        return v.upper().strip()

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary for MongoDB storage."""
        return {
            "_id": self.id,
            "symbol": self.symbol,
            "company_name": self.company_name,
            "data": [point.dict() for point in self.data],
            "last_updated": self.last_updated,
            "source": self.source,
            "update_frequency": self.update_frequency,
            "data_quality": self.data_quality.model_dump(),
            "metadata": self.metadata.model_dump(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StockData":
        """Create model from MongoDB document."""
        if "data" in data:
            data["data"] = [StockDataPoint(**point) for point in data["data"]]
        if "data_quality" in data and isinstance(data["data_quality"], dict):
            data["data_quality"] = DataQuality(**data["data_quality"])
        if "metadata" in data and isinstance(data["metadata"], dict):
            data["metadata"] = StockMetadata(**data["metadata"])
        return cls(**data)


class DataUpdateLog(BaseModel):
    """Log entry for data update operations."""

    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    symbol: str
    update_type: str = Field(..., description="Type of update: daily, manual, backfill")
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = Field(..., description="Status: success, failed, partial")
    records_updated: int = Field(default=0, ge=0)
    data_source: str = Field(default="yahoo_finance")
    error_message: Optional[str] = None
    retry_count: int = Field(default=0, ge=0)

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary for MongoDB storage."""
        return {
            "_id": self.id,
            "symbol": self.symbol,
            "update_type": self.update_type,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "status": self.status,
            "records_updated": self.records_updated,
            "data_source": self.data_source,
            "error_message": self.error_message,
            "retry_count": self.retry_count,
        }