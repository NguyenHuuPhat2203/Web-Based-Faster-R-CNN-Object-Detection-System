"""bcrypt password hashing."""

from __future__ import annotations

import functools
import secrets

import bcrypt

# bcrypt only hashes the first 72 bytes; newer releases raise on longer input.
BCRYPT_MAX_PASSWORD_BYTES = 72


class BcryptPasswordHasher:
    """Hash and verify passwords with bcrypt."""

    def hash(self, password: str) -> str:
        """Hash a plaintext password.

        Raises:
            ValueError: If the password exceeds the bcrypt 72-byte limit.
        """
        encoded = password.encode()
        if len(encoded) > BCRYPT_MAX_PASSWORD_BYTES:
            raise ValueError("Password exceeds 72 bytes")
        return bcrypt.hashpw(encoded, bcrypt.gensalt()).decode()

    def verify(self, plain: str, hashed: str) -> bool:
        """Return whether ``plain`` matches the bcrypt hash ``hashed``."""
        encoded = plain.encode()
        if len(encoded) > BCRYPT_MAX_PASSWORD_BYTES:
            return False
        try:
            return bcrypt.checkpw(encoded, hashed.encode())
        except ValueError:
            return False

    def burn(self, plain: str) -> None:
        """Spend one verification so unknown accounts cost the same as known."""
        self.verify(plain, _dummy_hash())


@functools.cache
def _dummy_hash() -> str:
    """Return a throwaway bcrypt hash used to equalize login timing."""
    return BcryptPasswordHasher().hash(secrets.token_urlsafe(16))
