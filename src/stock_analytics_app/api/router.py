"""Main API router configuration."""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

# Create main API router
api_router = APIRouter(prefix="/api")


class ManualUpdateRequest(BaseModel):
    """Request model for manual updates."""
    symbols: Optional[List[str]] = None


class TrackingRequest(BaseModel):
    """Request model for tracking operations."""
    symbol: str


# Health check for API
@api_router.get("/health")
async def api_health():
    """API health check endpoint."""
    return {"status": "healthy", "message": "Stock Analytics API is running"}


# Scheduler endpoints
@api_router.get("/scheduler/status", tags=["scheduler"])
async def get_scheduler_status(request: Request) -> Dict[str, Any]:
    """Get current scheduler status."""
    if not hasattr(request.app.state, 'scheduler'):
        raise HTTPException(status_code=503, detail="Scheduler not available")
    
    return request.app.state.scheduler.get_scheduler_status()


@api_router.post("/scheduler/manual-update", tags=["scheduler"])
async def trigger_manual_update(
    request: Request, 
    update_request: ManualUpdateRequest
) -> Dict[str, Any]:
    """Trigger a manual update for specific symbols or all tracked symbols."""
    if not hasattr(request.app.state, 'scheduler'):
        raise HTTPException(status_code=503, detail="Scheduler not available")
    
    try:
        result = await request.app.state.scheduler.trigger_manual_update(
            symbols=update_request.symbols
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Update failed: {str(e)}")


@api_router.post("/scheduler/track", tags=["scheduler"])
async def add_symbol_for_tracking(
    request: Request, 
    tracking_request: TrackingRequest
) -> Dict[str, str]:
    """Add a symbol for daily tracking."""
    if not hasattr(request.app.state, 'scheduler'):
        raise HTTPException(status_code=503, detail="Scheduler not available")
    
    try:
        success = await request.app.state.scheduler.add_symbol_for_tracking(
            tracking_request.symbol
        )
        if success:
            return {"message": f"Symbol {tracking_request.symbol} added for tracking"}
        else:
            raise HTTPException(
                status_code=404, 
                detail=f"Symbol {tracking_request.symbol} not found in database"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add tracking: {str(e)}")


@api_router.delete("/scheduler/track", tags=["scheduler"])
async def remove_symbol_from_tracking(
    request: Request, 
    tracking_request: TrackingRequest
) -> Dict[str, str]:
    """Remove a symbol from daily tracking."""
    if not hasattr(request.app.state, 'scheduler'):
        raise HTTPException(status_code=503, detail="Scheduler not available")
    
    try:
        success = await request.app.state.scheduler.remove_symbol_from_tracking(
            tracking_request.symbol
        )
        if success:
            return {"message": f"Symbol {tracking_request.symbol} removed from tracking"}
        else:
            raise HTTPException(
                status_code=404, 
                detail=f"Symbol {tracking_request.symbol} not found in database"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to remove tracking: {str(e)}")


# Include sub-routers
from .stocks import router as stocks_router
from .analytics import router as analytics_router
from .macd import router as macd_router

api_router.include_router(stocks_router, tags=["stocks"])
api_router.include_router(analytics_router, tags=["analytics"])
api_router.include_router(macd_router, tags=["macd"])
