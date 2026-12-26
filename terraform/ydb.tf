resource "yandex_ydb_database_serverless" "notes" {
  name        = "${var.prefix}-notes-db"
  folder_id   = var.folder_id
  sleep_after = 90
}

resource "yandex_ydb_table" "jobs" {
  path              = "${var.prefix}-jobs"
  connection_string = yandex_ydb_database_serverless.notes.ydb_full_endpoint

  column {
    name     = "job_id"
    type     = "Utf8"
    not_null = true
  }

  column {
    name = "created_at"
    type = "Timestamp"
  }

  column {
    name = "updated_at"
    type = "Timestamp"
  }

  column {
    name = "title"
    type = "Utf8"
  }

  column {
    name = "video_url"
    type = "Utf8"
  }

  column {
    name = "status"
    type = "Utf8"
  }

  column {
    name = "stage"
    type = "Utf8"
  }

  column {
    name = "operations"
    type = "Utf8"
  }

  column {
    name = "pdf_key"
    type = "Utf8"
  }

  column {
    name = "error_message"
    type = "Utf8"
  }

  column {
    name = "attempts"
    type = "Uint32"
  }

  column {
    name = "lease_until"
    type = "Timestamp"
  }

  column {
    name = "lease_owner"
    type = "Utf8"
  }

  primary_key = ["job_id"]
}
