import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _duration_seconds(text: str) -> int:
    units = {"h": 3600, "m": 60, "s": 1}
    return sum(int(n) * units[u] for n, u in re.findall(r"(\d+)([hms])", text))


@unittest.skipUnless(shutil.which("docker"), "docker CLI not available")
class TestComposeProductionDefaults(unittest.TestCase):
    """Guards the production contract of docker-compose.yml (defaults, ignoring local .env overrides)."""

    @classmethod
    def setUpClass(cls):
        with tempfile.NamedTemporaryFile("w", suffix=".env") as empty_env:
            result = subprocess.run(
                [
                    "docker", "compose",
                    "--env-file", empty_env.name,
                    "-f", str(ROOT / "docker-compose.yml"),
                    "config", "--format", "json",
                ],
                cwd=ROOT, capture_output=True, text=True,
            )
        if result.returncode != 0:
            raise unittest.SkipTest(f"docker compose config failed: {result.stderr.strip()[:300]}")
        cls.cfg = json.loads(result.stdout)["services"]["petaniproxy"]

    def test_logs_are_bounded_and_compressed(self):
        logging = self.cfg["logging"]
        self.assertEqual(logging["driver"], "json-file")
        self.assertEqual(logging["options"]["max-size"], "3m")
        self.assertEqual(logging["options"]["max-file"], "3")
        self.assertEqual(logging["options"]["compress"], "true")

    def test_service_cannot_escalate_privileges(self):
        self.assertIn("no-new-privileges:true", self.cfg["security_opt"])
        self.assertEqual(self.cfg["cap_drop"], ["ALL"])
        self.assertTrue(self.cfg["init"])
        self.assertNotEqual(self.cfg["user"].split(":")[0], "0")

    def test_healthcheck_survives_slow_first_harvest(self):
        self.assertGreaterEqual(_duration_seconds(self.cfg["healthcheck"]["start_period"]), 120)
        self.assertEqual(self.cfg["healthcheck"]["retries"], 3)

    def test_restart_and_graceful_stop(self):
        self.assertEqual(self.cfg["restart"], "unless-stopped")
        self.assertGreaterEqual(_duration_seconds(self.cfg["stop_grace_period"]), 10)

    def test_resource_limits_are_set(self):
        limits = self.cfg["deploy"]["resources"]["limits"]
        self.assertGreaterEqual(int(limits["memory"]), 256 * 1024 * 1024)
        self.assertGreaterEqual(float(limits["cpus"]), 0.5)

    def test_proxy_port_is_loopback_by_default(self):
        self.assertEqual(self.cfg["ports"][0]["host_ip"], "127.0.0.1")

    def test_daemon_tuning_reaches_container(self):
        env = self.cfg["environment"]
        for key in ("MAX_LATENCY_MS", "AUTO_HEALER_INTERVAL", "MIN_HEALTHY_COUNT"):
            self.assertIn(key, env)
            self.assertGreater(int(env[key]), 0)


if __name__ == "__main__":
    unittest.main()
