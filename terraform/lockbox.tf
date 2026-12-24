resource "yandex_lockbox_secret" "web" {
  name        = "${var.prefix}-web-secret"
  description = "Web application credentials"
}

resource "yandex_lockbox_secret_version" "web" {
  secret_id = yandex_lockbox_secret.web.id

  entries {
    key        = "AWS_ACCESS_KEY_ID"
    text_value = yandex_iam_service_account_static_access_key.web.access_key
  }

  entries {
    key        = "AWS_SECRET_ACCESS_KEY"
    text_value = yandex_iam_service_account_static_access_key.web.secret_key
  }
}

resource "yandex_lockbox_secret" "worker" {
  name        = "${var.prefix}-worker-secret"
  description = "Background worker credentials"
}

resource "yandex_lockbox_secret_version" "worker" {
  secret_id = yandex_lockbox_secret.worker.id

  entries {
    key        = "AWS_ACCESS_KEY_ID"
    text_value = yandex_iam_service_account_static_access_key.worker.access_key
  }

  entries {
    key        = "AWS_SECRET_ACCESS_KEY"
    text_value = yandex_iam_service_account_static_access_key.worker.secret_key
  }
}
