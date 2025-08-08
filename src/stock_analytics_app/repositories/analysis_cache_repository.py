"""Analysis cache repository for MongoDB operations with caching strategy."""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from bson import ObjectId

from .base_repository import BaseRepository, RepositoryError
from ..models.analysis_cache import AnalysisCache
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class AnalysisCacheRepository(BaseRepository[AnalysisCache]):
    """Repository for analysis cache operations with intelligent caching strategy."""
    
    def __init__(self):
        super().__init__(settings.mongodb_collection_analysis, AnalysisCache)

    async def get_cached_analysis(
        self, 
        symbol: str, 
        analysis_type: str, 
        period: str
    ) -> Optional[AnalysisCache]:
        """Get cached analysis if it exists and is not expired."""
        try:
            cache_key = AnalysisCache._generate_cache_key(symbol, analysis_type, period)
            
            cache_entry = await self.find_one({
                "cache_key": cache_key,
                "expires_at": {"$gt": datetime.utcnow()}  # Not expired
            })
            
            if cache_entry:
                # Increment hit count and update last accessed
                cache_entry.increment_hit_count()
                await self.update_by_id(
                    cache_entry.id,
                    {
                        "hit_count": cache_entry.hit_count,
                        "last_accessed": cache_entry.last_accessed
                    }
                )
                
                logger.info(f"Cache hit for {cache_key}")
                return cache_entry
            
            logger.info(f"Cache miss for {cache_key}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting cached analysis: {e}")
            raise RepositoryError(f"Failed to get cached analysis", e)

    async def cache_analysis(
        self,
        symbol: str,
        analysis_type: str,
        period: str,
        data: Dict[str, Any],
        expiry_hours: int = None
    ) -> AnalysisCache:
        """Cache analysis data with intelligent expiry."""
        try:
            # Use default expiry from settings if not specified
            if expiry_hours is None:
                expiry_hours = settings.cache_expiry_hours
            
            # Create cache entry
            cache_entry = AnalysisCache.create_cache_entry(
                symbol=symbol,
                analysis_type=analysis_type,
                period=period,
                data=data,
                expiry_hours=expiry_hours
            )
            
            # Check if cache entry already exists
            existing = await self.find_one({"cache_key": cache_entry.cache_key})
            
            if existing:
                # Update existing cache entry
                update_dict = cache_entry.to_dict()
                del update_dict["_id"]
                
                await self.update_by_id(existing.id, update_dict)
                cache_entry.id = existing.id
                
                logger.info(f"Updated cache entry for {cache_entry.cache_key}")
            else:
                # Create new cache entry
                cache_entry = await self.create(cache_entry)
                logger.info(f"Created new cache entry for {cache_entry.cache_key}")
            
            return cache_entry
            
        except Exception as e:
            logger.error(f"Error caching analysis: {e}")
            raise RepositoryError(f"Failed to cache analysis", e)

    async def invalidate_cache(
        self, 
        symbol: str, 
        analysis_type: Optional[str] = None
    ) -> int:
        """Invalidate cache entries for a symbol."""
        try:
            filter_dict = {"symbol": symbol.upper()}
            
            if analysis_type:
                filter_dict["analysis_type"] = analysis_type
            
            deleted_count = await self.delete_many(filter_dict)
            
            logger.info(f"Invalidated {deleted_count} cache entries for {symbol}")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error invalidating cache for {symbol}: {e}")
            raise RepositoryError(f"Failed to invalidate cache", e)

    async def cleanup_expired_cache(self) -> int:
        """Remove expired cache entries."""
        try:
            deleted_count = await self.delete_many({
                "expires_at": {"$lt": datetime.utcnow()}
            })
            
            logger.info(f"Cleaned up {deleted_count} expired cache entries")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up expired cache: {e}")
            raise RepositoryError(f"Failed to cleanup expired cache", e)

    async def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics."""
        try:
            collection = await self.async_collection()
            
            pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "total_entries": {"$sum": 1},
                        "total_hits": {"$sum": "$hit_count"},
                        "total_size": {"$sum": "$data_size"},
                        "avg_size": {"$avg": "$data_size"},
                        "expired_entries": {
                            "$sum": {
                                "$cond": [
                                    {"$lt": ["$expires_at", datetime.utcnow()]},
                                    1,
                                    0
                                ]
                            }
                        },
                        "analysis_types": {"$addToSet": "$analysis_type"},
                        "symbols": {"$addToSet": "$symbol"}
                    }
                }
            ]
            
            cursor = collection.aggregate(pipeline)
            results = await cursor.to_list(length=1)
            
            if results:
                stats = results[0]
                return {
                    "total_entries": stats.get("total_entries", 0),
                    "total_hits": stats.get("total_hits", 0),
                    "total_size_bytes": stats.get("total_size", 0),
                    "avg_size_bytes": round(stats.get("avg_size", 0), 2),
                    "expired_entries": stats.get("expired_entries", 0),
                    "unique_analysis_types": len(stats.get("analysis_types", [])),
                    "unique_symbols": len(stats.get("symbols", [])),
                    "hit_rate": round(
                        stats.get("total_hits", 0) / max(stats.get("total_entries", 1), 1) * 100, 
                        2
                    )
                }
            
            return {
                "total_entries": 0,
                "total_hits": 0,
                "total_size_bytes": 0,
                "avg_size_bytes": 0,
                "expired_entries": 0,
                "unique_analysis_types": 0,
                "unique_symbols": 0,
                "hit_rate": 0
            }
            
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            raise RepositoryError(f"Failed to get cache stats", e)

    async def get_most_accessed_cache(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most frequently accessed cache entries."""
        try:
            collection = await self.async_collection()
            
            pipeline = [
                {
                    "$match": {
                        "hit_count": {"$gt": 0}
                    }
                },
                {
                    "$project": {
                        "symbol": 1,
                        "analysis_type": 1,
                        "period": 1,
                        "hit_count": 1,
                        "last_accessed": 1,
                        "data_size": 1,
                        "expires_at": 1
                    }
                },
                {
                    "$sort": {"hit_count": -1}
                },
                {
                    "$limit": limit
                }
            ]
            
            cursor = collection.aggregate(pipeline)
            results = await cursor.to_list(length=limit)
            
            return [
                {
                    "symbol": result["symbol"],
                    "analysis_type": result["analysis_type"],
                    "period": result["period"],
                    "hit_count": result["hit_count"],
                    "last_accessed": result["last_accessed"],
                    "data_size": result["data_size"],
                    "expires_at": result["expires_at"],
                    "is_expired": result["expires_at"] < datetime.utcnow()
                }
                for result in results
            ]
            
        except Exception as e:
            logger.error(f"Error getting most accessed cache: {e}")
            raise RepositoryError(f"Failed to get most accessed cache", e)

    async def extend_cache_expiry(
        self, 
        symbol: str, 
        analysis_type: str, 
        period: str,
        hours: int = 24
    ) -> bool:
        """Extend cache expiry for a specific entry."""
        try:
            cache_key = AnalysisCache._generate_cache_key(symbol, analysis_type, period)
            new_expiry = datetime.utcnow() + timedelta(hours=hours)
            
            updated = await self.update_one(
                {"cache_key": cache_key},
                {"expires_at": new_expiry}
            )
            
            if updated:
                logger.info(f"Extended cache expiry for {cache_key} by {hours} hours")
            
            return updated
            
        except Exception as e:
            logger.error(f"Error extending cache expiry: {e}")
            raise RepositoryError(f"Failed to extend cache expiry", e)

    async def get_cache_by_symbol(self, symbol: str) -> List[AnalysisCache]:
        """Get all cache entries for a specific symbol."""
        return await self.find_many(
            {"symbol": symbol.upper()},
            sort=[("last_accessed", -1)]
        )

    async def bulk_invalidate_stale_cache(self, hours: int = 1) -> int:
        """Invalidate cache entries that haven't been accessed recently."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            
            deleted_count = await self.delete_many({
                "last_accessed": {"$lt": cutoff_time},
                "hit_count": {"$lt": 5}  # Low usage threshold
            })
            
            logger.info(f"Bulk invalidated {deleted_count} stale cache entries")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error bulk invalidating stale cache: {e}")
            raise RepositoryError(f"Failed to bulk invalidate stale cache", e)