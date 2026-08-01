"""Shared error-response schema.

Documents the consistent error envelope (produced by app.api.errors) so it
appears correctly in the OpenAPI/Swagger docs for error status codes.
"""

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    field: str | None = None
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    """The envelope returned by every error response: {"error": {...}}."""

    error: ErrorBody
