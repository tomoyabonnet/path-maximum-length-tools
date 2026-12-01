"""Public API for path_maximum_length_tools.

Only the names below are exported.  Keeping the surface small makes it
possible to reason about the validator without reading the whole package.
"""

from .core import (
    Limit,
    ValidationResult,
    DEFAULT_LIMITS,
    limit_for,
    validate_path,
    assert_valid_path,
)

__all__ = [
    "Limit",
    "ValidationResult",
    "DEFAULT_LIMITS",
    "limit_for",
    "validate_path",
    "assert_valid_path",
]
