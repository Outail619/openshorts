"""Storage utility for clip brief."""
import asyncio

# Global storage instance (initialized at app startup)
_storage_instance: object = None


def get_storage():
    """Get the current storage instance.
    
    Returns MemoryBriefStorage by default, or DBBriefStorage if initialized.
    """
    return _storage_instance


async def set_storage(storage):
    """Set the storage instance (called at app startup)."""
    global _storage_instance
    _storage_instance = storage
