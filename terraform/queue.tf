resource "yandex_message_queue" "jobs" {
  name = "${var.prefix}-jobs-queue"

  access_key = yandex_iam_service_account_static_access_key.worker.access_key
  secret_key = yandex_iam_service_account_static_access_key.worker.secret_key

  fifo_queue                 = false
  visibility_timeout_seconds = 600
  message_retention_seconds  = 86400
  receive_wait_time_seconds  = 20

  depends_on = [
    yandex_resourcemanager_folder_iam_member.worker, yandex_resourcemanager_folder_iam_member.queue_admin
  ]
}
