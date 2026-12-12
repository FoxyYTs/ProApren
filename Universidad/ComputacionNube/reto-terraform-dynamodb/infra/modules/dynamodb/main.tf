variable "name" {
  type = string
}

resource "aws_dynamodb_table" "this" {
  name         = var.name
  billing_mode = "PAY_PER_REQUEST" # sin capacidad que calcular; se paga por petición
  hash_key     = "id"

  attribute {
    name = "id"
    type = "S"
  }

  tags = { Name = var.name }
}

output "table_name" {
  value = aws_dynamodb_table.this.name
}

output "table_arn" {
  value = aws_dynamodb_table.this.arn
}
