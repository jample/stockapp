"""User session repository for MongoDB operations."""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from bson import ObjectId

from .base_repository import BaseRepository, RepositoryError
from ..models.user_session import UserSession
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class UserSessionRepository(BaseRepository[UserSession]):
    """Repository for user session operations."""
    
    def __init__(self):
        super().__init__(settings.mongodb_collection_sessions, UserSession)

    async def find_by_session_id(self, session_id: str) -> Optional[UserSession]:
        """Find user session by session ID."""
        return await self.find_one({"session_id": session_id})

    async def create_session(
        self,
        session_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> UserSession:
        """Create a new user session."""
        session = UserSession(
            session_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return await self.create(session)

    async def update_last_active(self, session_id: str) -> bool:
        """Update the last active timestamp for a session."""
        return await self.update_one(
            {"session_id": session_id},
            {"last_active": datetime.utcnow()}
        )

    async def add_search_to_history(
        self, 
        session_id: str, 
        symbol: str,
        max_history: int = 20
    ) -> bool:
        """Add a stock symbol to user's search history."""
        try:
            session = await self.find_by_session_id(session_id)
            if not session:
                # Create new session if it doesn't exist
                session = await self.create_session(session_id)
            
            # Update search history
            session.add_search(symbol, max_history)
            
            # Save updated session
            update_dict = {
                "search_history": session.search_history,
                "last_active": session.last_active
            }
            
            return await self.update_one({"session_id": session_id}, update_dict)
            
        except Exception as e:
            logger.error(f"Error adding search to history for session {session_id}: {e}")
            raise RepositoryError(f"Failed to add search to history", e)

    async def update_preferences(
        self, 
        session_id: str, 
        preferences: Dict[str, Any]
    ) -> bool:
        """Update user preferences."""
        try:
            session = await self.find_by_session_id(session_id)
            if not session:
                # Create new session if it doesn't exist
                session = await self.create_session(session_id)
            
            # Update preferences
            for key, value in preferences.items():
                if hasattr(session.preferences, key):
                    setattr(session.preferences, key, value)
            
            update_dict = {
                "preferences": session.preferences.model_dump(),
                "last_active": datetime.utcnow()
            }
            
            return await self.update_one({"session_id": session_id}, update_dict)
            
        except Exception as e:
            logger.error(f"Error updating preferences for session {session_id}: {e}")
            raise RepositoryError(f"Failed to update preferences", e)

    async def get_search_history(self, session_id: str, limit: int = 10) -> List[str]:
        """Get user's search history."""
        session = await self.find_by_session_id(session_id)
        if session:
            return session.search_history[:limit]
        return []

    async def get_active_sessions(self, hours: int = 24) -> List[UserSession]:
        """Get sessions that have been active within the specified hours."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        return await self.find_many(
            {
                "last_active": {"$gte": cutoff_time},
                "is_active": True
            },
            sort=[("last_active", -1)]
        )

    async def cleanup_old_sessions(self, days: int = 30) -> int:
        """Remove sessions older than specified days."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(days=days)
            
            deleted_count = await self.delete_many({
                "last_active": {"$lt": cutoff_time}
            })
            
            logger.info(f"Cleaned up {deleted_count} old sessions")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up old sessions: {e}")
            raise RepositoryError(f"Failed to cleanup old sessions", e)

    async def deactivate_session(self, session_id: str) -> bool:
        """Deactivate a user session."""
        return await self.update_one(
            {"session_id": session_id},
            {
                "is_active": False,
                "last_active": datetime.utcnow()
            }
        )

    async def get_session_stats(self, days: int = 7) -> Dict[str, Any]:
        """Get session statistics for the specified period."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(days=days)
            
            collection = await self.async_collection()
            
            pipeline = [
                {
                    "$match": {
                        "created_at": {"$gte": cutoff_time}
                    }
                },
                {
                    "$group": {
                        "_id": None,
                        "total_sessions": {"$sum": 1},
                        "active_sessions": {
                            "$sum": {
                                "$cond": [{"$eq": ["$is_active", True]}, 1, 0]
                            }
                        },
                        "avg_search_history_length": {
                            "$avg": {"$size": "$search_history"}
                        },
                        "unique_searches": {"$addToSet": "$search_history"}
                    }
                },
                {
                    "$project": {
                        "total_sessions": 1,
                        "active_sessions": 1,
                        "avg_search_history_length": {"$round": ["$avg_search_history_length", 2]},
                        "unique_search_count": {"$size": {"$reduce": {
                            "input": "$unique_searches",
                            "initialValue": [],
                            "in": {"$setUnion": ["$$value", "$$this"]}
                        }}}
                    }
                }
            ]
            
            cursor = collection.aggregate(pipeline)
            results = await cursor.to_list(length=1)
            
            if results:
                stats = results[0]
                return {
                    "period_days": days,
                    "total_sessions": stats.get("total_sessions", 0),
                    "active_sessions": stats.get("active_sessions", 0),
                    "avg_search_history_length": stats.get("avg_search_history_length", 0),
                    "unique_search_count": stats.get("unique_search_count", 0)
                }
            
            return {
                "period_days": days,
                "total_sessions": 0,
                "active_sessions": 0,
                "avg_search_history_length": 0,
                "unique_search_count": 0
            }
            
        except Exception as e:
            logger.error(f"Error getting session stats: {e}")
            raise RepositoryError(f"Failed to get session stats", e)

    async def get_popular_searches(self, days: int = 7, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most popular stock searches."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(days=days)
            
            collection = await self.async_collection()
            
            pipeline = [
                {
                    "$match": {
                        "last_active": {"$gte": cutoff_time}
                    }
                },
                {
                    "$unwind": "$search_history"
                },
                {
                    "$group": {
                        "_id": "$search_history",
                        "search_count": {"$sum": 1},
                        "unique_sessions": {"$addToSet": "$session_id"}
                    }
                },
                {
                    "$project": {
                        "symbol": "$_id",
                        "search_count": 1,
                        "unique_sessions_count": {"$size": "$unique_sessions"},
                        "_id": 0
                    }
                },
                {
                    "$sort": {"search_count": -1}
                },
                {
                    "$limit": limit
                }
            ]
            
            cursor = collection.aggregate(pipeline)
            results = await cursor.to_list(length=limit)
            
            return results
            
        except Exception as e:
            logger.error(f"Error getting popular searches: {e}")
            raise RepositoryError(f"Failed to get popular searches", e)