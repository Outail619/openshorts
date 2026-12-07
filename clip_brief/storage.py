"""Brief persistence layer."""
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from .transport import Brief, brief_to_json


class BriefStorage(ABC):
    """Abstract base for brief persistence."""
    
    @abstractmethod
    async def create_brief(self, brief: Brief) -> Brief:
        """Create and persist a new brief."""
        pass
    
    @abstractmethod
    async def get_brief(self, brief_id: str) -> Optional[Brief]:
        """Retrieve a brief by ID."""
        pass
    
    @abstractmethod
    async def list_briefs(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Brief]:
        """List all briefs with pagination."""
        pass
    
    @abstractmethod
    async def update_brief(self, brief_id: str, brief: Brief) -> Brief:
        """Update an existing brief."""
        pass
    
    @abstractmethod
    async def delete_brief(self, brief_id: str) -> None:
        """Delete a brief."""
        pass


class MemoryBriefStorage(BriefStorage):
    """In-memory brief storage (for development/testing)."""
    
    def __init__(self) -> None:
        self._briefs: dict[str, Brief] = {}
    
    async def create_brief(self, brief: Brief) -> Brief:
        """Create and persist a new brief."""
        brief.id = str(uuid.uuid4())
        self._briefs[brief.id] = brief
        return brief
    
    async def get_brief(self, brief_id: str) -> Optional[Brief]:
        """Retrieve a brief by ID."""
        return self._briefs.get(brief_id)
    
    async def list_briefs(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Brief]:
        """List all briefs with pagination."""
        ids = list(self._briefs.keys())
        start = min(offset, len(ids))
        end = start + limit
        return [self._briefs[id_] for id_ in ids[start:end]]
    
    async def update_brief(self, brief_id: str, brief: Brief) -> Brief:
        """Update an existing brief."""
        if brief_id not in self._briefs:
            return None
        
        # Preserve original timestamps
        original = self._briefs[brief_id]
        brief.created_at = original.created_at
        brief.updated_at = datetime.utcnow()
        
        self._briefs[brief_id] = brief
        return brief
    
    async def delete_brief(self, brief_id: str) -> None:
        """Delete a brief."""
        if brief_id in self._briefs:
            del self._briefs[brief_id]


class DBBriefStorage(BriefStorage):
    """Database-backed brief storage."""
    
    def __init__(self, db_url: str = "") -> None:
        self.db_url = db_url
    
    async def create_brief(self, brief: Brief) -> Brief:
        """Create and persist a new brief."""
        # TODO: Implement SQL/NoSQL persistence
        raise NotImplementedError("DBBriefStorage requires database connection")
    
    async def get_brief(self, brief_id: str) -> Optional[Brief]:
        """Retrieve a brief by ID."""
        # TODO: Implement SQL/NoSQL retrieval
        return None
    
    async def list_briefs(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Brief]:
        """List all briefs with pagination."""
        # TODO: Implement SQL/NoSQL listing
        return []
    
    async def update_brief(self, brief_id: str, brief: Brief) -> Brief:
        """Update an existing brief."""
        # TODO: Implement SQL/NoSQL update
        raise NotImplementedError("DBBriefStorage requires database connection")
    
    async def delete_brief(self, brief_id: str) -> None:
        """Delete a brief."""
        # TODO: Implement SQL/NoSQL deletion
        raise NotImplementedError("DBBriefStorage requires database connection")
