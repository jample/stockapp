"""MACD data models for MongoDB storage."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Annotated
from pydantic import BaseModel, Field, ConfigDict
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


class MACDDataPoint(BaseModel):
    """Individual MACD data point."""
    
    date: datetime
    close_price: float = Field(..., gt=0, description="Closing price")
    ema_12: Optional[float] = Field(None, description="12-day EMA")
    ema_26: Optional[float] = Field(None, description="26-day EMA")
    diff: Optional[float] = Field(None, description="DIFF (MACD Line) = EMA(12) - EMA(26)")
    dea: Optional[float] = Field(None, description="DEA (Signal Line) = EMA(9) of DIFF")
    macd: Optional[float] = Field(None, description="MACD (Histogram) = DIFF - DEA")


class MACDParameters(BaseModel):
    """MACD calculation parameters."""
    
    fast_period: int = Field(default=12, ge=1, le=50, description="Fast EMA period")
    slow_period: int = Field(default=26, ge=1, le=100, description="Slow EMA period")
    signal_period: int = Field(default=9, ge=1, le=50, description="Signal line EMA period")
    
    def __post_init__(self):
        """Validate parameter relationships."""
        if self.fast_period >= self.slow_period:
            raise ValueError("Fast period must be less than slow period")


class MACDAnalysis(BaseModel):
    """Complete MACD analysis result."""
    
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    symbol: str = Field(..., min_length=1, max_length=10, description="Stock symbol")
    parameters: MACDParameters = Field(default_factory=MACDParameters)
    data_points: List[MACDDataPoint] = Field(default_factory=list)
    calculation_date: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    data_source: str = Field(default="yahoo_finance", description="Source of price data")
    total_points: int = Field(default=0, ge=0, description="Total number of data points")
    valid_macd_points: int = Field(default=0, ge=0, description="Number of valid MACD calculations")
    
    # Latest values for quick access
    latest_diff: Optional[float] = Field(None, description="Latest DIFF value")
    latest_dea: Optional[float] = Field(None, description="Latest DEA value")
    latest_macd: Optional[float] = Field(None, description="Latest MACD value")
    latest_price: Optional[float] = Field(None, description="Latest closing price")
    
    # Signal analysis
    signal_type: Optional[str] = Field(None, description="Current signal type")
    signal_strength: Optional[float] = Field(None, ge=0, le=1, description="Signal strength")
    signal_description: Optional[str] = Field(None, description="Signal interpretation")
    
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary for MongoDB storage."""
        data_dict = {
            "_id": self.id,
            "symbol": self.symbol,
            "parameters": self.parameters.model_dump(),
            "data_points": [point.model_dump() for point in self.data_points],
            "calculation_date": self.calculation_date,
            "last_updated": self.last_updated,
            "data_source": self.data_source,
            "total_points": self.total_points,
            "valid_macd_points": self.valid_macd_points,
            "latest_diff": self.latest_diff,
            "latest_dea": self.latest_dea,
            "latest_macd": self.latest_macd,
            "latest_price": self.latest_price,
            "signal_type": self.signal_type,
            "signal_strength": self.signal_strength,
            "signal_description": self.signal_description
        }
        # Remove _id if None to avoid MongoDB conflicts
        if data_dict["_id"] is None:
            data_dict.pop("_id", None)
        return data_dict
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MACDAnalysis":
        """Create model from MongoDB document."""
        if "data_points" in data:
            data["data_points"] = [MACDDataPoint(**point) for point in data["data_points"]]
        if "parameters" in data and isinstance(data["parameters"], dict):
            data["parameters"] = MACDParameters(**data["parameters"])
        return cls(**data)


class MACDSignal(BaseModel):
    """MACD signal analysis result."""
    
    signal_type: str = Field(..., description="Signal type: bullish_crossover, bearish_crossover, etc.")
    strength: float = Field(..., ge=0, le=1, description="Signal strength")
    description: str = Field(..., description="Human-readable signal description")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Signal details
    diff_value: Optional[float] = Field(None, description="Current DIFF value")
    dea_value: Optional[float] = Field(None, description="Current DEA value")
    macd_value: Optional[float] = Field(None, description="Current MACD histogram value")
    
    # Trend information
    diff_trend: Optional[str] = Field(None, description="DIFF trend: rising, falling, neutral")
    macd_trend: Optional[str] = Field(None, description="MACD histogram trend")
    
    # Crossover information
    is_crossover: bool = Field(default=False, description="Whether this is a crossover signal")
    crossover_type: Optional[str] = Field(None, description="Type of crossover if applicable")