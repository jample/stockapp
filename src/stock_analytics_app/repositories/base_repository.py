"""Base repository class with common database operations."""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, TypeVar, Generic, Type
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.database import Database
from pymongo.collection import Collection
from pymongo.errors import (
    DuplicateKeyError, 
    ConnectionFailure, 
    ServerSelectionTimeoutError,
    WriteError,
    BulkWriteError
)
from bson import ObjectId
from pydantic import BaseModel

from ..database import get_async_database, get_sync_database

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)


class RepositoryError(Exception):
    """Base exception for repository operations."""
    
    def __init__(self, message: str, original_error: Optional[Exception] = None):
        super().__init__(message)
        self.original_error = original_error


class BaseRepository(ABC, Generic[T]):
    """Base repository class with common CRUD operations."""
    
    def __init__(self, collection_name: str, model_class: Type[T]):
        self.collection_name = collection_name
        self.model_class = model_class
        self._async_db: Optional[AsyncIOMotorDatabase] = None
        self._sync_db: Optional[Database] = None

    async def async_collection(self) -> AsyncIOMotorCollection:
        """Get async collection instance."""
        if self._async_db is None:
            self._async_db = await get_async_database()
        return self._async_db[self.collection_name]

    @property
    def sync_collection(self) -> Collection:
        """Get sync collection instance."""
        if self._sync_db is None:
            self._sync_db = get_sync_database()
        return self._sync_db[self.collection_name]

    async def create(self, model: T) -> T:
        """Create a new document."""
        try:
            collection = await self.async_collection()
            document = model.to_dict() if hasattr(model, 'to_dict') else model.model_dump()
            
            result = await collection.insert_one(document)
            
            # Update the model with the generated ID
            if hasattr(model, 'id') and not model.id:
                model.id = result.inserted_id
            
            logger.info(f"Created document in {self.collection_name}: {result.inserted_id}")
            return model
            
        except DuplicateKeyError as e:
            raise RepositoryError(f"Duplicate key error in {self.collection_name}", e)
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            raise RepositoryError(f"Database connection error in {self.collection_name}", e)
        except Exception as e:
            logger.error(f"Error creating document in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to create document in {self.collection_name}", e)

    async def find_by_id(self, document_id: ObjectId) -> Optional[T]:
        """Find document by ID."""
        try:
            collection = await self.async_collection()
            document = await collection.find_one({"_id": document_id})
            
            if document:
                return self.model_class.from_dict(document) if hasattr(self.model_class, 'from_dict') else self.model_class(**document)
            return None
            
        except Exception as e:
            logger.error(f"Error finding document by ID in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to find document by ID in {self.collection_name}", e)

    async def find_one(self, filter_dict: Dict[str, Any]) -> Optional[T]:
        """Find one document by filter."""
        try:
            collection = await self.async_collection()
            document = await collection.find_one(filter_dict)
            
            if document:
                return self.model_class.from_dict(document) if hasattr(self.model_class, 'from_dict') else self.model_class(**document)
            return None
            
        except Exception as e:
            logger.error(f"Error finding document in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to find document in {self.collection_name}", e)

    async def find_many(
        self, 
        filter_dict: Dict[str, Any], 
        limit: Optional[int] = None,
        skip: Optional[int] = None,
        sort: Optional[List[tuple]] = None
    ) -> List[T]:
        """Find multiple documents by filter."""
        try:
            collection = await self.async_collection()
            cursor = collection.find(filter_dict)
            
            if sort:
                cursor = cursor.sort(sort)
            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)
            
            documents = await cursor.to_list(length=limit)
            
            return [
                self.model_class.from_dict(doc) if hasattr(self.model_class, 'from_dict') else self.model_class(**doc)
                for doc in documents
            ]
            
        except Exception as e:
            logger.error(f"Error finding documents in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to find documents in {self.collection_name}", e)

    async def update_by_id(self, document_id: ObjectId, update_dict: Dict[str, Any]) -> bool:
        """Update document by ID."""
        try:
            collection = await self.async_collection()
            
            # Add last_updated timestamp if model supports it
            if 'last_updated' not in update_dict:
                update_dict['last_updated'] = datetime.utcnow()
            
            result = await collection.update_one(
                {"_id": document_id},
                {"$set": update_dict}
            )
            
            logger.info(f"Updated document in {self.collection_name}: {document_id}")
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error updating document in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to update document in {self.collection_name}", e)

    async def update_one(self, filter_dict: Dict[str, Any], update_dict: Dict[str, Any]) -> bool:
        """Update one document by filter."""
        try:
            collection = await self.async_collection()
            
            # Add last_updated timestamp if model supports it
            if 'last_updated' not in update_dict:
                update_dict['last_updated'] = datetime.utcnow()
            
            result = await collection.update_one(filter_dict, {"$set": update_dict})
            
            logger.info(f"Updated document in {self.collection_name}")
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error updating document in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to update document in {self.collection_name}", e)

    async def upsert(self, filter_dict: Dict[str, Any], model: T) -> T:
        """Insert or update document."""
        try:
            collection = await self.async_collection()
            document = model.to_dict() if hasattr(model, 'to_dict') else model.model_dump()
            
            result = await collection.replace_one(
                filter_dict,
                document,
                upsert=True
            )
            
            # Update the model with the generated ID if it was an insert
            if result.upserted_id and hasattr(model, 'id'):
                model.id = result.upserted_id
            
            logger.info(f"Upserted document in {self.collection_name}")
            return model
            
        except Exception as e:
            logger.error(f"Error upserting document in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to upsert document in {self.collection_name}", e)

    async def delete_by_id(self, document_id: ObjectId) -> bool:
        """Delete document by ID."""
        try:
            collection = await self.async_collection()
            result = await collection.delete_one({"_id": document_id})
            
            logger.info(f"Deleted document from {self.collection_name}: {document_id}")
            return result.deleted_count > 0
            
        except Exception as e:
            logger.error(f"Error deleting document from {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to delete document from {self.collection_name}", e)

    async def delete_many(self, filter_dict: Dict[str, Any]) -> int:
        """Delete multiple documents by filter."""
        try:
            collection = await self.async_collection()
            result = await collection.delete_many(filter_dict)
            
            logger.info(f"Deleted {result.deleted_count} documents from {self.collection_name}")
            return result.deleted_count
            
        except Exception as e:
            logger.error(f"Error deleting documents from {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to delete documents from {self.collection_name}", e)

    async def count(self, filter_dict: Optional[Dict[str, Any]] = None) -> int:
        """Count documents matching filter."""
        try:
            collection = await self.async_collection()
            filter_dict = filter_dict or {}
            count = await collection.count_documents(filter_dict)
            
            return count
            
        except Exception as e:
            logger.error(f"Error counting documents in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to count documents in {self.collection_name}", e)

    async def exists(self, filter_dict: Dict[str, Any]) -> bool:
        """Check if document exists."""
        try:
            collection = await self.async_collection()
            document = await collection.find_one(filter_dict, {"_id": 1})
            return document is not None
            
        except Exception as e:
            logger.error(f"Error checking document existence in {self.collection_name}: {e}")
            raise RepositoryError(f"Failed to check document existence in {self.collection_name}", e)