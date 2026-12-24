output "bucket_name" {
  description = "Object Storage bucket name"
  value       = yandex_storage_bucket.notes.bucket
}

output "ydb_endpoint" {
  description = "YDB endpoint"
  value       = yandex_ydb_database_serverless.notes.ydb_full_endpoint
}

output "ydb_table" {
  description = "YDB jobs table"
  value       = yandex_ydb_table.jobs.path
}

output "queue_url" {
  description = "Message Queue URL"
  value       = yandex_message_queue.jobs.id
}

output "registry_id" {
  description = "Container Registry ID"
  value       = yandex_container_registry.worker.id
}

output "web_service_account_id" {
  value = yandex_iam_service_account.web.id
}

output "worker_service_account_id" {
  value = yandex_iam_service_account.worker.id
}

output "invoke_service_account_id" {
  value = yandex_iam_service_account.invoke.id
}

output "application_url" {
  description = "Public HTTPS application URL"
  value       = "https://${yandex_api_gateway.notes.domain}"
}

output "worker_container_id" {
  value = yandex_serverless_container.worker.id
}

output "web_function_id" {
  value = yandex_function.web.id
}

output "trigger_id" {
  value = yandex_function_trigger.worker.id
}

output "worker_image" {
  value = local.worker_image
}
