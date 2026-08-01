"""Authentication request/response schemas (login + tokens)."""

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Credentials submitted to log in."""

    email: EmailStr = Field(examples=["nida@example.com"])
    password: str = Field(examples=["Str0ngPass!"])


class TokenResponse(BaseModel):
    """Access + refresh tokens returned on successful login/refresh."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    """Body for exchanging a refresh token for a new token pair."""

    refresh_token: str
