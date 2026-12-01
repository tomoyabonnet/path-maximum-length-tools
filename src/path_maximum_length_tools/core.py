"""Validate that a path is within the maximum length for its filesystem.

Design decisions worth calling out:

*   Length is measured in *characters* of the path string, not encoded bytes.
    On every platform we target, the filesystem APIs that reject over-long
    paths count code units of the native string type, so a character count is
    the closest dependency-free approximation.  Byte length is deliberately
    not offered: a caller who needs it can ``len(path.encode())`` themselves.
*   The platform is chosen by the caller, not sniffed from ``sys.platform``.
    Tests must be deterministic, and a validator that silently changes meaning
    when imported on a different machine is a footgun.
*   ``validate_path`` never raises for an over-long path.  It returns a result
    object.  Raising is the job of ``assert_valid_path``, which lets callers
    decide whether a problem is fatal or merely something to log.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Limit:
    """A filesystem-specific maximum path length.

    Attributes:
        name: Human-readable identifier for the limit.
        max_length: Maximum number of characters allowed in a path.
    """

    name: str
    max_length: int

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Limit.name must be a non-empty string")
        if self.max_length <= 0:
            raise ValueError("Limit.max_length must be positive")


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating a single path against a single limit.

    Attributes:
        path: The path that was checked, unchanged.
        limit: The limit it was checked against.
        length: Character count of ``path``.
    """

    path: str
    limit: Limit
    length: int

    @property
    def ok(self) -> bool:
        """True when the path fits within the limit."""
        return self.length <= self.limit.max_length

    @property
    def overflow(self) -> int:
        """Characters by which the path exceeds the limit (0 when it fits)."""
        return max(0, self.length - self.limit.max_length)

    def reason(self) -> str:
        """Human-readable explanation suitable for logs and error messages."""
        if self.ok:
            return (
                f"path of length {self.length} fits within "
                f"{self.limit.name} limit of {self.limit.max_length}"
            )
        return (
            f"path of length {self.length} exceeds "
            f"{self.limit.name} limit of {self.limit.max_length} "
            f"by {self.overflow} character(s)"
        )


#: Limits we ship by default.  These are the documented maxima for the
#: filesystems, not the values after any per-process configuration such as
#: ``LongPathsEnabled`` on Windows or ``NAME_MAX`` tuning on Linux.
DEFAULT_LIMITS: dict[str, Limit] = {
    "windows": Limit(name="windows", max_length=260),
    "macos": Limit(name="macos", max_length=1024),
    "linux": Limit(name="linux", max_length=4096),
}


def limit_for(platform: str) -> Limit:
    """Return the default :class:`Limit` for ``platform``.

    ``platform`` is matched case-insensitively.  Unknown platforms raise
    ``KeyError`` rather than falling back to a guess, because guessing is how
    a path that works on the developer's machine breaks on the server.
    """
    key = platform.strip().lower()
    try:
        return DEFAULT_LIMITS[key]
    except KeyError:
        known = ", ".join(sorted(DEFAULT_LIMITS))
        raise KeyError(f"unknown platform {platform!r}; known platforms: {known}") from None


def validate_path(path: str, platform: str = "linux") -> ValidationResult:
    """Validate ``path`` against the default limit for ``platform``.

    The path is measured as-is: no normalisation, no expansion of ``~``, and
    no joining with a current directory.  Callers that hold a relative path
    should resolve it first, because a relative path can be short while the
    absolute path it resolves to is not.

    Raises ``TypeError`` if ``path`` is not a string.  Over-long paths are a
    normal return value, not an exception.
    """
    if not isinstance(path, str):
        raise TypeError(f"path must be a str, got {type(path).__name__}")
    return validate_against(path, limit_for(platform))


def validate_against(path: str, limit: Limit) -> ValidationResult:
    """Validate ``path`` against an explicit :class:`Limit`.

    This is the escape hatch for filesystems that do not appear in
    :data:`DEFAULT_LIMITS`, or for callers who need a stricter limit than the
    platform default (for example, a build system that must also run on
    Windows).
    """
    if not isinstance(path, str):
        raise TypeError(f"path must be a str, got {type(path).__name__}")
    if not isinstance(limit, Limit):
        raise TypeError(f"limit must be a Limit, got {type(limit).__name__}")
    return ValidationResult(path=path, limit=limit, length=len(path))


def assert_valid_path(path: str, platform: str = "linux") -> ValidationResult:
    """Validate ``path`` and raise ``ValueError`` if it is too long.

    Returns the :class:`ValidationResult` on success so the caller can still
    inspect the measured length without re-computing it.
    """
    result = validate_path(path, platform=platform)
    if not result.ok:
        raise ValueError(result.reason())
    return result
