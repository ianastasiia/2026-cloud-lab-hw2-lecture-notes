import unittest
from unittest.mock import patch
from datetime import datetime, timezone

from app.worker.main import app, process_message
from app.worker.errors import PermanentJobError


class WorkerTests(unittest.TestCase):

    def test_health(self):
        client = app.test_client()
        result = client.get("/health")

        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            result.get_json(),
            {"status": "ok"},
        )

    @patch("app.worker.main.database.get_job")
    @patch("app.worker.main.database.acquire_job")
    def test_completed_job(self, acquire, get_job):
        acquire.return_value = None

        get_job.return_value = {
            "status": "COMPLETED",
            "stage": "FINISHED",
        }

        process_message({
            "job_id": "test-job",
            "stage": "GENERATE",
        })

        acquire.assert_called_once()

    @patch("app.worker.main.database.release_job")
    @patch("app.worker.main.queue.send_job")
    @patch("app.worker.main.database.update_job")
    @patch("app.worker.main.STAGE_HANDLERS")
    @patch("app.worker.main.database.acquire_job")
    def test_stage_transition(
        self, acquire, handlers, update, send, release
    ):
        acquire.return_value = {
            "job_id": "test-job",
            "created_at": datetime.now(timezone.utc),
        }

        handlers.get.return_value.return_value = (
            "TRANSCRIBE", 15
        )

        process_message({
            "job_id": "test-job",
            "stage": "VALIDATE_AND_PREPARE",
        })

        update.assert_called_once_with(
            "test-job",
            stage="TRANSCRIBE",
            attempts=0,
        )

        send.assert_called_once_with(
            "test-job",
            "TRANSCRIBE",
            delay=15,
        )

        release.assert_called_once()

    @patch("app.worker.main.database.release_job")
    @patch("app.worker.main.finish_error")
    @patch("app.worker.main.STAGE_HANDLERS")
    @patch("app.worker.main.database.acquire_job")
    def test_permanent_error(
        self, acquire, handlers, fail, release
    ):
        acquire.return_value = {
            "job_id": "test-job",
            "created_at": datetime.now(timezone.utc),
        }

        handlers.get.return_value.side_effect = (
            PermanentJobError("Некорректная ссылка.")
        )

        process_message({
            "job_id": "test-job",
            "stage": "VALIDATE_AND_PREPARE",
        })

        fail.assert_called_once_with(
            "test-job",
            "Некорректная ссылка.",
        )

        release.assert_called_once()
