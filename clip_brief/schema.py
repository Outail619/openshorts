"""Brief schema definitions."""
from dataclasses import dataclass, field
from typing import Literal


@dataclass
class RequirementsProfile:
    """Structured requirements for clip selection."""
    
    # Duration preferences
    preferred_duration_min: int = 15      # seconds
    preferred_duration_max: int = 60      # seconds
    
    # Hook requirements
    require_hook: bool = False
    hook_position_preference: Literal["start", "middle", "any"] = "any"
    
    # Scene preferences
    prefer_talking_head: bool = False
    prefer_action: bool = False
    prefer_emotional: bool = False
    
    # Validation rules
    validate_for_claims: bool = False
    validate_disclosure: bool = False
    
    def validate(self) -> None:
        """Validate requirements profile."""
        if self.preferred_duration_min > self.preferred_duration_max:
            raise ValueError(
                f"preferred_duration_min ({self.preferred_duration_min}s) "
                f"cannot exceed preferred_duration_max ({self.preferred_duration_max}s)"
            )


@dataclass
class ContestPresetConfig:
    """Contest-specific generation settings."""
    
    enabled: bool = False
    
    # Hashtag strategy
    hashtag_strategy: Literal["high_volume", "niche", "trending", "custom"] = "high_volume"
    custom_hashtags: list[str] = field(default_factory=list)
    
    # Call-to-action rules
    cta_injection_enabled: bool = False
    cta_position_preference: Literal["end", "throughout", "both"] = "end"
    cta_style: Literal["question", "command", "invitation", "curiosity"] = "curiosity"
    
    # Engagement tracking
    track_engagement_bait: bool = True
    
    def validate(self) -> None:
        """Validate contest preset configuration."""
        if self.enabled:
            valid_strategies = ["high_volume", "niche", "trending", "custom"]
            if self.hashtag_strategy not in valid_strategies:
                raise ValueError(
                    f"hashtag_strategy must be one of {valid_strategies}, got '{self.hashtag_strategy}'"
                )
            
            valid_cta_positions = ["end", "throughout", "both"]
            if self.cta_position_preference not in valid_cta_positions:
                raise ValueError(
                    f"cta_position_preference must be one of {valid_cta_positions}, "
                    f"got '{self.cta_position_preference}'"
                )


@dataclass
class BrandRules:
    """Branding and sponsorship requirements."""
    
    # Sponsor visibility
    keep_sponsor_visible: bool = False
    sponsor_minimum_coverage: int = 25  # percentage
    
    # Logo requirements
    show_logo: bool = False
    logo_position_preference: Literal["bottom_right", "bottom_left", "custom"] = "bottom_right"
    
    # Color requirements
    use_brand_colors: bool = False
    
    # Verification
    verify_branding_present: bool = False
    
    def validate(self) -> None:
        """Validate brand rules."""
        if self.keep_sponsor_visible and self.sponsor_minimum_coverage <= 0:
            raise ValueError("sponsor_minimum_coverage must be > 0 when keep_sponsor_visible is True")


@dataclass
class Exclusions:
    """Content to exclude from clips."""
    
    # URL exclusions
    blocked_domains: list[str] = field(default_factory=list)
    
    # Topic exclusions
    blocked_topics: list[str] = field(default_factory=list)
    
    # Segment exclusions (time-based)
    excluded_segments: list[dict] = field(default_factory=list)
    
    def validate(self) -> None:
        """Validate exclusions."""
        for segment in self.excluded_segments:
            if not isinstance(segment, dict):
                raise ValueError("excluded_segments must be a list of dictionaries")
            if "start" not in segment:
                raise ValueError("each excluded_segment must have 'start' key")
            if "end" not in segment:
                raise ValueError("each excluded_segment must have 'end' key")
            if segment["start"] >= segment["end"]:
                raise ValueError(
                    f"excluded_segment {segment} has start >= end"
                )
