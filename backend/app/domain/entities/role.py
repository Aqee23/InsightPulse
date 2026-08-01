"""User roles for role-based access control (RBAC)."""

from enum import Enum


class Role(str, Enum):
    """Application roles.

    Inheriting from ``str`` makes the members JSON- and database-friendly:
    they serialize directly to "admin" / "user".
    """

    ADMIN = "admin"
    USER = "user"
