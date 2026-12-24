locals {
  project_root = abspath("${path.module}/..")

  worker_files = sort(tolist(setunion(
    fileset(local.project_root, "app/common//*"),
    fileset(local.project_root, "app/worker//*"),
    toset([
      "app/__init__.py",
      ".dockerignore"
    ])
  )))

  worker_source_hash = sha256(join("", [
    for filename in local.worker_files :
    filesha256("${local.project_root}/${filename}")
    if !strcontains(filename, "__pycache__")
    && !endswith(filename, ".pyc")
  ]))

  worker_image = "cr.yandex/${yandex_container_registry.worker.id}/${var.prefix}-worker:${substr(local.worker_source_hash, 0, 16)}"
}

resource "terraform_data" "worker_image" {
  triggers_replace = [
    local.worker_source_hash,
    yandex_container_registry.worker.id
  ]

  provisioner "local-exec" {
    working_dir = local.project_root
    interpreter = ["/bin/bash", "-c"]

    command = <<-EOT
      set -euo pipefail

      export DOCKER_CONFIG="$(mktemp -d)"
      trap 'rm -rf "$DOCKER_CONFIG"' EXIT

      printf '%s' "$YC_TOKEN" | \
        docker login --username iam \
        --password-stdin cr.yandex

      docker build \
        --platform linux/amd64 \
        --provenance=false \
        --sbom=false \
        -f app/worker/Dockerfile \
        -t "${local.worker_image}" \
        .

      docker push "${local.worker_image}"
    EOT
  }
}
