import time
import threading

import requests


METADATA_URL = (
    "http://169.254.169.254/"
    "computeMetadata/v1/instance/"
    "service-accounts/default/token"
)

_token = None
_expires_at = 0
_lock = threading.Lock()


def get_iam_token():
    global _token, _expires_at

    with _lock:
        if _token and time.time() < _expires_at - 60:
            return _token

        response = requests.get(
            METADATA_URL,
            headers={"Metadata-Flavor": "Google"},
            timeout=10,
        )

        response.raise_for_status()
        data = response.json()

        _token = data["access_token"]
        _expires_at = (
            time.time() + data.get("expires_in", 3600)
        )

        return _token
