"""KPI analysis models for MongoDB storage."""

from datetime import datetime
from typing import Dict, Any, List, Optional, Annotated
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


class IndicatorValue(BaseModel):
    """Individual technical indicator value with signal interpretation."""
    
    value: float
    signal: str = Field(..., description="Signal type: bullish, bearish, neutral, etc.")
    interpretation: str = Field(..., description="Human-readable interpretation")


class MACDIndicator(BaseModel):
    """MACD indicator with signal line and histogram."""
    
    macd_line: float
    signal_line: float
    histogram: float
    signal: str = Field(..., description="bullish_crossover, bearish_crossover, neutral")
    interpretation: str


class BollingerBands(BaseModel):
    """Bollinger Bands indicator."""
    
    upper: float
    middle: float
    lower: float
    bandwidth: float
    percent_b: float
    signal: str
    interpretation: str


class StochasticOscillator(BaseModel):
    """Stochastic oscillator indicator."""
    
    k_percent: float
    d_percent: float
    signal: str
    interpretation: str


class VolumeIndicator(BaseModel):
    """Volume-based indicator."""
    
    value: float
    trend: str = Field(..., description="increasing, decreasing, stable")
    interpretation: str


class TrendIndicators(BaseModel):
    """Collection of trend-based technical indicators."""
    
    sma_20: Optional[IndicatorValue] = None
    sma_50: Optional[IndicatorValue] = None
    sma_200: Optional[IndicatorValue] = None
    ema_12: Optional[IndicatorValue] = None
    ema_26: Optional[IndicatorValue] = None
    ema_50: Optional[IndicatorValue] = None
    macd: Optional[MACDIndicator] = None
    bollinger_bands: Optional[BollingerBands] = None


class MomentumIndicators(BaseModel):
    """Collection of momentum-based technical indicators."""
    
    rsi: Optional[IndicatorValue] = None
    stochastic: Optional[StochasticOscillator] = None
    williams_r: Optional[IndicatorValue] = None
    cci: Optional[IndicatorValue] = None


class VolumeIndicators(BaseModel):
    """Collection of volume-based technical indicators."""
    
    obv: Optional[VolumeIndicator] = None
    volume_sma: Optional[VolumeIndicator] = None
    vwap: Optional[IndicatorValue] = None


class CalculationParams(BaseModel):
    """Parameters used for KPI calculations."""
    
    periods: Dict[str, int] = Field(default_factory=dict, description="Period settings for indicators")
    custom_settings: Dict[str, Any] = Field(default_factory=dict, description="Custom calculation settings")


class KPIAnalysis(BaseModel):
    """Complete KPI analysis model for MongoDB storage."""
    
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    symbol: str = Field(..., min_length=1, max_length=10, description="Stock symbol")
    calculation_date: datetime = Field(default_factory=datetime.utcnow)
    indicators: Dict[str, Any] = Field(default_factory=dict, description="All calculated indicators")
    trend: Optional[TrendIndicators] = None
    momentum: Optional[MomentumIndicators] = None
    volume: Optional[VolumeIndicators] = None
    overall_signal: str = Field(..., description="strong_buy, buy, hold, sell, strong_sell")
    confidence_score: float = Field(..., ge=0, le=100, description="Confidence score 0-100")
    recommendations: List[str] = Field(default_factory=list)
    calculation_params: CalculationParams = Field(default_factory=CalculationParams)
    last_updated: datetime = Field(default_factory=datetime.utcnow)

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
            "calculation_date": self.calculation_date,
            "indicators": self.indicators,
            "trend": self.trend.model_dump() if self.trend else None,
            "momentum": self.momentum.model_dump() if self.momentum else None,
            "volume": self.volume.model_dump() if self.volume else None,
            "overall_signal": self.overall_signal,
            "confidence_score": self.confidence_score,
            "recommendations": self.recommendations,
            "calculation_params": self.calculation_params.model_dump(),
            "last_updated": self.last_updated,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KPIAnalysis":
        """Create model from MongoDB document."""
        if "trend" in data and data["trend"]:
            data["trend"] = TrendIndicators(**data["trend"])
        if "momentum" in data and data["momentum"]:
            data["momentum"] = MomentumIndicators(**data["momentum"])
        if "volume" in data and data["volume"]:
            data["volume"] = VolumeIndicators(**data["volume"])
        if "calculation_params" in data and isinstance(data["calculation_params"], dict):
            data["calculation_params"] = CalculationParams(**data["calculation_params"])
        return cls(**data)