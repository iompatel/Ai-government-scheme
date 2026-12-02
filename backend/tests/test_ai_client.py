import os
import unittest
from unittest.mock import Mock, patch

import requests

# Never let this unit suite make a real model request.
os.environ["GEMINI_API_KEY"] = ""
os.environ["RATE_LIMIT_ENABLED"] = "0"
os.environ["DATABASE_URL"] = "sqlite:///./yojanamitra-test.db"

from app import ai_client
from app.extractor import _normalise_gemini_facts


class TestAIClient(unittest.TestCase):
    @patch("app.ai_client.requests.post")
    def test_json_request_is_bounded_and_key_is_not_in_url(self, post):
        response = Mock(ok=True)
        response.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": '{"state_code":"GJ"}'}]}}]
        }
        post.return_value = response

        with patch.object(ai_client, "GEMINI_API_KEY", "top-secret"):
            result = ai_client.generate_json("extract this")

        self.assertEqual(result, {"state_code": "GJ"})
        _, kwargs = post.call_args
        self.assertNotIn("top-secret", post.call_args.args[0])
        self.assertEqual(kwargs["headers"]["x-goog-api-key"], "top-secret")
        self.assertEqual(
            kwargs["timeout"],
            (ai_client.GEMINI_CONNECT_TIMEOUT_S, ai_client.GEMINI_READ_TIMEOUT_S),
        )
        self.assertEqual(
            kwargs["json"]["generationConfig"]["responseMimeType"], "application/json"
        )

    @patch("app.ai_client.requests.post", side_effect=requests.Timeout("slow"))
    def test_timeout_becomes_safe_fallback_error(self, post):
        with patch.object(ai_client, "GEMINI_API_KEY", "top-secret"):
            with self.assertRaises(ai_client.GeminiError) as raised:
                ai_client.generate_text("hello")
        self.assertNotIn("top-secret", str(raised.exception))

    def test_model_facts_are_constrained_to_closed_contract(self):
        facts = _normalise_gemini_facts({
            "land_holding": "3.5",
            "land_unit": "VIGHA",
            "state_code": "gj",
            "social_category": "student",  # invalid, never infer ST
            "is_income_tax_payer": "false",  # strings are not trusted as booleans
            "invented_key": "invented-value",
        })
        self.assertEqual(facts["land_holding"], 3.5)
        self.assertEqual(facts["land_unit"], "vigha")
        self.assertEqual(facts["state_code"], "GJ")
        self.assertIsNone(facts["social_category"])
        self.assertIsNone(facts["is_income_tax_payer"])
        self.assertNotIn("invented_key", facts)


if __name__ == "__main__":
    unittest.main()
