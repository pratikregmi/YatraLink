"""Single source of truth for password strength rules."""

PASSWORD_MIN_LENGTH = 8
PASSWORD_SPECIAL_CHARACTERS = '!@#$%^&*()_+-=[]{}|;:,.<>?~'


def password_policy_error(password: str) -> str | None:
    """Return a user-facing message if the password is too weak, otherwise None."""
    if len(password) < PASSWORD_MIN_LENGTH:
        return f'Password must be at least {PASSWORD_MIN_LENGTH} characters long'
    if not any(char.isupper() for char in password):
        return 'Password must contain at least one uppercase letter'
    if not any(char.isdigit() for char in password):
        return 'Password must contain at least one number'
    if not any(char in PASSWORD_SPECIAL_CHARACTERS for char in password):
        return 'Password must contain at least one special character'
    return None


def validate_password_strength(password: str) -> str:
    """Pydantic-friendly validator: raise ValueError for weak passwords."""
    error = password_policy_error(password)
    if error is not None:
        raise ValueError(error)
    return password
