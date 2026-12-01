import unittest

from path_maximum_length_tools import (
    DEFAULT_LIMITS,
    Limit,
    ValidationResult,
    assert_valid_path,
    limit_for,
    validate_path,
)
from path_maximum_length_tools.core import validate_against


class LimitTests(unittest.TestCase):
    def test_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            Limit(name="", max_length=10)

    def test_rejects_non_positive_max_length(self):
        with self.assertRaises(ValueError):
            Limit(name="x", max_length=0)
        with self.assertRaises(ValueError):
            Limit(name="x", max_length=-1)

    def test_is_hashable_and_comparable(self):
        a = Limit(name="linux", max_length=4096)
        b = Limit(name="linux", max_length=4096)
        self.assertEqual(a, b)
        self.assertEqual(hash(a), hash(b))
        self.assertEqual(len({a, b}), 1)


class LimitForTests(unittest.TestCase):
    def test_known_platforms(self):
        for key in DEFAULT_LIMITS:
            self.assertEqual(limit_for(key), DEFAULT_LIMITS[key])

    def test_is_case_insensitive_and_trims(self):
        self.assertEqual(limit_for("  WINDOWS "), DEFAULT_LIMITS["windows"])
        self.assertEqual(limit_for("MacOS"), DEFAULT_LIMITS["macos"])

    def test_unknown_platform_raises_key_error(self):
        with self.assertRaises(KeyError) as ctx:
            limit_for("plan9")
        self.assertIn("plan9", str(ctx.exception))


class ValidatePathTests(unittest.TestCase):
    def test_empty_path_is_valid(self):
        result = validate_path("", platform="linux")
        self.assertTrue(result.ok)
        self.assertEqual(result.length, 0)
        self.assertEqual(result.overflow, 0)

    def test_exactly_at_limit_is_valid(self):
        limit = limit_for("windows")
        path = "a" * limit.max_length
        result = validate_path(path, platform="windows")
        self.assertTrue(result.ok)
        self.assertEqual(result.length, limit.max_length)
        self.assertEqual(result.overflow, 0)

    def test_one_over_limit_is_invalid(self):
        limit = limit_for("windows")
        path = "a" * (limit.max_length + 1)
        result = validate_path(path, platform="windows")
        self.assertFalse(result.ok)
        self.assertEqual(result.length, limit.max_length + 1)
        self.assertEqual(result.overflow, 1)

    def test_overflow_is_positive_for_long_paths(self):
        limit = limit_for("macos")
        path = "x" * (limit.max_length + 17)
        result = validate_path(path, platform="macos")
        self.assertEqual(result.overflow, 17)

    def test_reason_mentions_lengths(self):
        limit = limit_for("linux")
        too_long = "x" * (limit.max_length + 3)
        result = validate_path(too_long, platform="linux")
        text = result.reason()
        self.assertIn(str(result.length), text)
        self.assertIn(str(limit.max_length), text)
        self.assertIn("linux", text)

    def test_reason_for_valid_path_has_no_overflow_wording(self):
        result = validate_path("short", platform="linux")
        self.assertNotIn("exceeds", result.reason())

    def test_non_string_path_raises_type_error(self):
        with self.assertRaises(TypeError):
            validate_path(None, platform="linux")
        with self.assertRaises(TypeError):
            validate_path(123, platform="linux")

    def test_unknown_platform_propagates_key_error(self):
        with self.assertRaises(KeyError):
            validate_path("x", platform="beos")

    def test_result_carries_the_original_path(self):
        path = "some/relative/path"
        result = validate_path(path, platform="linux")
        self.assertIsInstance(result, ValidationResult)
        self.assertEqual(result.path, path)

    def test_length_counts_characters_not_encoded_bytes(self):
        # The implementation deliberately measures characters.  A path made of
        # multi-byte characters must report the character count, not the byte
        # count that ``encode()`` would produce.
        path = "\u00e9" * 10
        result = validate_path(path, platform="linux")
        self.assertEqual(result.length, 10)
        self.assertNotEqual(result.length, len(path.encode("utf-8")))


class ValidateAgainstTests(unittest.TestCase):
    def test_explicit_limit_is_honoured(self):
        limit = Limit(name="strict", max_length=5)
        self.assertTrue(validate_against("12345", limit).ok)
        self.assertFalse(validate_against("123456", limit).ok)

    def test_non_limit_raises_type_error(self):
        with self.assertRaises(TypeError):
            validate_against("x", "linux")

    def test_non_string_path_raises_type_error(self):
        with self.assertRaises(TypeError):
            validate_against(b"x", Limit(name="strict", max_length=5))


class AssertValidPathTests(unittest.TestCase):
    def test_returns_result_on_success(self):
        result = assert_valid_path("short", platform="linux")
        self.assertIsInstance(result, ValidationResult)
        self.assertTrue(result.ok)

    def test_raises_value_error_when_too_long(self):
        limit = limit_for("windows")
        path = "a" * (limit.max_length + 1)
        with self.assertRaises(ValueError) as ctx:
            assert_valid_path(path, platform="windows")
        self.assertIn("windows", str(ctx.exception))

    def test_type_error_still_propagates(self):
        with self.assertRaises(TypeError):
            assert_valid_path(None, platform="linux")


if __name__ == "__main__":
    unittest.main()
