"""Lifecycle status of a hook (user-managed)."""

from enum import Enum


class HookStatus(str, Enum):
    NEW = "new"
    APPROVED = "approved"
    REJECTED = "rejected"
    COPIED = "copied"
