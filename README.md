# path-maximum-length-tools

Validates that a file path fits within the maximum length allowed by a given
filesystem before you hand it to an API that would otherwise fail with a
platform-specific error.

```python
from path_maximum_length_tools import validate_path, assert_valid_path

result = validate_path("C:/Users/me/project/data.csv", platform="windows")
if not result.ok:
    print(result.reason())
    # path of length 275 exceeds windows limit of 260 by 15 character(s)

# Or let it raise when you know an over-long path is a bug:
assert_valid_path("short/path.txt", platform="linux")
```

## Why this exists

Every filesystem has a maximum path length, and every one of them reports a
violation differently: Windows returns a generic "path too long" error,
Linux returns `ENAMETOOLONG` from whichever syscall happened to notice, and
macOS is happy until it is not. By the time the error surfaces, the caller is
deep inside a loop that has already created half a directory tree.

This library moves the check to the front of the operation. It is a pure
function over the path string: no filesystem access, no `os.path` calls that
could block, and no dependency on the platform it is running on. That last
point is the trade-off. The platform is a required argument rather than a
`sys.platform` lookup, so a build script that must also run on Windows can
validate against the Windows limit while executing on Linux. The cost is one
extra argument at every call site.

## What counts as the length

Length is measured in **characters** of the path string, not encoded bytes.
A path of ten accented letters reports a length of ten, not the twenty bytes
its UTF-8 encoding would occupy. This matches the code-unit counting that the
filesystem APIs themselves perform, and it keeps the library free of any
encoding assumptions.

## The awkward edge

The path is measured exactly as you pass it. A relative path like
`"data.csv"` is short, but the absolute path it resolves to may not be. If
you hold a relative path, resolve it against the directory you will actually
use before validating, otherwise the check is measuring the wrong string.

## API

The package exports six names:

- `Limit` — frozen dataclass with `name` and `max_length`. Rejects an empty
  name or a non-positive `max_length` at construction.
- `ValidationResult` — frozen dataclass with `path`, `limit`, and `length`,
  plus `ok`, `overflow`, and `reason()`.
- `DEFAULT_LIMITS` — dict mapping `"windows"`, `"macos"`, and `"linux"` to
  their default `Limit` objects (260, 1024, and 4096 characters).
- `limit_for(platform)` — case-insensitive lookup into `DEFAULT_LIMITS`.
  Raises `KeyError` for unknown platforms instead of guessing.
- `validate_path(path, platform="linux")` — returns a `ValidationResult`.
  Raises `TypeError` for a non-string path, `KeyError` for an unknown
  platform. An over-long path is a return value, not an exception.
- `assert_valid_path(path, platform="linux")` — same as `validate_path`,
  but raises `ValueError` when the path is too long and returns the result
  on success.

The `core` submodule additionally exposes `validate_against(path, limit)` for
validating against an explicit `Limit` that is not in `DEFAULT_LIMITS`.

## Running the tests

```
PYTHONPATH=src python -m unittest discover -s tests
```

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

