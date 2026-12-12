output "api_url" {
  value = "http://${module.alb.dns_name}"
}

output "table_name" {
  value = module.dynamodb.table_name
}

output "image" {
  value = module.ecr.image_uri
}
