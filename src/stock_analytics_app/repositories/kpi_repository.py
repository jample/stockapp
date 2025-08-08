"""KPI analysis repository for MongoDB operations."""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from bson import ObjectId

from .base_repository import BaseRepository, RepositoryError
from ..models.kpi_analysis import KPIAnalysis
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class KPIRepository(BaseRepository[KPIAnalysis]):
    """Repository for KPI analysis operations."""
    
    def __init__(self):
        super().__init__(settings.mongodb_collection_kpi, KPIAnalysis)

    async def find_by_symbol(self, symbol: str) -> Optional[KPIAnalysis]:
        """Find the most recent KPI analysis for a symbol."""
        analyses = await self.find_many(
            {"symbol": symbol.upper()},
            limit=1,
            sort=[("calculation_date", -1)]
        )
        
        return analyses[0] if analyses else None

    async def find_by_symbol_and_date(
        self, 
        symbol: str, 
        calculation_date: datetime
    ) -> Optional[KPIAnalysis]:
        """Find KPI analysis for a specific symbol and date."""
        return await self.find_one({
            "symbol": symbol.upper(),
            "calculation_date": calculation_date
        })

    async def get_historical_kpi(
        self, 
        symbol: str, 
        days: int = 30,
        limit: int = 100
    ) -> List[KPIAnalysis]:
        """Get historical KPI analyses for a symbol."""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        return await self.find_many(
            {
                "symbol": symbol.upper(),
                "calculation_date": {"$gte": cutoff_date}
            },
            limit=limit,
            sort=[("calculation_date", -1)]
        )

    async def save_kpi_analysis(self, kpi_analysis: KPIAnalysis) -> KPIAnalysis:
        """Save or update KPI analysis."""
        try:
            # Check if analysis already exists for this symbol and date
            existing = await self.find_by_symbol_and_date(
                kpi_analysis.symbol,
                kpi_analysis.calculation_date
            )
            
            if existing:
                # Update existing analysis
                update_dict = kpi_analysis.to_dict()
                del update_dict["_id"]  # Remove ID from update dict
                
                await self.update_by_id(existing.id, update_dict)
                kpi_analysis.id = existing.id
                
                logger.info(f"Updated KPI analysis for {kpi_analysis.symbol}")
            else:
                # Create new analysis
                kpi_analysis = await self.create(kpi_analysis)
                logger.info(f"Created new KPI analysis for {kpi_analysis.symbol}")
            
            return kpi_analysis
            
        except Exception as e:
            logger.error(f"Error saving KPI analysis for {kpi_analysis.symbol}: {e}")
            raise RepositoryError(f"Failed to save KPI analysis", e)

    async def get_symbols_needing_kpi_update(self, hours: int = 24) -> List[str]:
        """Get symbols that need KPI analysis updates."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            collection = await self.async_collection()
            
            # Find symbols with stale KPI data or no KPI data at all
            pipeline = [
                {
                    "$group": {
                        "_id": "$symbol",
                        "last_updated": {"$max": "$last_updated"}
                    }
                },
                {
                    "$match": {
                        "$or": [
                            {"last_updated": {"$lt": cutoff_time}},
                            {"last_updated": {"$exists": False}}
                        ]
                    }
                },
                {
                    "$project": {"symbol": "$_id", "_id": 0}
                }
            ]
            
            cursor = collection.aggregate(pipeline)
            documents = await cursor.to_list(length=None)
            
            return [doc["symbol"] for doc in documents]
            
        except Exception as e:
            logger.error(f"Error finding symbols needing KPI update: {e}")
            raise RepositoryError(f"Failed to find symbols needing KPI update", e)

    async def get_kpi_summary_stats(self, symbol: str, days: int = 30) -> Dict[str, Any]:
        """Get summary statistics for KPI analyses."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            collection = await self.async_collection()
            
            pipeline = [
                {
                    "$match": {
                        "symbol": symbol.upper(),
                        "calculation_date": {"$gte": cutoff_date}
                    }
                },
                {
                    "$group": {
                        "_id": None,
                        "avg_confidence": {"$avg": "$confidence_score"},
                        "max_confidence": {"$max": "$confidence_score"},
                        "min_confidence": {"$min": "$confidence_score"},
                        "signal_distribution": {"$push": "$overall_signal"},
                        "count": {"$sum": 1}
                    }
                }
            ]
            
            cursor = collection.aggregate(pipeline)
            results = await cursor.to_list(length=1)
            
            if results:
                stats = results[0]
                
                # Calculate signal distribution
                signals = stats.get("signal_distribution", [])
                signal_counts = {}
                for signal in signals:
                    signal_counts[signal] = signal_counts.get(signal, 0) + 1
                
                return {
                    "symbol": symbol.upper(),
                    "period_days": days,
                    "total_analyses": stats.get("count", 0),
                    "avg_confidence": round(stats.get("avg_confidence", 0), 2),
                    "max_confidence": stats.get("max_confidence", 0),
                    "min_confidence": stats.get("min_confidence", 0),
                    "signal_distribution": signal_counts
                }
            
            return {
                "symbol": symbol.upper(),
                "period_days": days,
                "total_analyses": 0,
                "avg_confidence": 0,
                "max_confidence": 0,
                "min_confidence": 0,
                "signal_distribution": {}
            }
            
        except Exception as e:
            logger.error(f"Error getting KPI summary stats for {symbol}: {e}")
            raise RepositoryError(f"Failed to get KPI summary stats", e)

    async def delete_old_analyses(self, days: int = 90) -> int:
        """Delete KPI analyses older than specified days."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            deleted_count = await self.delete_many({
                "calculation_date": {"$lt": cutoff_date}
            })
            
            logger.info(f"Deleted {deleted_count} old KPI analyses")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error deleting old KPI analyses: {e}")
            raise RepositoryError(f"Failed to delete old KPI analyses", e)

    async def get_top_performing_stocks(
        self, 
        limit: int = 10,
        min_confidence: float = 70.0,
        signal_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get top performing stocks based on KPI analysis."""
        try:
            collection = await self.async_collection()
            
            # Build match criteria
            match_criteria = {
                "confidence_score": {"$gte": min_confidence}
            }
            
            if signal_filter:
                match_criteria["overall_signal"] = signal_filter
            
            pipeline = [
                {"$match": match_criteria},
                {
                    "$group": {
                        "_id": "$symbol",
                        "avg_confidence": {"$avg": "$confidence_score"},
                        "latest_signal": {"$last": "$overall_signal"},
                        "latest_date": {"$max": "$calculation_date"},
                        "analysis_count": {"$sum": 1}
                    }
                },
                {"$sort": {"avg_confidence": -1}},
                {"$limit": limit}
            ]
            
            cursor = collection.aggregate(pipeline)
            results = await cursor.to_list(length=limit)
            
            return [
                {
                    "symbol": result["_id"],
                    "avg_confidence": round(result["avg_confidence"], 2),
                    "latest_signal": result["latest_signal"],
                    "latest_date": result["latest_date"],
                    "analysis_count": result["analysis_count"]
                }
                for result in results
            ]
            
        except Exception as e:
            logger.error(f"Error getting top performing stocks: {e}")
            raise RepositoryError(f"Failed to get top performing stocks", e)