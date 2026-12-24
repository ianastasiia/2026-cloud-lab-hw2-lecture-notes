resource "yandex_container_registry" "worker" {
  name      = "${var.prefix}-registry"
  folder_id = var.folder_id
}
