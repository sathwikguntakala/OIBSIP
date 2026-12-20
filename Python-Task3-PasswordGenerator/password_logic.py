"""
Password generation and strength logic.

This module is deliberately free of any GUI or clipboard code so that it can be
unit tested in isolation. All randomness comes from the :mod:`secrets` module,
which is designed for cryptographic / security-sensitive use (unlike
:mod:`random`).

Author: Sathwik Guntakala
"""

import secrets
import string

# --------------------------------------------------------------------------- #
# Character sets
# --------------------------------------------------------------------------- #

MIN_LENGTH = 8

UPPERCASE = string.ascii_uppercase
LOWERCASE = string.ascii_lowercase
DIGITS = string.digits
SYMBOLS = "!@#$%^&*()-_=+[]{}|;:,.<>?/"

# Characters that are easy to confuse with one another.
AMBIGUOUS = set("0Ol1I")

# Stable identifiers for the four character types.
TYPE_ORDER = ("uppercase", "lowercase", "digits", "symbols")
_BASE_POOLS = {
    "uppercase": UPPERCASE,
    "lowercase": LOWERCASE,
    "digits": DIGITS,
    "symbols": SYMBOLS,
}


class PasswordCriteriaError(ValueError):
    """Raised when the requested criteria cannot produce a valid password."""


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _secure_shuffle(items):
    """In-place Fisher-Yates shuffle driven by secrets.randbelow."""
    for i in range(len(items) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        items[i], items[j] = items[j], items[i]


def build_pools(use_upper, use_lower, use_digits, use_symbols,
                exclude_ambiguous=False):
    """Return a list of (type_name, characters) for each selected type.

    Ambiguous characters are stripped from every pool when
    ``exclude_ambiguous`` is true.
    """
    selected = {
        "uppercase": use_upper,
        "lowercase": use_lower,
        "digits": use_digits,
        "symbols": use_symbols,
    }
    pools = []
    for name in TYPE_ORDER:
        if not selected[name]:
            continue
        chars = _BASE_POOLS[name]
        if exclude_ambiguous:
            chars = "".join(c for c in chars if c not in AMBIGUOUS)
        if chars:  # never empty for our sets, but guard anyway
            pools.append((name, chars))
    return pools


# --------------------------------------------------------------------------- #
# Generation
# --------------------------------------------------------------------------- #

def generate_password(length, use_upper=False, use_lower=False,
                      use_digits=False, use_symbols=False,
                      exclude_ambiguous=False):
    """Generate a cryptographically random password meeting the criteria.

    Guarantees at least one character from every selected type. Raises
    :class:`PasswordCriteriaError` if the criteria are invalid.
    """
    if isinstance(length, bool) or not isinstance(length, int):
        raise PasswordCriteriaError("Length must be a whole number.")
    if length < MIN_LENGTH:
        raise PasswordCriteriaError(f"Length must be at least {MIN_LENGTH}.")

    pools = build_pools(use_upper, use_lower, use_digits, use_symbols,
                        exclude_ambiguous)
    if len(pools) < 2:
        raise PasswordCriteriaError("Select at least two character types.")
    if length < len(pools):
        raise PasswordCriteriaError(
            "Length is too short to include every selected type."
        )

    # One guaranteed character from each selected type...
    chars = [secrets.choice(pool) for _, pool in pools]
    # ...then fill the rest from the combined pool.
    combined = "".join(pool for _, pool in pools)
    chars.extend(secrets.choice(combined) for _ in range(length - len(chars)))

    _secure_shuffle(chars)
    return "".join(chars)


# --------------------------------------------------------------------------- #
# Strength
# --------------------------------------------------------------------------- #

def _char_classes(password):
    """Return how many distinct character classes the password uses (0-4)."""
    has_upper = any(c in UPPERCASE for c in password)
    has_lower = any(c in LOWERCASE for c in password)
    has_digit = any(c in DIGITS for c in password)
    has_symbol = any(not c.isalnum() for c in password)
    return sum((has_upper, has_lower, has_digit, has_symbol))


def password_strength(password):
    """Classify a password as Weak / Medium / Strong.

    Returns a tuple ``(label, percent)`` where ``percent`` (0-100) is suitable
    for driving a progress bar. The score combines length and character
    diversity.
    """
    length = len(password)

    if length < 8:
        length_points = 0
    elif length < 12:
        length_points = 1
    elif length < 16:
        length_points = 2
    else:
        length_points = 3

    diversity_points = max(0, _char_classes(password) - 1)  # 0-3
    total = length_points + diversity_points  # 0-6

    if total <= 2:
        label = "Weak"
    elif total <= 4:
        label = "Medium"
    else:
        label = "Strong"

    percent = round(total / 6 * 100)
    return label, percent
