import unittest
from unittest.mock import patch

from app import ratelimit


class TestRateLimiting(unittest.TestCase):
    def setUp(self):
        with ratelimit._lock:
            ratelimit._windows.clear()
            ratelimit._backoff.clear()
            ratelimit._accounts_per_ip.clear()

    def test_sliding_window_limit_and_expiry(self):
        with patch.object(ratelimit, "RATE_LIMIT_ENABLED", True):
            with patch.object(ratelimit.time, "time", return_value=100.0):
                ratelimit.check_rate("public", "127.0.0.1", 2)
                ratelimit.check_rate("public", "127.0.0.1", 2)
                with self.assertRaises(ratelimit.RateLimitExceeded):
                    ratelimit.check_rate("public", "127.0.0.1", 2)
            with patch.object(ratelimit.time, "time", return_value=161.0):
                ratelimit.check_rate("public", "127.0.0.1", 2)

    def test_auth_backoff_grows_and_clears(self):
        with (
            patch.object(ratelimit, "RATE_LIMIT_ENABLED", True),
            patch.object(ratelimit, "AUTH_BACKOFF_BASE_S", 2),
            patch.object(ratelimit, "AUTH_BACKOFF_MAX_S", 8),
            patch.object(ratelimit.time, "time", return_value=100.0),
        ):
            self.assertEqual(ratelimit.register_auth_failure("user@example.in"), 2)
            self.assertEqual(ratelimit.register_auth_failure("user@example.in"), 4)
            self.assertEqual(ratelimit.register_auth_failure("user@example.in"), 8)
            self.assertGreater(ratelimit.auth_lockout_remaining("user@example.in"), 0)
            ratelimit.clear_auth_failures("user@example.in")
            self.assertEqual(ratelimit.auth_lockout_remaining("user@example.in"), 0)


if __name__ == "__main__":
    unittest.main()
