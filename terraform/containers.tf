resource "yandex_serverless_container" "worker" {
  name        = "${var.prefix}-worker"
  description = "Lecture notes background processor"
  folder_id   = var.folder_id

  memory            = 2048
  cores             = 2
  core_fraction     = 100
  concurrency       = 1
  execution_timeout = "540s"

  service_account_id = yandex_iam_service_account.worker.id

  image {
    url = local.worker_image

    environment = {
      FOLDER_ID    = var.folder_id
      BUCKET_NAME  = yandex_storage_bucket.notes.bucket
      YDB_ENDPOINT = yandex_ydb_database_serverless.notes.ydb_full_endpoint
      YDB_TABLE    = yandex_ydb_table.jobs.path
      QUEUE_URL    = yandex_message_queue.jobs.id
      GPT_MODEL    = "yandexgpt/latest"
    }
  }

  secrets {
    id = yandex_lockbox_secret.worker.id

    version_id = yandex_lockbox_secret_version.worker.id

    key                  = "AWS_ACCESS_KEY_ID"
    environment_variable = "AWS_ACCESS_KEY_ID"
  }

  secrets {
    id = yandex_lockbox_secret.worker.id

    version_id = yandex_lockbox_secret_version.worker.id

    key                  = "AWS_SECRET_ACCESS_KEY"
    environment_variable = "AWS_SECRET_ACCESS_KEY"
  }

  depends_on = [
    terraform_data.worker_image,
    yandex_resourcemanager_folder_iam_member.worker,
    yandex_resourcemanager_folder_iam_member.queue_admin
  ]
}
