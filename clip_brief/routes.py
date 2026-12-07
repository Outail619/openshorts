"""API routes for clip brief management."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .transport import Brief, validate_brief, json_to_brief
from .storage_utils import get_storage, set_storage


router = APIRouter(prefix="/brief", tags=["clip_brief"])


# Storage instance (set at app startup via set_storage)
storage: object = None  # type: ignore


async def init_brief_storage(storage_type: str = "memory", db_url: str = "") -> None:
    """Initialize brief storage."""
    global storage
    
    if storage_type == "memory":
        from .storage import MemoryBriefStorage
        storage = MemoryBriefStorage()
    elif storage_type == "db" and db_url:
        from .storage import DBBriefStorage
        storage = DBBriefStorage(db_url=db_url)
    else:
        from .storage import MemoryBriefStorage
        storage = MemoryBriefStorage()  # fallback


@router.post("/create", response_model=dict)
async def create_brief(request: CreateBriefRequest) -> dict:
    """Create a new clip brief."""
    if not storage:
        raise HTTPException(status_code=500, detail="Brief storage not initialized")
    
    # Convert dict to Brief object
    try:
        brief = json_to_brief(brief=request.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid brief structure: {str(e)}")
    
    # Validate the brief
    try:
        validate_brief(brief)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Persist to storage
    persisted = await get_storage().create_brief(brief)
    
    return {
        "id": persisted.id,
        "created_at": persisted.created_at.isoformat(),
        "instructions": persisted.instructions,
    }


@router.get("/list")
async def list_briefs(limit: int = 100, offset: int = 0) -> BriefListResponse:
    """List all clip briefs."""
    if not storage:
        raise HTTPException(status_code=500, detail="Brief storage not initialized")
    
    briefs, total = await get_storage().list_briefs(limit=limit, offset=offset)
    
    return BriefListResponse(
        briefs=[b.to_dict() for b in briefs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{brief_id}")
async def get_brief(brief_id: str) -> dict:
    """Get a specific clip brief by ID."""
    if not storage:
        raise HTTPException(status_code=500, detail="Brief storage not initialized")
    
    brief = await get_storage().get_brief(brief_id)
    
    if not brief:
        raise HTTPException(status_code=404, detail="Brief not found")
    
    return brief.to_dict()


@router.put("/{brief_id}", response_model=dict)
async def update_brief(brief_id: str, request: UpdateBriefRequest) -> dict:
    """Update an existing clip brief."""
    if not storage:
        raise HTTPException(status_code=500, detail="Brief storage not initialized")
    
    # Get existing brief
    existing = await get_storage().get_brief(brief_id)
    
    if not existing:
        raise HTTPException(status_code=404, detail="Brief not found")
    
    # Merge request with existing
    try:
        updated = json_to_brief(brief=request.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid brief structure: {str(e)}")
    
    # Validate
    try:
        validate_brief(updated)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Update in storage
    persisted = await get_storage().update_brief(brief_id, updated)
    
    return {
        "id": persisted.id,
        "updated_at": persisted.updated_at.isoformat(),
        "instructions": persisted.instructions,
    }


@router.delete("/{brief_id}")
async def delete_brief(brief_id: str) -> dict:
    """Delete a clip brief."""
    if not storage:
        raise HTTPException(status_code=500, detail="Brief storage not initialized")
    
    await get_storage().delete_brief(brief_id)
    
    return {
        "message": f"Brief {brief_id} deleted successfully",
    }
