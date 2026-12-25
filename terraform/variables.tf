variable "cloud_id" {
  description = "ID облака Yandex Cloud"
  type        = string
}

variable "folder_id" {
  description = "ID каталога Yandex Cloud"
  type        = string
}

variable "prefix" {
  description = "Единый префикс имён облачных ресурсов"
  type        = string
  default     = "vvot09"

  validation {
    condition = can(regex(
      "^[a-z][a-z0-9-]*[a-z0-9]$",
      var.prefix
    ))
    error_message = "Некорректный префикс ресурсов."
  }
}

variable "zone" {
  description = "Зона доступности Yandex Cloud"
  type        = string
  default     = "ru-central1-d"
}

variable "registry_pusher_member" {
  description = "Пользователь, которому разрешена публикация Docker-образов"
  type        = string
}
