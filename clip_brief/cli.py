"""CLI handler for clip brief integration."""
import os
import json


def get_clip_from_env():
    """Extract clip brief from environment variables or None.
    
    Checks:
    - CLIP_BRIEF_INSTRUCTIONS (required at least one)
    - CLIP_BRIEF_REQUIREMENTS (optional JSON string)
    - CLIP_BRIEF_CONTEST_PRESETS (optional JSON string)
    - CLIP_BRIEF_BRAND_RULES (optional JSON string)
    - CLIP_BRIEF_EXCLUSIONS (optional JSON string)
    
    Returns dict or None if not set.
    """
    env = os.environ
    
    # Required: at least one instruction
    instructions = env.get("CLIP_BRIEF_INSTRUCTIONS", "").strip()
    if not instructions:
        return None
    
    result = {
        "instructions": instructions,
    }
    
    # Optional fields
    for key in ("requirements", "contest_presets", "brand_rules", "exclusions"):
        value = env.get(f"CLIP_BRIEF_{key.upper()}", "")
        if value.strip():
            try:
                result[key] = json.loads(value)
            except (json.JSONDecodeError, ValueError):
                # Skip invalid JSON
                pass
    
    return result


def get_clip_from_request(body: dict) -> dict | None:
    """Extract clip brief from request body.
    
    Accepts same structure as environment variables but in JSON body format.
    
    Args:
        body: Request body dict (may contain 'brief' key with brief data)
    
    Returns:
        Brief dict or None if no brief provided
    """
    if "brief" not in body:
        return None
    
    return body["brief"]


def validate_clip_brief(brief: dict) -> list[str]:
    """Validate clip brief structure.
    
    Returns list of error messages (empty if valid).
    
    Args:
        brief: Brief data dict
    
    Returns:
        List of validation errors
    """
    errors = []
    
    # Check instructions is present and non-empty
    if "instructions" not in brief:
        errors.append("Brief must include at least one instruction")
    elif not isinstance(brief["instructions"], str) or not brief["instructions"].strip():
        errors.append("Instructions must be a non-empty string")
    
    # Validate requirements if provided
    if "requirements" in brief:
        req = brief["requirements"]
        if isinstance(req, dict):
            min_dur = req.get("preferred_duration_min", 0)
            max_dur = req.get("preferred_duration_max", 9999)
            if min_dur > max_dur:
                errors.append(
                    f"preferred_duration_min ({min_dur}) cannot exceed "
                    f"preferred_duration_max ({max_dur})"
                )
    
    # Validate contest presets if provided
    if "contest_presets" in brief:
        cp = brief["contest_presets"]
        if isinstance(cp, dict) and cp.get("enabled"):
            strategy = cp.get("hashtag_strategy", "")
            if strategy not in ("high_volume", "niche", "trending", "custom"):
                errors.append(
                    f"Invalid hashtag_strategy: {strategy}. Use one of "
                    f"'high_volume', 'niche', 'trending', 'custom'"
                )
    
    # Validate brand rules if provided
    if "brand_rules" in brief:
        br = brief["brand_rules"]
        if isinstance(br, dict) and br.get("keep_sponsor_visible"):
            min_cov = br.get("sponsor_minimum_coverage", 0)
            if min_cov <= 0:
                errors.append(
                    "sponsor_minimum_coverage must be > 0 when keep_sponsor_visible is True"
                )
    
    return errors
