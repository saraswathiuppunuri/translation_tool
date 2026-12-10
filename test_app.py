"""Unit tests for the Language Translation Tool Flask app."""

import unittest
from unittest.mock import MagicMock, patch

from app import app


class TranslationAppTests(unittest.TestCase):
    """Verify UI rendering, input validation, and API translation behavior."""

    def setUp(self) -> None:
        self.client = app.test_client()

    def test_home_page_renders(self) -> None:
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Language Translation Tool", resp.data)

    def test_languages_endpoint(self) -> None:
        resp = self.client.get("/api/languages")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(any(item["code"] == "en" for item in data))
        self.assertTrue(any(item["code"] == "hi" for item in data))

    def test_empty_text_returns_400(self) -> None:
        resp = self.client.post(
            "/api/translate",
            json={"text": "   ", "source_lang": "en", "target_lang": "hi"},
        )
        self.assertEqual(resp.status_code, 400)

    def test_invalid_target_language_returns_400(self) -> None:
        resp = self.client.post(
            "/api/translate",
            json={"text": "Hello", "source_lang": "en", "target_lang": "invalid"},
        )
        self.assertEqual(resp.status_code, 400)

    def test_same_language_short_circuits(self) -> None:
        resp = self.client.post(
            "/api/translate",
            json={"text": "Hello", "source_lang": "en", "target_lang": "en"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["translated_text"], "Hello")

    @patch("app._fetch_json")
    def test_google_translate_success(self, mock_fetch_json: MagicMock) -> None:
        mock_fetch_json.return_value = [[["Hola", "Hello", None, None, 10]], None, "en"]

        resp = self.client.post(
            "/api/translate",
            json={"text": "Hello", "source_lang": "auto", "target_lang": "es"},
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertEqual(payload["translated_text"], "Hola")
        self.assertEqual(payload["detected_language"], "en")
        self.assertEqual(payload["provider"], "Google Translate")

    @patch("app._fetch_json")
    def test_google_mirror_fallback(self, mock_fetch_json: MagicMock) -> None:
        mock_fetch_json.side_effect = [
            ValueError("Primary Google unavailable"),
            [["आप कैसे हैं", "en"]],
        ]

        resp = self.client.post(
            "/api/translate",
            json={"text": "how are you", "source_lang": "auto", "target_lang": "hi"},
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertEqual(payload["translated_text"], "आप कैसे हैं")
        self.assertEqual(payload["detected_language"], "en")
        self.assertEqual(payload["provider"], "Google Translate")

    @patch("app._fetch_json")
    def test_mymemory_fallback_on_google_error(self, mock_fetch_json: MagicMock) -> None:
        mock_fetch_json.side_effect = [
            ValueError("Google unavailable"),
            ValueError("Google mirror unavailable"),
            {"responseStatus": 200, "responseData": {"translatedText": "Bonjour"}},
        ]

        resp = self.client.post(
            "/api/translate",
            json={"text": "Hello", "source_lang": "en", "target_lang": "fr"},
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertEqual(payload["translated_text"], "Bonjour")
        self.assertEqual(payload["provider"], "MyMemory")

    @patch("app._fetch_json")
    def test_mymemory_skips_untranslated_echo(self, mock_fetch_json: MagicMock) -> None:
        mock_fetch_json.side_effect = [
            ValueError("Google unavailable"),
            ValueError("Google mirror unavailable"),
            {
                "responseStatus": 200,
                "responseData": {"translatedText": "how are you"},
                "matches": [{"translation": "how are you"}, {"translation": "आप कैसे हैं"}],
            },
        ]

        resp = self.client.post(
            "/api/translate",
            json={"text": "how are you", "source_lang": "en", "target_lang": "hi"},
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertEqual(payload["translated_text"], "आप कैसे हैं")
        self.assertEqual(payload["provider"], "MyMemory")


if __name__ == "__main__":
    unittest.main()
