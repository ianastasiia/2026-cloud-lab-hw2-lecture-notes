locals {
  web_files = sort(tolist(setunion(
    fileset(local.project_root, "app/common/**/*"),
    fileset(local.project_root, "app/web/**/*"),
    toset(["app/__init__.py"])
  )))
}


data "archive_file" "web" {
  type        = "zip"
  output_path = "${path.module}/web-function.zip"

  dynamic "source" {
    for_each = [
      for filename in local.web_files : filename
      if !strcontains(filename, "__pycache__")
      && !endswith(filename, ".pyc")
    ]

    content {
      content  = file("${local.project_root}/${source.value}")
      filename = source.value
    }
  }

  source {
    content  = file("${local.project_root}/app/web/requirements.txt")
    filename = "requirements.txt"
  }
}
