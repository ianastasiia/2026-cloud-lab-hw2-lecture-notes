import os


def required_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Не задана переменная окружения {name}"
        )
    return value


S3_ENDPOINT = "https://storage.yandexcloud.net"
SQS_ENDPOINT = "https://message-queue.api.cloud.yandex.net"

REGION = "ru-central1"

PDF_LINK_TTL = 600
POLL_DELAY_SECONDS = 15
MAX_ATTEMPTS = 3
JOB_TIMEOUT_SECONDS = 840
