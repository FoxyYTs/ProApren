variable "prefix" {
  type = string
}

variable "region" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "alb_sg_id" {
  type = string
}

variable "target_group_arn" {
  type = string
}

variable "image" {
  type = string
}

variable "app_port" {
  type = number
}

variable "desired_count" {
  type = number
}

variable "table_name" {
  type = string
}

variable "table_arn" {
  type = string
}
