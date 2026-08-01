"""Domain-level exceptions.

These express business rule violations independently of HTTP. The API layer
maps them to status codes, keeping the domain free of framework concerns.
"""


class DomainError(Exception):
    """Base class for all domain errors."""


class EmailAlreadyExistsError(DomainError):
    """Raised when registering an email that is already in use."""

    def __init__(self, email: str) -> None:
        super().__init__(f"Email already registered: {email}")
        self.email = email


class InvalidCredentialsError(DomainError):
    """Raised when authentication fails (unknown email, wrong password, or
    inactive account). The message is intentionally generic to avoid revealing
    which of these was the cause (prevents user enumeration)."""

    def __init__(self) -> None:
        super().__init__("Invalid email or password")


class InvalidRefreshTokenError(DomainError):
    """Raised when a refresh token is missing, unknown, expired, or reused."""

    def __init__(self) -> None:
        super().__init__("Invalid or expired refresh token")


class DuplicateCompetitorError(DomainError):
    """Raised when a user tries to add a competitor website they already track."""

    def __init__(self, website: str) -> None:
        super().__init__(f"A competitor with this website already exists: {website}")
        self.website = website


class CompetitorNotFoundError(DomainError):
    """Raised when a competitor does not exist or is not owned by the requester."""

    def __init__(self) -> None:
        super().__init__("Competitor not found")


class DuplicateSocialAccountError(DomainError):
    """Raised when a competitor already has an account on the given platform."""

    def __init__(self, platform: str) -> None:
        super().__init__(f"A {platform} account already exists for this competitor")
        self.platform = platform


class SocialAccountNotFoundError(DomainError):
    """Raised when a social account does not exist or is not accessible."""

    def __init__(self) -> None:
        super().__init__("Social account not found")


class InvalidProfileUrlError(DomainError):
    """Raised when a profile URL's host does not match its platform."""

    def __init__(self, message: str = "Invalid profile URL for this platform") -> None:
        super().__init__(message)


class PostNotFoundError(DomainError):
    """Raised when a post does not exist or is not accessible to the requester."""

    def __init__(self) -> None:
        super().__init__("Post not found")


class AnalysisNotFoundError(DomainError):
    """Raised when a post has no AI analysis yet."""

    def __init__(self) -> None:
        super().__init__("Analysis not found")


class AnalysisAlreadyExistsError(DomainError):
    """Raised when a post is already analyzed and refresh was not requested."""

    def __init__(self) -> None:
        super().__init__("Analysis already exists for this post")


class AnalysisFailedError(DomainError):
    """Raised when the AI provider fails or returns unusable output."""

    def __init__(self, message: str = "AI analysis failed") -> None:
        super().__init__(message)


class RecommendationNotFoundError(DomainError):
    """Raised when a recommendation does not exist or is not accessible."""

    def __init__(self) -> None:
        super().__init__("Recommendation not found")


class HookNotFoundError(DomainError):
    """Raised when a hook does not exist or is not accessible."""

    def __init__(self) -> None:
        super().__init__("Hook not found")


class StrategyNotFoundError(DomainError):
    """Raised when a strategy does not exist or is not accessible."""

    def __init__(self) -> None:
        super().__init__("Strategy not found")


# --------------------------------------------------------------------------- #
# Social data provider failures (live/third-party vendor backends)
# --------------------------------------------------------------------------- #
class ProviderError(DomainError):
    """Base class for social-data provider failures (network, vendor, mapping)."""

    def __init__(self, message: str = "Social data provider error") -> None:
        super().__init__(message)


class ProviderNotConfiguredError(ProviderError):
    """Raised when a live provider is requested but no vendor/credentials exist."""

    def __init__(self, message: str = "Live social provider is not configured") -> None:
        super().__init__(message)


class ProviderAuthError(ProviderError):
    """Raised when the vendor rejects our credentials (401/403)."""

    def __init__(self, message: str = "Social provider authentication failed") -> None:
        super().__init__(message)


class ProviderRateLimitedError(ProviderError):
    """Raised when the vendor rate-limits us (429) and retries are exhausted."""

    def __init__(self, message: str = "Social provider rate limit exceeded") -> None:
        super().__init__(message)


class ProviderUnavailableError(ProviderError):
    """Raised when the vendor times out / is unreachable / returns 5xx after retries."""

    def __init__(
        self, message: str = "Social provider is temporarily unavailable"
    ) -> None:
        super().__init__(message)


class ProviderDataError(ProviderError):
    """Raised when the vendor's response cannot be mapped to the expected shape."""

    def __init__(self, message: str = "Social provider returned unusable data") -> None:
        super().__init__(message)
