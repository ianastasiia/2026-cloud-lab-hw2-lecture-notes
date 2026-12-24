import json
import logging
import tempfile
from pathlib import Path

from app.common import database, storage, queue
from app.common.constants import *
from app.common.config import POLL_DELAY_SECONDS

from app.worker import disk, audio, speechkit
from app.worker.summarizer import summarize
from app.worker.pdf_generator import generate_pdf
from app.worker.errors import PermanentJobError

logger = logging.getLogger(__name__)


def cleanup(job_id):
    try:
        storage.cleanup_temporary_files(job_id)
    except Exception:
        logger.exception(
            "Temporary file cleanup failed for %s",
            job_id,
        )


def prepare(job):
    job_id = job["job_id"]
    video_url = job["video_url"]

    disk.get_metadata(video_url)

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        video_path = root / "video.mp4"

        disk.download_video(video_url, video_path)

        storage.upload_file(
            video_path,
            f"temp/{job_id}/video.mp4",
            "video/mp4",
        )

        audio_files = audio.extract_audio(
            video_path,
            root / "audio",
        )

        operations = []

        for audio_path in audio_files:
            key = f"temp/{job_id}/audio/{audio_path.name}"

            storage.upload_file(
                audio_path,
                key,
                "audio/ogg",
            )

            operation_id = speechkit.start_recognition(key)
            operations.append(operation_id)

            database.update_job(
                job_id,
                operations=json.dumps(operations),
            )

    return STAGE_TRANSCRIBE, POLL_DELAY_SECONDS


def transcribe(job):
    job_id = job["job_id"]

    operations = json.loads(
        job.get("operations") or "[]"
    )

    if not operations:
        raise PermanentJobError(
            "Не найдены операции распознавания речи."
        )

    ready = all(
        speechkit.is_recognition_done(operation_id)
        for operation_id in operations
    )

    if not ready:
        return STAGE_TRANSCRIBE, POLL_DELAY_SECONDS

    parts = [
        speechkit.get_recognition(operation_id)
        for operation_id in operations
    ]

    transcript = "\n\n".join(parts).strip()

    if not transcript:
        raise PermanentJobError(
            "В видеозаписи не удалось распознать речь."
        )

    storage.put_text(
        f"temp/{job_id}/transcript.txt",
        transcript,
    )

    return STAGE_GENERATE, 0


def generate(job):
    job_id = job["job_id"]

    transcript = storage.get_text(
        f"temp/{job_id}/transcript.txt"
    )

    summary = summarize(transcript)

    with tempfile.TemporaryDirectory() as directory:
        pdf_path = Path(directory) / "lecture.pdf"

        generate_pdf(
            job["title"],
            summary,
            pdf_path,
        )

        pdf_key = f"results/{job_id}.pdf"

        storage.upload_file(
            pdf_path,
            pdf_key,
            "application/pdf",
        )

    database.update_job(
        job_id,
        status=STATUS_COMPLETED,
        stage=STAGE_FINISHED,
        pdf_key=pdf_key,
        error_message=None,
        lease_owner=None,
        lease_until=None,
    )

    cleanup(job_id)

    return None, 0


STAGE_HANDLERS = {
    STAGE_PREPARE: prepare,
    STAGE_TRANSCRIBE: transcribe,
    STAGE_GENERATE: generate,
}
