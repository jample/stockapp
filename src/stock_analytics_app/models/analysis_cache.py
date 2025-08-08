"""Analysis cache models for MongoDB storage."""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Annotated
from pydantic import BaseModel, Field, ConfigDict, field_validator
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


class AnalysisCache(BaseModel):
    """Analysis cache model for MongoDB storage with TTL support."""
    
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    symbol: str = Field(..., min_length=1, max_length=10, description="Stock symbol")
    analysis_type: str = Field(..., description="Type of analysis: price-trends, volume-analysis, technical-indicators, kpi")
    period: str = Field(..., description="Time period: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max")
    data: Dict[str, Any] = Field(..., description="Cached analysis data")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(..., description="Expiration timestamp for TTL index")
    cache_key: str = Field(..., description="Unique cache key for quick lookups")
    data_size: int = Field(default=0, ge=0, description="Size of cached data in bytes")
    hit_count: int = Field(default=0, ge=0, description="Number of times this cache entry was accessed")
    last_accessed: datetime = Field(default_factory=datetime.utcnow)

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )

    def __init__(self, **data):
        # Set default expiration if not provided
        if "expires_at" not in data:
            data["expires_at"] = datetime.utcnow() + timedelta(hours=24)
        
        # Generate cache key if not provided
        if "cache_key" not in data:
            data["cache_key"] = self._generate_cache_key(
                data.get("symbol", ""), 
                data.get("analysis_type", ""), 
                data.get("period", "")
            )
        
        super().__init__(**data)

    @staticmethod
    def _generate_cache_key(symbol: str, analysis_type: str, period: str) -> str:
        """Generate a unique cache key."""
        return f"{symbol.upper()}:{analysis_type}:{period}"

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v):
        """Validate and normalize stock symbol."""
        return v.upper().strip()

    @field_validator("analysis_type")
    @classmethod
    def validate_analysis_type(cls, v):
        """Validate analysis type."""
        valid_types = [
            "price-trends", "volume-analysis", "technical-indicators", 
            "kpi", "kpi-report", "comparison"
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid analysis type. Must be one of: {valid_types}")
        return v

    @field_validator("period")
    @classmethod
    def validate_period(cls, v):
        """Validate time period."""
        valid_periods = ["1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"]
        if v not in valid_periods:
            raise ValueError(f"Invalid period. Must be one of: {valid_periods}")
        return v

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary for MongoDB storage."""
        return {
            "_id": self.id,
            "symbol": self.symbol,
            "analysis_type": self.analysis_type,
            "period": self.period,
            "data": self.data,
            "generated_at": self.generated_at,
            "expires_at": self.expires_at,
            "cache_key": self.cache_key,
            "data_size": self.data_size,
            "hit_count": self.hit_count,
            "last_accessed": self.last_accessed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnalysisCache":
        """Create model from MongoDB document."""
        return cls(**data)

    def is_expired(self) -> bool:
        """Check if the cache entry is expired."""
        return datetime.utcnow() > self.expires_at

    def extend_expiration(self, hours: int = 24) -> None:
        """Extend the expiration time."""
        self.expires_at = datetime.utcnow() + timedelta(hours=hours)

    def increment_hit_count(self) -> None:
        """Increment hit count and update last accessed time."""
        self.hit_count += 1
        self.last_accessed = datetime.utcnow()

    @classmethod
    def create_cache_entry(
        cls,
        symbol: str,
        analysis_type: str,
        period: str,
        data: Dict[str, Any],
        expiry_hours: int = 24
    ) -> "AnalysisCache":
        """Create a new cache entry with proper defaults."""
        expires_at = datetime.utcnow() + timedelta(hours=expiry_hours)
        cache_key = cls._generate_cache_key(symbol, analysis_type, period)
        
        # Estimate data size (rough approximation)
        data_size = len(str(data).encode('utf-8'))
        
        return cls(
            symbol=symbol,
            analysis_type=analysis_type,
            period=period,
            data=data,
            expires_at=expires_at,
            cache_key=cache_key,
            data_size=data_size
        )