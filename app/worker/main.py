import json
import uuid
import logging
from datetime import timezone

from flask import Flask, request

from app.common import database, queue
from app.common.constants import *
from app.common.config import (
    MAX_ATTEMPTS,
    JOB_TIMEOUT_SECONDS,
)

from app.worker.pipeline import STAGE_HANDLERS, cleanup
from app.worker.errors import (
    PermanentJobError,
    RetryableJobError,
)

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

app = Flask(__name__)


def check_deadline(job):
    created_at = job["created_at"]

    if created_at.tzinfo is None:
        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    elapsed = (
        database.utc_now() - created_at
    ).total_seconds()

    if elapsed >= JOB_TIMEOUT_SECONDS:
        raise PermanentJobError(
            "Превышено допустимое время обработки задачи."
        )


def finish_error(job_id, message):
    cleanup(job_id)
    database.fail_job(job_id, message)


def retry_job(job, stage, message):
    job_id = job["job_id"]
    attempts = (job.get("attempts") or 0) + 1

    if attempts >= MAX_ATTEMPTS:
        finish_error(job_id, message)
        return

    database.update_job(
        job_id,
        attempts=attempts,
    )

    queue.send_job(
        job_id,
        stage,
        delay=30,
    )


def process_message(message):
    job_id = message["job_id"]
    stage = message["stage"]
    owner = str(uuid.uuid4())

    job = database.acquire_job(
        job_id,
        stage,
        owner,
    )

    if not job:
        existing = database.get_job(job_id)

        if (
            existing
            and existing["status"] not in TERMINAL_STATUSES
            and existing["stage"] == stage
        ):
            queue.send_job(job_id, stage, delay=30)

        return

    try:
        check_deadline(job)

        logger.info(
            "Processing job %s, stage %s",
            job_id,
            stage,
        )

        stage_handler = STAGE_HANDLERS.get(stage)

        if not stage_handler:
            raise PermanentJobError(
                "Неизвестная стадия обработки."
            )

        next_stage, delay = stage_handler(job)

        if next_stage:
            database.update_job(
                job_id,
                stage=next_stage,
                attempts=0,
            )

            queue.send_job(
                job_id,
                next_stage,
                delay=delay,
            )

    except PermanentJobError as exc:
        finish_error(job_id, str(exc))

    except RetryableJobError as exc:
        logger.warning(
            "Retryable error for job %s: %s",
            job_id,
            exc,
        )

        retry_job(job, stage, str(exc))

    except Exception:
        logger.exception(
            "Unexpected error for job %s",
            job_id,
        )

        finish_error(
            job_id,
            "Произошла внутренняя ошибка обработки задачи.",
        )

    finally:
        database.release_job(job_id, owner)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/")
def handle_queue():
    payload = request.get_json()

    for item in payload.get("messages", []):
        body = item["details"]["message"]["body"]
        message = json.loads(body)
        process_message(message)

    return {"status": "ok"}, 200
