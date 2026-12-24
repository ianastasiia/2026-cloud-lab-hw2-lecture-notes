import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from urllib.parse import urlencode

from app.web.main import handler


def make_event(method, path, form=None):
    return {
        "httpMethod": method,
        "path": path,
        "body": urlencode(form or {}),
        "isBase64Encoded": False,
    }


class WebTests(unittest.TestCase):

    def test_index(self):
        result = handler(
            make_event("GET", "/"),
            None,
        )

        self.assertEqual(
            result["statusCode"], 200
        )

        self.assertIn(
            "Создайте конспект лекции",
            result["body"],
        )

    @patch("app.web.main.database.create_job")
    def test_empty_title(self, create_job):
        result = handler(
            make_event("POST", "/jobs", {
                "title": "",
                "video_url": "https://disk.yandex.ru/d/test",
            }),
            None,
        )

        self.assertEqual(
            result["statusCode"], 400
        )

        create_job.assert_not_called()

    @patch("app.web.main.database.create_job")
    def test_empty_url(self, create_job):
        result = handler(
            make_event("POST", "/jobs", {
                "title": "Лекция",
                "video_url": "",
            }),
            None,
        )

        self.assertEqual(
            result["statusCode"], 400
        )

        create_job.assert_not_called()

    @patch("app.web.main.queue.send_job")
    @patch("app.web.main.database.create_job")
    def test_create_job(self, create_job, send_job):
        create_job.return_value = "test-job"

        result = handler(
            make_event("POST", "/jobs", {
                "title": "Лекция",
                "video_url": "invalid-url",
            }),
            None,
        )

        self.assertEqual(
            result["statusCode"], 303
        )

        self.assertEqual(
            result["headers"]["Location"],
            "/jobs",
        )

        create_job.assert_called_once_with(
            "Лекция",
            "invalid-url",
        )

        send_job.assert_called_once_with(
            "test-job",
            "VALIDATE_AND_PREPARE",
        )

    @patch("app.web.main.database.list_jobs")
    def test_jobs(self, list_jobs):
        list_jobs.return_value = [{
            "job_id": "test-job",
            "created_at": datetime.now(timezone.utc),
            "title": "ВвОТ: Лекция № 1",
            "video_url": "invalid-url",
            "status": "ERROR",
            "error_message": "Некорректная ссылка",
        }]

        result = handler(
            make_event("GET", "/jobs"),
            None,
        )

        self.assertEqual(
            result["statusCode"], 200
        )

        self.assertIn(
            "ВвОТ: Лекция № 1",
            result["body"],
        )

        self.assertIn(
            "Некорректная ссылка",
            result["body"],
        )

        self.assertNotIn(
            "Скачать PDF",
            result["body"],
        )

    @patch("app.web.main.storage.create_download_url")
    @patch("app.web.main.database.get_job")
    def test_download(self, get_job, create_url):
        job_id = "12345678-1234-1234-1234-123456789abc"

        get_job.return_value = {
            "status": "COMPLETED",
            "pdf_key": f"results/{job_id}.pdf",
        }

        create_url.return_value = (
            "https://storage.yandexcloud.net/test"
        )

        result = handler(
            make_event(
                "GET",
                f"/jobs/{job_id}/download",
            ),
            None,
        )

        self.assertEqual(
            result["statusCode"], 303
        )

        create_url.assert_called_once_with(
            f"results/{job_id}.pdf",
            job_id,
        )

    def test_not_found(self):
        result = handler(
            make_event("GET", "/unknown"),
            None,
        )

        self.assertEqual(
            result["statusCode"], 404
        )
if __name__ == "main":
    unittest.main()
