"""Authentication use cases.

Orchestrates the domain, the repository port, and security primitives. Contains
NO framework or database code — it depends only on abstractions, so it can be
unit-tested with a fake repository. JWT creation lives in the API layer, so the
application layer stays free of transport concerns.
"""

from app.application.interfaces.user_repository import UserRepository
from app.core.security import hash_password, verify_password
from app.domain.entities.user import User
from app.domain.exceptions import EmailAlreadyExistsError, InvalidCredentialsError

# Precomputed hash used to keep failed-login timing constant even when the email
# does not exist, mitigating user enumeration via response-time differences.
_DUMMY_PASSWORD_HASH = hash_password("insightpulse-dummy-password")


class AuthService:
    """Groups the authentication use cases (register, authenticate)."""

    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def register(self, *, full_name: str, email: str, password: str) -> User:
        """Register a new user.

        Steps: normalize email -> reject duplicates -> hash password -> persist.
        Raises EmailAlreadyExistsError if the email is already registered.
        """
        normalized_email = email.strip().lower()

        if self._users.get_by_email(normalized_email) is not None:
            raise EmailAlreadyExistsError(normalized_email)

        user = User(
            full_name=full_name.strip(),
            email=normalized_email,
            password_hash=hash_password(password),
        )
        return self._users.add(user)

    def authenticate(self, *, email: str, password: str) -> User:
        """Verify credentials and return the user.

        Raises InvalidCredentialsError for an unknown email, a wrong password,
        or an inactive account (same error for all three, on purpose).
        """
        normalized_email = email.strip().lower()
        user = self._users.get_by_email(normalized_email)

        if user is None:
            # Verify against a dummy hash so a missing user costs the same time
            # as a wrong password (anti-enumeration).
            verify_password(password, _DUMMY_PASSWORD_HASH)
            raise InvalidCredentialsError()

        if not verify_password(password, user.password_hash):
            raise InvalidCredentialsError()

        if not user.is_active:
            raise InvalidCredentialsError()

        return user
