"""Tests for shared utilities."""
from django.test import SimpleTestCase

from apps.common.utils import extract_youtube_id, generate_code


class YouTubeExtractionTests(SimpleTestCase):
    def test_extracts_from_all_url_forms(self):
        cases = {
            "https://youtu.be/dQw4w9WgXcQ": "dQw4w9WgXcQ",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ": "dQw4w9WgXcQ",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30s": "dQw4w9WgXcQ",
            "https://www.youtube.com/embed/dQw4w9WgXcQ": "dQw4w9WgXcQ",
            "https://www.youtube.com/shorts/dQw4w9WgXcQ": "dQw4w9WgXcQ",
            "dQw4w9WgXcQ": "dQw4w9WgXcQ",
        }
        for url, expected in cases.items():
            self.assertEqual(extract_youtube_id(url), expected, msg=url)

    def test_returns_none_for_invalid(self):
        self.assertIsNone(extract_youtube_id("https://example.com/watch?v=abc"))
        self.assertIsNone(extract_youtube_id(""))
        self.assertIsNone(extract_youtube_id("not a url"))

    def test_generate_code_shape(self):
        code = generate_code(prefix="ORD-", length=8)
        self.assertTrue(code.startswith("ORD-"))
        self.assertEqual(len(code), 12)
