"""Clip Brief Module - User instructions for guiding clip selection and copy generation."""

from .transport import (
    Brief,
    BriefSchema,
    validate_brief,
    brief_to_dict,
    dict_to_brief,
)
from .storage import BriefStorage, MemoryBriefStorage, DBBriefStorage

__all__ = [
    "Brief",
    "BriefSchema",
    "validate_brief",
    "brief_to_dict",
    "dict_to_brief",
    "BriefStorage",
    "MemoryBriefStorage",
    "DBBriefStorage",
]
