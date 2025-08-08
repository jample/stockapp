"""User session models for MongoDB storage."""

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


class UserPreferences(BaseModel):
    """User preferences for the application."""
    
    default_period: str = Field(default="1y", description="Default time period for charts")
    chart_type: str = Field(default="line", description="Default chart type")
    theme: str = Field(default="light", description="UI theme preference")
    default_indicators: List[str] = Field(default_factory=list, description="Default KPI indicators to show")
    auto_refresh: bool = Field(default=True, description="Auto-refresh data preference")
    notifications_enabled: bool = Field(default=True, description="Enable notifications")


class UserSession(BaseModel):
    """User session model for MongoDB storage."""
    
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    session_id: str = Field(..., min_length=1, description="Unique session identifier")
    search_history: List[str] = Field(default_factory=list, description="Recent stock symbol searches")
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_active: datetime = Field(default_factory=datetime.utcnow)
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    is_active: bool = Field(default=True)

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary for MongoDB storage."""
        return {
            "_id": self.id,
            "session_id": self.session_id,
            "search_history": self.search_history,
            "preferences": self.preferences.model_dump(),
            "created_at": self.created_at,
            "last_active": self.last_active,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserSession":
        """Create model from MongoDB document."""
        if "preferences" in data and isinstance(data["preferences"], dict):
            data["preferences"] = UserPreferences(**data["preferences"])
        return cls(**data)

    def add_search(self, symbol: str, max_history: int = 20) -> None:
        """Add a symbol to search history, maintaining max history size."""
        symbol = symbol.upper().strip()
        
        # Remove if already exists to avoid duplicates
        if symbol in self.search_history:
            self.search_history.remove(symbol)
        
        # Add to beginning of list
        self.search_history.insert(0, symbol)
        
        # Trim to max history size
        if len(self.search_history) > max_history:
            self.search_history = self.search_history[:max_history]
        
        # Update last active timestamp
        self.last_active = datetime.utcnow()

    def update_last_active(self) -> None:
        """Update the last active timestamp."""
        self.last_active = datetime.utcnow()