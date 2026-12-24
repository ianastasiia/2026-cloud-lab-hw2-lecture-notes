import unittest
from unittest.mock import patch

from app.worker.disk import validate_url, get_metadata
from app.worker.errors import PermanentJobError


class DiskTests(unittest.TestCase):

    def test_valid_url(self):
        validate_url("https://disk.yandex.ru/d/example")

    def test_short_url(self):
        validate_url("https://yadi.sk/d/example")

    def test_invalid_url(self):
        with self.assertRaises(PermanentJobError):
            validate_url("invalid-url")

    def test_foreign_url(self):
        with self.assertRaises(PermanentJobError):
            validate_url("https://example.com/video.mp4")

    @patch("app.worker.disk.api_get")
    def test_valid_mp4(self, api_get):
        api_get.return_value = {
            "type": "file",
            "mime_type": "video/mp4",
            "name": "lecture.mp4",
        }

        result = get_metadata(
            "https://disk.yandex.ru/d/example"
        )

        self.assertEqual(
            result["mime_type"],
            "video/mp4",
        )

    @patch("app.worker.disk.api_get")
    def test_invalid_mime_type(self, api_get):
        api_get.return_value = {
            "type": "file",
            "mime_type": "application/pdf",
        }

        with self.assertRaises(PermanentJobError):
            get_metadata(
                "https://disk.yandex.ru/d/example"
            )

    @patch("app.worker.disk.api_get")
    def test_directory(self, api_get):
        api_get.return_value = {
            "type": "dir",
        }

        with self.assertRaises(PermanentJobError):
            get_metadata(
                "https://disk.yandex.ru/d/example"
            )
