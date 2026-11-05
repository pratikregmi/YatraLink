"""Password hashing adapters used by the application layer."""

import bcrypt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError


_argon2_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Create a new Argon2id password hash."""
    return _argon2_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify Argon2id hashes and legacy bcrypt hashes during migration."""
    if password_hash.startswith('$argon2'):
        try:
            return _argon2_hasher.verify(password_hash, plain_password)
        except (InvalidHashError, VerifyMismatchError):
            return False

    if password_hash.startswith(('$2a$', '$2b$', '$2y$')):
        return bcrypt.checkpw(plain_password.encode('utf-8'), password_hash.encode('utf-8'))

    return False
