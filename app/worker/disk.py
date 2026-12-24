from urllib.parse import urlparse

import requests

from app.worker.errors import (
    PermanentJobError,
    RetryableJobError,
)

API_URL = "https://cloud-api.yandex.net/v1/disk/public/resources"

ALLOWED_HOSTS = {
    "disk.yandex.ru",
    "disk.yandex.com",
    "yadi.sk",
    "disk.360.yandex.ru",
}


def validate_url(url):
    try:
        parsed = urlparse(url)

        if (
            parsed.scheme not in ("http", "https")
            or parsed.hostname not in ALLOWED_HOSTS
        ):
            raise PermanentJobError(
                "Некорректная ссылка на Яндекс Диск."
            )
    except ValueError:
        raise PermanentJobError(
            "Некорректная ссылка на Яндекс Диск."
        )


def api_get(url, params):
    try:
        response = requests.get(
            url,
            params=params,
            timeout=30,
        )
    except requests.RequestException as exc:
        raise RetryableJobError(
            "Не удалось подключиться к Яндекс Диску."
        ) from exc

    if response.status_code in (403, 404, 410):
        raise PermanentJobError(
            "Файл по ссылке недоступен."
        )

    if response.status_code == 400:
        raise PermanentJobError(
            "Некорректная публичная ссылка."
        )

    if response.status_code == 429 or response.status_code >= 500:
        raise RetryableJobError(
            "Яндекс Диск временно недоступен."
        )

    if not response.ok:
        raise PermanentJobError(
            "Не удалось получить файл с Яндекс Диска."
        )

    return response.json()


def get_metadata(public_url):
    validate_url(public_url)

    metadata = api_get(
        API_URL,
        {"public_key": public_url},
    )

    if (
        metadata.get("type") != "file"
        or metadata.get("mime_type") != "video/mp4"
    ):
        raise PermanentJobError(
            "По ссылке должен быть доступен видеофайл формата MP4."
        )

    return metadata


def download_video(public_url, destination):
    data = api_get(
        API_URL + "/download",
        {"public_key": public_url},
    )

    download_url = data.get("href")

    if not download_url:
        raise PermanentJobError(
            "Не удалось получить ссылку для загрузки видео."
        )

    try:
        with requests.get(
            download_url,
            stream=True,
            timeout=(15, 60),
        ) as response:
            response.raise_for_status()

            with open(destination, "wb") as file:
                for chunk in response.iter_content(
                    chunk_size=1024 * 1024
                ):
                    if chunk:
                        file.write(chunk)

    except requests.RequestException as exc:
        raise RetryableJobError(
            "Не удалось загрузить видеофайл."
        ) from exc
