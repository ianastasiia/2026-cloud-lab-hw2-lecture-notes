resource "yandex_api_gateway" "notes" {
  name        = "${var.prefix}-gateway"
  description = "Public HTTPS API for lecture notes"
  folder_id   = var.folder_id

  spec = <<-YAML
openapi: 3.0.0
info:
  title: Lecture Notes Generator
  version: 1.0.0

paths:
  /:
    get:
      operationId: index
      x-yc-apigateway-integration:
        type: cloud_functions
        function_id: ${yandex_function.web.id}
        service_account_id: ${yandex_iam_service_account.invoke.id}

  /jobs:
    get:
      operationId: listJobs
      x-yc-apigateway-integration:
        type: cloud_functions
        function_id: ${yandex_function.web.id}
        service_account_id: ${yandex_iam_service_account.invoke.id}

    post:
      operationId: createJob
      x-yc-apigateway-integration:
        type: cloud_functions
        function_id: ${yandex_function.web.id}
        service_account_id: ${yandex_iam_service_account.invoke.id}

  /jobs/{job_id}/download:
    get:
      operationId: downloadPdf
      parameters:
        - name: job_id
          in: path
          required: true
          schema:
            type: string
      x-yc-apigateway-integration:
        type: cloud_functions
        function_id: ${yandex_function.web.id}
        service_account_id: ${yandex_iam_service_account.invoke.id}
YAML

  depends_on = [
    yandex_resourcemanager_folder_iam_member.invoke
  ]
}
