resource "yandex_iam_service_account" "web" {
  name        = "${var.prefix}-web-sa"
  description = "Service account for web application"
}

resource "yandex_iam_service_account" "worker" {
  name        = "${var.prefix}-worker-sa"
  description = "Service account for background worker"
}

resource "yandex_iam_service_account" "invoke" {
  name        = "${var.prefix}-invoke-sa"
  description = "Service account for gateway and triggers"
}

locals {
  web_roles = toset([
    "ydb.editor",
    "ymq.writer",
    "storage.viewer",
    "lockbox.payloadViewer"
  ])

  worker_roles = toset([
    "ydb.editor",
    "ymq.writer",
    "storage.editor",
    "ai.speechkit-stt.user",
    "ai.languageModels.user",
    "container-registry.images.puller",
    "lockbox.payloadViewer"
  ])

  invoke_roles = toset([
    "functions.functionInvoker",
    "serverless-containers.containerInvoker",
    "ymq.reader",
    "viewer"
  ])
}

resource "yandex_resourcemanager_folder_iam_member" "web" {
  for_each = local.web_roles

  folder_id = var.folder_id
  role      = each.value
  member    = "serviceAccount:${yandex_iam_service_account.web.id}"
}

resource "yandex_resourcemanager_folder_iam_member" "worker" {
  for_each = local.worker_roles

  folder_id = var.folder_id
  role      = each.value
  member    = "serviceAccount:${yandex_iam_service_account.worker.id}"
}

resource "yandex_resourcemanager_folder_iam_member" "invoke" {
  for_each = local.invoke_roles

  folder_id = var.folder_id
  role      = each.value
  member    = "serviceAccount:${yandex_iam_service_account.invoke.id}"
}

resource "yandex_iam_service_account_static_access_key" "web" {
  service_account_id = yandex_iam_service_account.web.id
  description        = "Static access key for web application"
}

resource "yandex_iam_service_account_static_access_key" "worker" {
  service_account_id = yandex_iam_service_account.worker.id
  description        = "Static access key for background worker"
}

resource "yandex_resourcemanager_folder_iam_member" "queue_admin" {
  folder_id = var.folder_id
  role      = "ymq.admin"
  member    = "serviceAccount:${yandex_iam_service_account.worker.id}"
}
