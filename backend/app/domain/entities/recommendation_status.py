"""Lifecycle status of a recommendation (user-managed)."""

from enum import Enum


class RecommendationStatus(str, Enum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    IMPLEMENTED = "implemented"
    IGNORED = "ignored"
