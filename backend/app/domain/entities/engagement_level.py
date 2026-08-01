"""Predicted engagement level for a post."""

from enum import Enum


class EngagementLevel(str, Enum):
    """Coarse estimate of how much engagement a post is likely to attract."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
