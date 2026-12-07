"""Clip Brief Module - User instructions for guiding clip selection and copy generation."""

from .transport import (
    Brief,
    validate_brief,
    brief_to_json,
    json_to_brief,
)
from .storage import BriefStorage, MemoryBriefStorage

__all__ = [
    "Brief",
    "validate_brief",
    "brief_to_json",
    "json_to_brief",
    "BriefStorage",
    "MemoryBriefStorage",
]
