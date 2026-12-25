import re
import uuid
import threading
from datetime import datetime, timezone, timedelta

import ydb
import ydb.iam

from app.common.config import required_env
from app.common.constants import (
    STATUS_QUEUED,
    STATUS_ERROR,
    STAGE_PREPARE,
    STAGE_FINISHED,
)


_driver = None
_pool = None
_lock = threading.Lock()


FIELD_TYPES = {
    "job_id": "Utf8",
    "created_at": "Timestamp",
    "updated_at": "Timestamp",
    "title": "Utf8",
    "video_url": "Utf8",
    "status": "Utf8",
    "stage": "Utf8",
    "operations": "Utf8",
    "pdf_key": "Utf8",
    "error_message": "Utf8",
    "attempts": "Uint32",
    "lease_until": "Timestamp",
    "lease_owner": "Utf8",
}


def utc_now():
    return datetime.now(timezone.utc)


def table_name():
    name = required_env("YDB_TABLE")

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
        raise ValueError("Некорректное имя таблицы")

    return f"`{name}`"


def get_pool():
    global _driver, _pool

    with _lock:
        if _pool is not None:
            return _pool

        full_endpoint = required_env("YDB_ENDPOINT")
        endpoint, separator, database = (
            full_endpoint.partition("/?database=")
        )

        if not separator:
            raise RuntimeError(
                "Некорректный формат YDB_ENDPOINT"
            )

        driver = ydb.Driver(
            endpoint=endpoint,
            database=database,
            credentials=ydb.iam.MetadataUrlCredentials(),
        )

        driver.wait(timeout=10, fail_fast=True)

        _driver = driver
        _pool = ydb.QuerySessionPool(driver)

        return _pool


def execute(query, parameters=None):
    return get_pool().execute_with_retries(
        query,
        parameters=parameters or {},
    )


def create_job(title, video_url):
    job_id = str(uuid.uuid4())
    now = utc_now()

    query = f"""
        DECLARE $job_id AS Utf8;
        DECLARE $created_at AS Timestamp;
        DECLARE $updated_at AS Timestamp;
        DECLARE $title AS Utf8;
        DECLARE $video_url AS Utf8;
        DECLARE $status AS Utf8;
        DECLARE $stage AS Utf8;
        DECLARE $attempts AS Uint32;

        UPSERT INTO {table_name()} (
            job_id,
            created_at,
            updated_at,
            title,
            video_url,
            status,
            stage,
            attempts
        )
        VALUES (
            $job_id,
            $created_at,
            $updated_at,
            $title,
            $video_url,
            $status,
            $stage,
            $attempts
        );
    """

    execute(query, {
        "$job_id": (job_id, ydb.PrimitiveType.Utf8),
        "$created_at": (now, ydb.PrimitiveType.Timestamp),
        "$updated_at": (now, ydb.PrimitiveType.Timestamp),
        "$title": (title, ydb.PrimitiveType.Utf8),
        "$video_url": (video_url, ydb.PrimitiveType.Utf8),
        "$status": (STATUS_QUEUED, ydb.PrimitiveType.Utf8),
        "$stage": (STAGE_PREPARE, ydb.PrimitiveType.Utf8),
        "$attempts": (0, ydb.PrimitiveType.Uint32),
    })

    return job_id


def get_job(job_id):
    query = f"""
        DECLARE $job_id AS Utf8;

        SELECT *
        FROM {table_name()}
        WHERE job_id = $job_id;
    """

    result = execute(
        query,
        {"$job_id": job_id},
    )

    rows = result[0].rows

    return dict(rows[0]) if rows else None


def list_jobs():
    query = f"""
        SELECT *
        FROM {table_name()}
        ORDER BY created_at DESC, job_id DESC;
    """

    result = execute(query)

    return [
        dict(row)
        for result_set in result
        for row in result_set.rows
    ]


def update_job(job_id, **fields):
    fields["updated_at"] = utc_now()

    declarations = ["DECLARE $job_id AS Utf8;"]
    assignments = []
    parameters = {"$job_id": job_id}

    for name, value in fields.items():
        if name not in FIELD_TYPES or name == "job_id":
            raise ValueError(
                f"Недопустимое поле: {name}"
            )

        field_type = FIELD_TYPES[name]

        declarations.append(
            f"DECLARE ${name} AS Optional<{field_type}>;"
        )

        assignments.append(
            f"{name} = ${name}"
        )
        parameters[f"${name}"] = (
            value,
            ydb.OptionalType(
                getattr(ydb.PrimitiveType, field_type)
            ),
        )

    query = "\n".join(declarations)

    query += f"""
        UPDATE {table_name()}
        SET {", ".join(assignments)}
        WHERE job_id = $job_id;
    """

    execute(query, parameters)


def fail_job(job_id, message):
    update_job(
        job_id,
        status=STATUS_ERROR,
        stage=STAGE_FINISHED,
        error_message=message,
        lease_owner=None,
        lease_until=None,
    )

def acquire_job(job_id, stage, owner, lease_seconds=570):
    now = utc_now()
    until = now + timedelta(seconds=lease_seconds)

    query = f"""
        DECLARE $job_id AS Utf8;
        DECLARE $stage AS Utf8;
        DECLARE $owner AS Utf8;
        DECLARE $now AS Timestamp;
        DECLARE $until AS Timestamp;

        UPDATE {table_name()}
        SET lease_owner = $owner,
            lease_until = $until,
            updated_at = $now,
            status = "PROCESSING"
        WHERE job_id = $job_id
          AND stage = $stage
          AND status IN ("QUEUED", "PROCESSING")
          AND (
              lease_until IS NULL
              OR lease_until < $now
              OR lease_owner = $owner
          );
    """

    execute(query, {
        "$job_id": (job_id, ydb.PrimitiveType.Utf8),
        "$stage": (stage, ydb.PrimitiveType.Utf8),
        "$owner": (owner, ydb.PrimitiveType.Utf8),
        "$now": (now, ydb.PrimitiveType.Timestamp),
        "$until": (until, ydb.PrimitiveType.Timestamp),
    })

    job = get_job(job_id)

    if job and job.get("lease_owner") == owner:
        return job

    return None


def release_job(job_id, owner):
    query = f"""
        DECLARE $job_id AS Utf8;
        DECLARE $owner AS Utf8;

        UPDATE {table_name()}
        SET lease_owner = NULL,
            lease_until = NULL
        WHERE job_id = $job_id
          AND lease_owner = $owner;
    """

    execute(query, {
        "$job_id": job_id,
        "$owner": owner,
    })
