provider "aws" {
  region = "us-east-1"
}

# ---------- Bucket de imágenes ----------

resource "aws_s3_bucket" "imagenes" {
  bucket        = "jadg-terraform-imagenes"
  force_destroy = true # permite terraform destroy aunque tenga imágenes
}

# El navegador sube directo a S3 con el POST prefirmado
resource "aws_s3_bucket_cors_configuration" "imagenes" {
  bucket = aws_s3_bucket.imagenes.id

  cors_rule {
    allowed_origins = ["*"]
    allowed_methods = ["POST", "GET"]
    allowed_headers = ["*"]
    max_age_seconds = 3000
  }
}

# ---------- Código de las Lambdas (un solo zip, dos handlers) ----------

data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/lambda"
  excludes    = ["__pycache__"]
  output_path = "${path.module}/lambda.zip"
}

data "aws_iam_policy_document" "assume_lambda" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

# ---------- Lambda que imprime el nombre (disparada por S3) ----------

resource "aws_iam_role" "lambda" {
  name               = "jadg-terraform-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.assume_lambda.json
}

resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "lambda_registros" {
  name = "escribir-registros"
  role = aws_iam_role.lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "s3:PutObject"
      Resource = "${aws_s3_bucket.imagenes.arn}/registros/*"
    }]
  })
}

resource "aws_lambda_function" "imprimir_nombre" {
  function_name    = "jadg-terraform-imprimir-nombre"
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  handler          = "handler.lambda_handler"
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
}

resource "aws_lambda_permission" "s3" {
  statement_id  = "AllowS3Invoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.imprimir_nombre.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.imagenes.arn
}

resource "aws_s3_bucket_notification" "subida" {
  bucket = aws_s3_bucket.imagenes.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.imprimir_nombre.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "uploads/" # así los registros/ que escribe la Lambda no la vuelven a disparar
  }

  depends_on = [aws_lambda_permission.s3]
}

# ---------- Lambda API para la web (Function URL) ----------

resource "aws_iam_role" "api" {
  name               = "jadg-terraform-api-role"
  assume_role_policy = data.aws_iam_policy_document.assume_lambda.json
}

resource "aws_iam_role_policy_attachment" "api_logs" {
  role       = aws_iam_role.api.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "api_s3" {
  name = "subidas-y-registros"
  role = aws_iam_role.api.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "s3:PutObject", Resource = "${aws_s3_bucket.imagenes.arn}/uploads/*" },
      { Effect = "Allow", Action = "s3:GetObject", Resource = "${aws_s3_bucket.imagenes.arn}/*" },
      { Effect = "Allow", Action = "s3:ListBucket", Resource = aws_s3_bucket.imagenes.arn },
    ]
  })
}

resource "aws_lambda_function" "api" {
  function_name    = "jadg-terraform-api"
  role             = aws_iam_role.api.arn
  runtime          = "python3.12"
  handler          = "api.lambda_handler"
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256

  environment {
    variables = { BUCKET = aws_s3_bucket.imagenes.bucket }
  }
}

resource "aws_lambda_function_url" "api" {
  function_name      = aws_lambda_function.api.function_name
  authorization_type = "NONE"

  cors {
    allow_origins = ["*"]
    allow_methods = ["GET", "POST"]
    allow_headers = ["content-type"]
  }
}

# Una Function URL pública necesita los dos permisos (InvokeFunctionUrl + InvokeFunction vía URL)
resource "aws_lambda_permission" "api_url" {
  statement_id           = "public-url"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.api.function_name
  principal              = "*"
  function_url_auth_type = "NONE"
}

resource "aws_lambda_permission" "api_invoke" {
  statement_id             = "public-invoke"
  action                   = "lambda:InvokeFunction"
  function_name            = aws_lambda_function.api.function_name
  principal                = "*"
  invoked_via_function_url = true
}

# ---------- Bucket de la web (static website) ----------

resource "aws_s3_bucket" "web" {
  bucket        = "jadg-terraform-web"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "web" {
  bucket                  = aws_s3_bucket.web.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = false
  restrict_public_buckets = false
}

resource "aws_s3_bucket_policy" "web" {
  bucket = aws_s3_bucket.web.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = "*"
      Action    = "s3:GetObject"
      Resource  = "${aws_s3_bucket.web.arn}/*"
    }]
  })

  depends_on = [aws_s3_bucket_public_access_block.web]
}

resource "aws_s3_bucket_website_configuration" "web" {
  bucket = aws_s3_bucket.web.id

  index_document {
    suffix = "index.html"
  }
}

resource "aws_s3_object" "index" {
  bucket       = aws_s3_bucket.web.id
  key          = "index.html"
  source       = "${path.module}/web/index.html"
  etag         = filemd5("${path.module}/web/index.html")
  content_type = "text/html; charset=utf-8"
}

# La URL de la API se genera al desplegar, por eso va en un archivo aparte
resource "aws_s3_object" "config" {
  bucket        = aws_s3_bucket.web.id
  key           = "config.js"
  content       = "window.API_URL = ${jsonencode(aws_lambda_function_url.api.function_url)};"
  content_type  = "application/javascript"
  cache_control = "no-cache"
}

# ---------- Salidas ----------

output "bucket" {
  value = aws_s3_bucket.imagenes.bucket
}

output "api_url" {
  value = aws_lambda_function_url.api.function_url
}

output "web_url" {
  value = "http://${aws_s3_bucket_website_configuration.web.website_endpoint}"
}
