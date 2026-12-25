resource "yandex_container_registry_iam_binding" "worker_pusher" {
  registry_id = yandex_container_registry.worker.id
  role        = "container-registry.images.pusher"

  members = [
    var.registry_pusher_member
  ]

  sleep_after = 10
}