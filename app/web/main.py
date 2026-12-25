import base64
import logging
import re
from flask import Flask, request
from pathlib import Path
from datetime import timezone, timedelta
from urllib.parse import parse_qs

from jinja2 import Environment, FileSystemLoader
from jinja2 import select_autoescape

from app.common import database
from app.common import queue
from app.common import storage

from app.common.constants import (
    STATUS_COMPLETED,
    STATUS_ERROR,
    STATUS_LABELS,
    STAGE_PREPARE,
)


logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

app = Flask(__name__)

templates = Environment(
    loader=FileSystemLoader(
        Path(__file__).parent / "templates"
    ),
    autoescape=select_autoescape(
        ["html", "xml"]
    ),
)

MOSCOW_TZ = timezone(timedelta(hours=3))


def format_datetime(value):
    if value is None:
        return "—"

    if value.tzinfo is None:
        value = value.replace(
            tzinfo=timezone.utc
        )

    return value.astimezone(
        MOSCOW_TZ
    ).strftime("%d.%m.%Y %H:%M")


templates.filters["datetime"] = format_datetime


def response(body, status=200, headers=None):
    result_headers = {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
    }

    if headers:
        result_headers.update(headers)

    return {
        "statusCode": status,
        "headers": result_headers,
        "body": body,
        "isBase64Encoded": False,
    }


def render(template, status=200, **context):
    html = templates.get_template(
        template
    ).render(**context)

    return response(html, status)


def redirect(location):
    return response(
        "",
        status=303,
        headers={"Location": location},
    )


def index(error=None, title="", video_url=""):
    return render(
        "index.html",
        status=400 if error else 200,
        error=error,
        title=title,
        video_url=video_url,
    )


def create_job(event):
    body = event.get("body") or ""

    if event.get("isBase64Encoded"):
        body = base64.b64decode(
            body
        ).decode("utf-8")

    form = parse_qs(
        body,
        keep_blank_values=True,
    )

    title = form.get("title", [""])[0].strip()
    video_url = form.get(
        "video_url", [""]
    )[0].strip()

    if not title or not video_url:
        return index(
            error=(
                "Пожалуйста, заполните "
                "все обязательные поля."
            ),
            title=title,
            video_url=video_url,
        )

    job_id = database.create_job(
        title,
        video_url,
    )

    try:
        queue.send_job(
            job_id,
            STAGE_PREPARE,
        )

    except Exception:
        logger.exception(
            "Unable to enqueue job %s",
            job_id,
        )

        database.fail_job(
            job_id,
            "Не удалось отправить задачу в очередь.",
        )

    return redirect("/jobs")


def jobs():
    items = database.list_jobs()

    return render(
        "jobs.html",
        jobs=items,
        status_labels=STATUS_LABELS,
        completed_status=STATUS_COMPLETED,
        error_status=STATUS_ERROR,
    )


def download(job_id):
    job = database.get_job(job_id)

    if (
        not job
        or job["status"] != STATUS_COMPLETED
        or not job.get("pdf_key")
    ):
        return render(
            "error.html",
            status=404,
            message="Готовый конспект не найден.",
        )

    url = storage.create_download_url(
        job["pdf_key"],
        job_id,
    )

    return redirect(url)


def handler(event, context):
    method = event.get("httpMethod", "GET")
    path = event.get("url") or event.get("path", "/")
    path = path.split("?", 1)[0]

    try:
        if method == "GET" and path == "/":
            return index()

        if method == "POST" and path == "/jobs":
            return create_job(event)

        if method == "GET" and path == "/jobs":
            return jobs()
        match = re.fullmatch(
            r"/jobs/([0-9a-f-]{36})/download",
            path,
        )

        if method == "GET" and match:
            return download(match.group(1))

        return render(
            "error.html",
            status=404,
            message="Страница не найдена.",
        )

    except Exception:
        logger.exception(
            "Web application error"
        )

        return render(
            "error.html",
            status=500,
            message=(
                "Произошла внутренняя ошибка. "
                "Попробуйте повторить запрос."
            ),
        )
