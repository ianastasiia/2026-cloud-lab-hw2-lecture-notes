import subprocess
from pathlib import Path

from app.worker.errors import (
    PermanentJobError,
    RetryableJobError,
)

SEGMENT_SECONDS = 600


def extract_audio(video_path, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_pattern = str(output_dir / "part-%03d.ogg")

    command = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-i", str(video_path),
        "-map", "0:a:0",
        "-vn",
        "-ac", "1",
        "-c:a", "libopus",
        "-b:a", "32k",
        "-f", "segment",
        "-segment_time", str(SEGMENT_SECONDS),
        "-reset_timestamps", "1",
        output_pattern,
    ]

    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=240,
        )

    except subprocess.TimeoutExpired as exc:
        raise RetryableJobError(
            "Превышено время обработки аудиодорожки."
        ) from exc

    except subprocess.CalledProcessError as exc:
        raise PermanentJobError(
            "Не удалось извлечь аудиодорожку из видео."
        ) from exc

    except FileNotFoundError as exc:
        raise RuntimeError(
            "FFmpeg не установлен."
        ) from exc

    files = sorted(output_dir.glob("part-*.ogg"))

    if not files:
        raise PermanentJobError(
            "В видеозаписи отсутствует аудиодорожка."
        )

    return files
