import json
from functools import lru_cache

import boto3
from botocore.config import Config

from app.common.config import (
    required_env,
    SQS_ENDPOINT,
    REGION,
)


@lru_cache(maxsize=1)
def get_client():
    return boto3.client(
        "sqs",
        endpoint_url=SQS_ENDPOINT,
        region_name=REGION,
        aws_access_key_id=required_env(
            "AWS_ACCESS_KEY_ID"
        ),
        aws_secret_access_key=required_env(
            "AWS_SECRET_ACCESS_KEY"
        ),
        config=Config(
            retries={
                "max_attempts": 3,
                "mode": "standard",
            }
        ),
    )


def send_job(job_id, stage, delay=0):
    message = {
        "job_id": job_id,
        "stage": stage,
    }

    return get_client().send_message(
        QueueUrl=required_env("QUEUE_URL"),
        MessageBody=json.dumps(message),
        DelaySeconds=delay,
    )
