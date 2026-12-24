import json

import requests

from app.common.auth import get_iam_token
from app.common.config import required_env
from app.worker.errors import (
    PermanentJobError,
    RetryableJobError,
)

STT_URL = "https://stt.api.cloud.yandex.net/stt/v3"
OPERATIONS_URL = "https://operation.api.cloud.yandex.net/operations"


def headers():
    return {
        "Authorization": f"Bearer {get_iam_token()}",
        "Content-Type": "application/json",
        "x-folder-id": required_env("FOLDER_ID"),
    }


def check_response(response):
    if response.status_code == 429 or response.status_code >= 500:
        raise RetryableJobError(
            "SpeechKit временно недоступен."
        )

    if not response.ok:
        raise PermanentJobError(
            f"Ошибка SpeechKit: HTTP {response.status_code}."
        )


def request(method, url, **kwargs):
    try:
        response = requests.request(
            method,
            url,
            headers=headers(),
            timeout=30,
            **kwargs,
        )
    except requests.RequestException as exc:
        raise RetryableJobError(
            "Не удалось подключиться к SpeechKit."
        ) from exc

    check_response(response)
    return response


def start_recognition(object_key):
    bucket = required_env("BUCKET_NAME")

    uri = (
        f"https://storage.yandexcloud.net/"
        f"{bucket}/{object_key}"
    )

    payload = {
        "uri": uri,
        "recognitionModel": {
            "model": "general",
            "languageRestriction": {
                "restrictionType": "WHITELIST",
                "languageCode": ["auto"],
            },

            "audioFormat": {
                "containerAudio": {
                    "containerAudioType": "OGG_OPUS"
                }
            },
            "textNormalization": {
                "textNormalization": "TEXT_NORMALIZATION_ENABLED"
            },
            "audioProcessingType": "FULL_DATA"
        }
    }

    response = request(
        "POST",
        f"{STT_URL}/recognizeFileAsync",
        json=payload,
    )

    operation = response.json()
    operation_id = operation.get("id")

    if not operation_id:
        raise RetryableJobError(
            "SpeechKit не вернул идентификатор операции."
        )

    return operation_id


def is_recognition_done(operation_id):
    response = request(
        "GET",
        f"{OPERATIONS_URL}/{operation_id}",
    )

    operation = response.json()

    if operation.get("error"):
        raise PermanentJobError(
            "SpeechKit не смог распознать аудиозапись."
        )

    return operation.get("done", False)


def parse_recognition(text):
    final_parts = {}
    refined_parts = {}

    for line in text.splitlines():
        if not line.strip():
            continue

        item = json.loads(line)
        result = item.get("result", item)

        final = result.get("final")

        if final:
            alternatives = final.get("alternatives", [])

            if alternatives:
                alternative = alternatives[0]
                position = int(alternative.get("startTimeMs", 0))
                final_parts[position] = alternative.get("text", "")

        refinement = result.get("finalRefinement")

        if refinement:
            normalized = refinement.get("normalizedText", {})
            alternatives = normalized.get("alternatives", [])

            if alternatives:
                alternative = alternatives[0]
                position = int(alternative.get("startTimeMs", 0))
                refined_parts[position] = alternative.get("text", "")

    parts = {**final_parts, **refined_parts}

    return " ".join(
        parts[key].strip()
        for key in sorted(parts)
        if parts[key].strip()
    )


def get_recognition(operation_id):
    response = request(
        "GET",
        f"{STT_URL}/getRecognition",
        params={"operation_id": operation_id},
    )

    return parse_recognition(response.text)
