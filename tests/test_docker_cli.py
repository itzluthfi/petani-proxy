"""Regression guard: the Dockerfile CMD must stay parseable by main.py's argparse."""
import json
import os
import re
import subprocess
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCKERFILE = os.path.join(REPO_ROOT, "Dockerfile")


class TestDockerCli(unittest.TestCase):
    def _cmd_args(self):
        with open(DOCKERFILE, encoding="utf-8") as f:
            match = re.search(r"^CMD\s+(\[.*\])\s*$", f.read(), re.MULTILINE)
        self.assertIsNotNone(match, "Dockerfile has no JSON-array CMD")
        return json.loads(match.group(1))[1:]  # drop "python"; keep main.py + flags

    def test_dockerfile_cmd_flags_are_valid(self):
        result = subprocess.run(
            [sys.executable] + self._cmd_args() + ["--version"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])

    def test_legacy_undefined_flags_stay_rejected(self):
        result = subprocess.run(
            [sys.executable, "main.py", "--gateway", "--port", "8888", "--background", "--version"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 2, "undefined legacy flags must not be silently accepted")


if __name__ == "__main__":
    unittest.main()
