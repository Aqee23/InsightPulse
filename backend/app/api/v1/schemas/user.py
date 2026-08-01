"""User-related request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.domain.entities.role import Role


class UserCreate(BaseModel):
    """Request body for user registration."""

    full_name: str = Field(min_length=1, max_length=255, examples=["Nida Ghaffar"])
    email: EmailStr = Field(examples=["nida@example.com"])
    password: str = Field(min_length=8, max_length=128, examples=["Str0ngPass!"])

    @field_validator("password")
    @classmethod
    def _validate_password_strength(cls, value: str) -> str:
        """Require a mix of character classes (length is enforced by Field)."""
        if not any(c.islower() for c in value):
            raise ValueError("Password must contain a lowercase letter")
        if not any(c.isupper() for c in value):
            raise ValueError("Password must contain an uppercase letter")
        if not any(c.isdigit() for c in value):
            raise ValueError("Password must contain a digit")
        return value


class UserResponse(BaseModel):
    """Safe representation of a user — never includes the password hash."""

    # from_attributes lets us build this straight from the domain User object.
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: Role
    is_active: bool
    created_at: datetime
    updated_at: datetime
