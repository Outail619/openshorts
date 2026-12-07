"""Brief transport layer - schema validation and persistence."""
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Literal
import json

from .schema import (
    RequirementsProfile,
    ContestPresetConfig,
    BrandRules,
    Exclusions,
)


@dataclass
class Brief:
    """User brief for guiding clip selection and generation."""
    
    id: str
    
    # Core instructions
    instructions: str  # Free text user instructions
    
    # Requirements profile (structured)
    requirements: RequirementsProfile = field(default_factory=lambda: RequirementsProfile())
    
    # Contest-specific settings
    contest_presets: ContestPresetConfig = field(default_factory=ContestPresetConfig)
    
    # Brand rules (sponsor visibility, logos, etc.)
    brand_rules: BrandRules = field(default_factory=BrandRules)
    
    # What to exclude
    exclusions: Exclusions = field(default_factory=Exclusions)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert brief to dictionary for storage."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Brief":
        """Create brief from dictionary."""
        # Convert datetime strings back if needed
        if isinstance(data.get("created_at"), str):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if isinstance(data.get("updated_at"), str):
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])
        return cls(**data)


def validate_brief(brief: Brief) -> None:
    """Validate brief structure and required fields.
    
    Raises:
        ValueError: If brief is missing required fields or has invalid values.
    """
    if not brief.instructions.strip():
        raise ValueError("Brief must include at least one instruction.")
    
    # Validate requirements
    brief.requirements.validate()
    
    # Validate contest presets if enabled
    if brief.contest_presets.enabled:
        brief.contest_presets.validate()
    
    # Validate brand rules
    brief.brand_rules.validate()


def brief_to_json(brief: Brief, pretty: bool = True) -> str:
    """Convert brief to JSON string."""
    return json.dumps(brief.to_dict(), indent=2 if pretty else None, default=str)


def json_to_brief(json_str: str) -> Brief:
    """Create brief from JSON string."""
    data = json.loads(json_str)
    return Brief.from_dict(data)
