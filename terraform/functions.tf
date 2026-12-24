resource "yandex_function" "web" {
  name        = "${var.prefix}-web"
  description = "Lecture notes web application"
  folder_id   = var.folder_id

  runtime           = "python312"
  entrypoint        = "app.web.main.handler"
  memory            = 512
  execution_timeout = "30"

  service_account_id = yandex_iam_service_account.web.id

  user_hash = data.archive_file.web.output_base64sha256

  content {
    zip_filename = data.archive_file.web.output_path
  }

  environment = {
    FOLDER_ID    = var.folder_id
    BUCKET_NAME  = yandex_storage_bucket.notes.bucket
    YDB_ENDPOINT = yandex_ydb_database_serverless.notes.ydb_full_endpoint
    YDB_TABLE    = yandex_ydb_table.jobs.path
    QUEUE_URL    = yandex_message_queue.jobs.id
  }

  secrets {
    id         = yandex_lockbox_secret.web.id
    version_id = yandex_lockbox_secret_version.web.id

    key                  = "AWS_ACCESS_KEY_ID"
    environment_variable = "AWS_ACCESS_KEY_ID"
  }

  secrets {
    id         = yandex_lockbox_secret.web.id
    version_id = yandex_lockbox_secret_version.web.id

    key                  = "AWS_SECRET_ACCESS_KEY"
    environment_variable = "AWS_SECRET_ACCESS_KEY"
  }

  depends_on = [
    yandex_resourcemanager_folder_iam_member.web
  ]
}
