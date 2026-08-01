"""Security primitives — password hashing (bcrypt via passlib).

Cross-cutting utilities used by the authentication use cases. No business logic
and no framework dependencies, so they are trivial to unit-test.
"""

from passlib.context import CryptContext

# CryptContext manages one or more hashing schemes. bcrypt is the active scheme;
# deprecated="auto" lets us introduce a stronger scheme later and transparently
# re-hash old passwords on the next successful login (see needs_rehash).
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Return a salted bcrypt hash of a plaintext password.

    A fresh random salt is generated per call, so hashing the same password
    twice yields two different hashes.
    """
    return _pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Return True if the plaintext password matches the stored hash."""
    return _pwd_context.verify(plain_password, password_hash)


def needs_rehash(password_hash: str) -> bool:
    """Return True if the stored hash should be upgraded.

    Useful when the bcrypt cost factor or hashing scheme changes: after a
    successful login you can re-hash and store the stronger hash.
    """
    return _pwd_context.needs_update(password_hash)
