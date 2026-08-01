"""Lifecycle status of a strategy (user-managed)."""

from enum import Enum


class StrategyStatus(str, Enum):
    NEW = "new"
    APPROVED = "approved"
    IMPLEMENTED = "implemented"
    IGNORED = "ignored"
