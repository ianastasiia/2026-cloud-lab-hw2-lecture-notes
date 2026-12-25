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

  worker_build_image = "${local.worker_image}-raw"
}

resource "terraform_data" "worker_image" {
  depends_on = [
    yandex_container_registry_iam_binding.worker_pusher
  ]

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

      RAW_IMAGE="${local.worker_build_image}"
      FINAL_IMAGE="${local.worker_image}"
      CONTAINER_ID=""

      cleanup() {
        if [[ -n "$CONTAINER_ID" ]]; then
          docker rm -f "$CONTAINER_ID" >/dev/null 2>&1 || true
        fi

        docker image rm "$RAW_IMAGE" >/dev/null 2>&1 || true
        rm -rf "$DOCKER_CONFIG"
      }

      trap cleanup EXIT

      echo "=== Docker login ==="

      LOGIN_OK=false

      for attempt in 1 2 3 4 5; do
        if printf '%s' "$YC_TOKEN" | \
          docker login --username iam \
          --password-stdin cr.yandex; then
          LOGIN_OK=true
          break
        fi

        echo "Повторная попытка авторизации..."
        sleep 5
      done

      if [[ "$LOGIN_OK" != true ]]; then
        echo "Ошибка авторизации в Container Registry"
        exit 1
      fi

      echo "=== Сборка исходного Worker ==="

      docker build \
        --platform linux/amd64 \
        --provenance=false \
        --sbom=false \
        -f app/worker/Dockerfile \
        -t "$RAW_IMAGE" \
        .

      echo "=== Создание временного контейнера ==="

      CONTAINER_ID="$(docker create "$RAW_IMAGE")"

      echo "=== Объединение Docker-слоёв ==="

      docker export "$CONTAINER_ID" | docker import \
        --change 'ENV PATH=/usr/local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin' \
        --change 'ENV LANG=C.UTF-8' \
        --change 'ENV GPG_KEY=7169605F62C751356D054A26A821E680E5FA6305' \
        --change 'ENV PYTHON_VERSION=3.12.16' \
        --change 'ENV PYTHON_SHA256=b5796915dc45ff745cfb4e990a7e7c93d6f546328a102ce31448d69ebc37575c' \
        --change 'ENV PYTHONDONTWRITEBYTECODE=1' \
        --change 'ENV PYTHONUNBUFFERED=1' \
        --change 'ENV PORT=8080' \
        --change 'WORKDIR /app' \
        --change 'USER appuser' \
        --change 'EXPOSE 8080' \
        --change 'CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:$${PORT:-8080} --workers 1 --threads 1 --timeout 550 app.worker.main:app"]' \
        - "$FINAL_IMAGE"

      echo "=== Проверка собранного образа ==="

      docker image inspect "$FINAL_IMAGE" \
        --format 'User={{.Config.User}} Workdir={{.Config.WorkingDir}}'

      docker rm "$CONTAINER_ID" >/dev/null
      CONTAINER_ID=""

      docker image rm "$RAW_IMAGE" >/dev/null 2>&1 || true

      echo "=== Публикация Worker ==="

      PUSH_OK=false

      for attempt in 1 2 3; do
        if docker push "$FINAL_IMAGE"; then
          PUSH_OK=true
          break
        fi

        echo "Повторная попытка публикации..."
        sleep 5
      done

      if [[ "$PUSH_OK" != true ]]; then
        echo "Не удалось опубликовать Worker"
        exit 1
      fi

      echo "=== Worker успешно опубликован ==="
    EOT
  }
}
