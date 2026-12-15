import os
import unittest
from unittest.mock import patch

from main import _env_int


class TestEnvInt(unittest.TestCase):
    def test_default_when_unset_or_blank(self):
        with patch.dict(os.environ, {"X_TEST_INT": "  "}):
            self.assertEqual(_env_int("X_TEST_INT", 90), 90)
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(_env_int("X_TEST_INT", 90), 90)

    def test_override_from_env(self):
        with patch.dict(os.environ, {"X_TEST_INT": "42"}):
            self.assertEqual(_env_int("X_TEST_INT", 90), 42)

    def test_malformed_value_fails_fast(self):
        with patch.dict(os.environ, {"X_TEST_INT": "abc"}):
            with self.assertRaises(SystemExit):
                _env_int("X_TEST_INT", 90)

    def test_below_minimum_fails_fast(self):
        with patch.dict(os.environ, {"X_TEST_INT": "0"}):
            with self.assertRaises(SystemExit):
                _env_int("X_TEST_INT", 90, minimum=10)


if __name__ == "__main__":
    unittest.main()
