from functools import lru_cache

import boto3
from botocore.config import Config

from app.common.config import (
    required_env,
    S3_ENDPOINT,
    REGION,
    PDF_LINK_TTL,
)


@lru_cache(maxsize=1)
def get_client():
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        region_name=REGION,
        aws_access_key_id=required_env(
            "AWS_ACCESS_KEY_ID"
        ),
        aws_secret_access_key=required_env(
            "AWS_SECRET_ACCESS_KEY"
        ),
        config=Config(
            signature_version="s3v4",
            retries={
                "max_attempts": 3,
                "mode": "standard",
            },
            s3={"addressing_style": "path"},
        ),
    )


def bucket_name():
    return required_env("BUCKET_NAME")


def upload_file(path, key, content_type):
    get_client().upload_file(
        Filename=str(path),
        Bucket=bucket_name(),
        Key=key,
        ExtraArgs={
            "ContentType": content_type,
        },
    )


def download_file(key, path):
    get_client().download_file(
        Bucket=bucket_name(),
        Key=key,
        Filename=str(path),
    )


def put_text(key, text):
    get_client().put_object(
        Bucket=bucket_name(),
        Key=key,
        Body=text.encode("utf-8"),
        ContentType="text/plain; charset=utf-8",
    )


def get_text(key):
    response = get_client().get_object(
        Bucket=bucket_name(),
        Key=key,
    )

    with response["Body"] as body:
        return body.read().decode("utf-8")


def create_download_url(key, job_id):
    return get_client().generate_presigned_url(
        "get_object",
        Params={
            "Bucket": bucket_name(),
            "Key": key,
            "ResponseContentDisposition": (
                f'attachment; filename="lecture-{job_id}.pdf"'
            ),
            "ResponseContentType": "application/pdf",
        },
        ExpiresIn=PDF_LINK_TTL,
    )


def cleanup_temporary_files(job_id):
    prefix = f"temp/{job_id}/"
    client = get_client()

    paginator = client.get_paginator(
        "list_objects_v2"
    )

    pages = paginator.paginate(
        Bucket=bucket_name(),
        Prefix=prefix,
    )

    for page in pages:
        objects = [
            {"Key": item["Key"]}
            for item in page.get("Contents", [])
        ]

        if objects:
            response = client.delete_objects(
                Bucket=bucket_name(),
                Delete={
                    "Objects": objects,
                    "Quiet": True,
                },
            )

            if response.get("Errors"):
                raise RuntimeError(
                    "Не удалось удалить временные файлы"
                )
