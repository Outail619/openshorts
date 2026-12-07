"""Compliance module for clip brief enforcement at response parsing stage."""
import re
from typing import Optional
from dataclasses import dataclass


@dataclass
class ComplianceResult:
    """Result of compliance check on LLM response."""
    is_compliant: bool
    violations: list[str]
    score: int  # 0-100 compliance score
    clip_data: dict  # Original clip data
    
    @classmethod
    def compliant(cls, clip_data: dict) -> "ComplianceResult":
        """Create a pass result."""
        return cls(
            is_compliant=True,
            violations=[],
            score=100,
            clip_data=clip_data,
        )
    
    @classmethod
    def rejected(cls, clip_data: dict, *violation_messages) -> "ComplianceResult":
        """Create a fail result."""
        return cls(
            is_compliant=False,
            violations=list(violation_messages),
            score=0,
            clip_data=clip_data,
        )


def validate_no_blocked_words(text: str, blocklist: list[str]) -> ComplianceResult:
    """Check text against forbidden words blocklist.
    
    Args:
        text: Text to check (hook, description, title)
        blocklist: List of forbidden words/phrases
    
    Returns:
        ComplianceResult with violations for any blocked words found
    """
    if not blocklist:
        return ComplianceResult.compliant({})
    
    violations = []
    text_lower = text.lower()
    
    for blocked in blocklist:
        # Check for exact matches and word boundaries
        pattern = r'\b' + re.escape(blocked) + r'\b'
        if re.search(pattern, text_lower):
            violations.append(f"Blocked word found: '{blocked}'")
    
    return ComplianceResult(
        is_compliant=len(violations) == 0,
        violations=violations,
        score=max(0, 100 - len(violations) * 20),  # -20 per violation
        clip_data={},
    )


def validate_hashtag_count(text: str, min_count: int = 3, max_count: int = 5) -> ComplianceResult:
    """Validate hashtag count is within bounds.
    
    Args:
        text: Text containing hashtags (usually description)
        min_count: Minimum required hashtags
        max_count: Maximum allowed hashtags
    
    Returns:
        ComplianceResult with violations for hashtag count issues
    """
    # Find all hashtags
    hashtags = re.findall(r'#\w+', text)
    count = len(hashtags)
    
    if count < min_count:
        return ComplianceResult(
            is_compliant=False,
            violations=[f"Hashtag count ({count}) below minimum ({min_count})"],
            score=80,  # Still usable but flagged
            clip_data={},
        )
    
    if count > max_count:
        return ComplianceResult(
            is_compliant=False,
            violations=[f"Hashtag count ({count}) exceeds maximum ({max_count})"],
            score=70,
            clip_data={},
        )
    
    return ComplianceResult.compliant({})


def validate_length_constraints(text: str, field_type: str, min_len: int = 0, max_len: int = 280) -> ComplianceResult:
    """Validate text length constraints.
    
    Args:
        text: Text to validate
        field_type: Type of field for error messages ('title', 'description', etc.)
        min_len: Minimum character length (default 0)
        max_len: Maximum character length
    
    Returns:
        ComplianceResult with violations for length issues
    """
    length = len(text)
    violations = []
    
    if length < min_len:
        violations.append(f"{field_type} too short: {length} chars (min {min_len})")
    
    if length > max_len:
        violations.append(f"{field_type} too long: {length} chars (max {max_len})")
    
    return ComplianceResult(
        is_compliant=len(violations) == 0,
        violations=violations,
        score=max(0, 100 - len(violations) * 25),
        clip_data={},
    )


def validate_sponsor_visibility(text: str, required_keywords: list[str]) -> ComplianceResult:
    """Check that sponsor/brand keywords appear in text.
    
    Args:
        text: Text to check for brand mentions
        required_keywords: List of required sponsor/brand keywords
    
    Returns:
        ComplianceResult with violations if required keywords missing
    """
    if not required_keywords:
        return ComplianceResult.compliant({})
    
    violations = []
    text_lower = text.lower()
    
    for keyword in required_keywords:
        if keyword.lower() not in text_lower:
            violations.append(f"Missing required brand mention: '{keyword}'")
    
    return ComplianceResult(
        is_compliant=len(violations) == 0,
        violations=violations,
        score=max(0, 100 - len(violations) * 30),
        clip_data={},
    )


def validate_no_misrepresentation(text: str) -> ComplianceResult:
    """Check for common misrepresentation patterns.
    
    Looks for:
    - False absolutes ("best", "number one", "#1")
    - Fake urgency ("now!", "today only", "last chance" without context)
    - Unrealistic claims ("guaranteed", "impossible", "never")
    
    Args:
        text: Text to check
    
    Returns:
        ComplianceResult with violations for misrepresentation patterns
    """
    red_flags = [
        r'\b(best|worst|top\s*\d+|#\d+)\b',  # False superlatives
        r'\b(guaranteed|promise)\b',  # Overpromising
        r'\b(impossible|impossible to)\b',  # Unrealistic
        r'(?<![a-z])(now!?!?|last\s*(chance|minute)|today\s*only)(?![a-z])',  # Fake urgency
    ]
    
    violations = []
    text_lower = text.lower()
    
    for pattern in red_flags:
        if re.search(pattern, text_lower):
            match = re.search(pattern, text_lower)
            word = match.group()
            violations.append(f"Potential misrepresentation: '{word}'")
    
    return ComplianceResult(
        is_compliant=len(violations) == 0,
        violations=violations,
        score=max(0, 100 - len(violations) * 25),
        clip_data={},
    )


def validate_disclosure_present(text: str, required_disclaimer: str) -> ComplianceResult:
    """Check that required disclosure is present.
    
    Args:
        text: Text to check for disclaimer
        required_disclaimer: Required disclosure text
    
    Returns:
        ComplianceResult with violation if disclosure missing
    """
    if not required_disclaimer:
        return ComplianceResult.compliant({})
    
    if required_disclaimer.lower() not in text.lower():
        return ComplianceResult(
            is_compliant=False,
            violations=[f"Missing required disclosure: '{required_disclaimer}'"],
            score=0,  # Critical failure
            clip_data={},
        )
    
    return ComplianceResult.compliant({})


class ComplianceChecker:
    """Main compliance checker that runs all validations."""
    
    def __init__(self, config: Optional[dict] = None):
        """Initialize with optional config containing brief rules.
        
        Args:
            config: Dict with keys like 'blocklist', 'required_keywords', etc.
        """
        self.config = config or {}
        self.blocklist = self.config.get('blocklist', [])
        self.required_keywords = self.config.get('required_keywords', [])
        self.disclosure = self.config.get('disclosure', '')
        self.hashtag_min = self.config.get('hashtag_min', 3)
        self.hashtag_max = self.config.get('hashtag_max', 5)
    
    def check_clip(self, clip_data: dict) -> ComplianceResult:
        """Run all compliance checks on a clip.
        
        Args:
            clip_data: Clip dict from LLM response
    
        Returns:
            ComplianceResult with pass/fail status and violations
        """
        if not clip_data:
            return ComplianceResult.rejected({}, "No clip data provided")
        
        # Collect all violations
        violations = []
        scores = []
        
        for field_name, field_value in clip_data.items():
            if field_name == 'why':
                continue  # Skip internal field
            
            # Length validation
            result = validate_length_constraints(
                text=str(field_value) if field_value else "",
                field_type=field_name,
                max_len=280 if field_name in ['video_description_for_tiktok', 'video_description_for_instagram'] else 100
            )
            violations.extend(result.violations)
            scores.append(result.score)
            
            # Blocklist validation on text fields
            if not isinstance(field_value, list):
                result = validate_no_blocked_words(
                    str(field_value) if field_value else "",
                    self.blocklist
                )
                violations.extend(result.violations)
                scores.append(result.score)
            
            # Sponsor visibility check (if configured)
            if self.required_keywords:
                result = validate_sponsor_visibility(
                    str(field_value) if field_value else "",
                    self.required_keywords
                )
                violations.extend(result.violations)
        
        # Hashtag count validation on descriptions
        for desc_field in ['video_description_for_tiktok', 'video_description_for_instagram']:
            if desc_field in clip_data:
                result = validate_hashtag_count(
                    clip_data[desc_field],
                    self.hashtag_min,
                    self.hashtag_max
                )
                violations.extend(result.violations)
        
        # Overall compliance score (harmonic mean of field scores)
        if scores:
            import math
            reciprocal_sum = sum(1/s for s in scores)
            overall_score = int(len(scores) / reciprocal_sum)
        else:
            overall_score = 100
        
        return ComplianceResult(
            is_compliant=len(violations) == 0,
            violations=violations,
            score=max(0, overall_score),
            clip_data=clip_data,
        )
