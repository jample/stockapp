"""MongoDB database connection and client setup."""

import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from .config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class DatabaseManager:
    """MongoDB database connection manager."""

    def __init__(self):
        self._async_client: Optional[AsyncIOMotorClient] = None
        self._sync_client: Optional[MongoClient] = None
        self._async_database: Optional[AsyncIOMotorDatabase] = None
        self._sync_database: Optional[Database] = None

    async def connect_async(self) -> None:
        """Connect to MongoDB using async client."""
        try:
            self._async_client = AsyncIOMotorClient(
                settings.mongodb_url,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                socketTimeoutMS=5000,
                maxPoolSize=10,
                minPoolSize=1,
            )

            # Test the connection
            await self._async_client.admin.command("ping")
            self._async_database = self._async_client[settings.mongodb_database]

            logger.info(
                f"Connected to MongoDB async client: {settings.mongodb_database}"
            )

        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB async client: {e}")
            raise

    def connect_sync(self) -> None:
        """Connect to MongoDB using sync client."""
        try:
            self._sync_client = MongoClient(
                settings.mongodb_url,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                socketTimeoutMS=5000,
                maxPoolSize=10,
                minPoolSize=1,
            )

            # Test the connection
            self._sync_client.admin.command("ping")
            self._sync_database = self._sync_client[settings.mongodb_database]

            logger.info(
                f"Connected to MongoDB sync client: {settings.mongodb_database}"
            )

        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB sync client: {e}")
            raise

    async def disconnect_async(self) -> None:
        """Disconnect from MongoDB async client."""
        if self._async_client:
            self._async_client.close()
            self._async_client = None
            self._async_database = None
            logger.info("Disconnected from MongoDB async client")

    def disconnect_sync(self) -> None:
        """Disconnect from MongoDB sync client."""
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None
            self._sync_database = None
            logger.info("Disconnected from MongoDB sync client")

    @property
    def async_database(self) -> AsyncIOMotorDatabase:
        """Get async database instance."""
        if self._async_database is None:
            raise RuntimeError(
                "Async database not connected. Call connect_async() first."
            )
        return self._async_database

    @property
    def sync_database(self) -> Database:
        """Get sync database instance."""
        if self._sync_database is None:
            raise RuntimeError(
                "Sync database not connected. Call connect_sync() first."
            )
        return self._sync_database

    async def create_indexes(self) -> None:
        """Create database indexes for optimal performance."""
        try:
            db = self.async_database

            # Stock data collection indexes
            stocks_collection = db[settings.mongodb_collection_stocks]
            await stocks_collection.create_index("symbol", unique=True)
            await stocks_collection.create_index("lastUpdated")
            await stocks_collection.create_index([("symbol", 1), ("data.date", -1)])

            # Analysis cache collection indexes
            analysis_collection = db[settings.mongodb_collection_analysis]
            await analysis_collection.create_index([("symbol", 1), ("analysisType", 1)])
            await analysis_collection.create_index("expiresAt", expireAfterSeconds=0)

            # KPI analysis collection indexes
            kpi_collection = db[settings.mongodb_collection_kpi]
            await kpi_collection.create_index([("symbol", 1), ("calculationDate", -1)])
            await kpi_collection.create_index("lastUpdated")

            # User sessions collection indexes
            sessions_collection = db[settings.mongodb_collection_sessions]
            await sessions_collection.create_index("sessionId", unique=True)
            await sessions_collection.create_index("lastActive")

            # Update logs collection indexes
            logs_collection = db[settings.mongodb_collection_logs]
            await logs_collection.create_index([("symbol", 1), ("startTime", -1)])
            await logs_collection.create_index("status")

            logger.info("Database indexes created successfully")

        except Exception as e:
            logger.error(f"Failed to create database indexes: {e}")
            raise


# Global database manager instance
db_manager = DatabaseManager()


async def get_async_database() -> AsyncIOMotorDatabase:
    """Dependency to get async database instance."""
    return db_manager.async_database


def get_sync_database() -> Database:
    """Dependency to get sync database instance."""
    return db_manager.sync_database


async def init_database() -> None:
    """Initialize database connections and indexes."""
    await db_manager.connect_async()
    db_manager.connect_sync()
    await db_manager.create_indexes()


async def close_database() -> None:
    """Close database connections."""
    await db_manager.disconnect_async()
    db_manager.disconnect_sync()
