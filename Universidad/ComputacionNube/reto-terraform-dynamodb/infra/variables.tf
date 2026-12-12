variable "region" {
  type    = string
  default = "us-east-1"
}

variable "prefix" {
  description = "Prefijo de todos los recursos (equipo)"
  type        = string
  default     = "jyj-reto"
}

variable "vpc_cidr" {
  type    = string
  default = "10.60.0.0/16"
}

variable "azs" {
  description = "Dos AZ para alta disponibilidad"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
}

variable "desired_count" {
  description = "Tasks de la API (una por AZ)"
  type        = number
  default     = 2
}
