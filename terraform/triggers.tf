resource "yandex_function_trigger" "worker" {
  name        = "${var.prefix}-queue-trigger"
  description = "Invoke lecture processing worker"
  folder_id   = var.folder_id

  message_queue {
    queue_id = yandex_message_queue.jobs.arn

    service_account_id = yandex_iam_service_account.invoke.id

    batch_size   = 1
    batch_cutoff = 1
  }

  container {
    id                 = yandex_serverless_container.worker.id
    service_account_id = yandex_iam_service_account.invoke.id
  }

  depends_on = [
    yandex_resourcemanager_folder_iam_member.invoke,
    yandex_resourcemanager_folder_iam_member.worker
  ]
}
