resource "yandex_storage_bucket" "notes" {
  bucket = "${var.prefix}-lecture-notes-${substr(var.folder_id, -8, 8)}"

  access_key = yandex_iam_service_account_static_access_key.worker.access_key
  secret_key = yandex_iam_service_account_static_access_key.worker.secret_key

  force_destroy = true

  anonymous_access_flags {
    read        = false
    list        = false
    config_read = false
  }

  lifecycle_rule {
    id      = "cleanup-temp-files"
    enabled = true

    filter {
      prefix = "temp/"
    }

    expiration {
      days = 1
    }
  }

  depends_on = [
    yandex_resourcemanager_folder_iam_member.worker
  ]
}
