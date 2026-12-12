data "aws_caller_identity" "actual" {}

locals {
  prefijo = "jyj-musica"
  region  = "us-east-1"
  # Endpoint REST de S3: sirve HTTPS sin CloudFront (Spotify exige HTTPS en la redirect URI)
  web_url = "https://${aws_s3_bucket.web.bucket_regional_domain_name}/index.html"

  # Nova Micro principal y Nova Lite de respaldo, ambos por inference profile multirregión
  modelos       = ["amazon.nova-micro-v1:0", "amazon.nova-lite-v1:0"]
  regiones_perf = ["us-east-1", "us-east-2", "us-west-2"] # regiones a las que enruta el profile "us."
}

# ---------- Frontend: bucket S3 ----------

resource "aws_s3_bucket" "web" {
  bucket        = "${local.prefijo}-web" # sin puntos: el certificado *.s3.amazonaws.com no cubre subdominios con puntos
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "web" {
  bucket                  = aws_s3_bucket.web.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = false
  restrict_public_buckets = false
}

# Lectura pública solo de los dos archivos de la página, no de todo el bucket
resource "aws_s3_bucket_policy" "web" {
  bucket = aws_s3_bucket.web.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = "*"
      Action    = "s3:GetObject"
      Resource  = ["${aws_s3_bucket.web.arn}/index.html", "${aws_s3_bucket.web.arn}/config.js"]
    }]
  })

  depends_on = [aws_s3_bucket_public_access_block.web]
}

resource "aws_s3_object" "index" {
  bucket        = aws_s3_bucket.web.id
  key           = "index.html"
  source        = "${path.module}/../web/index.html"
  etag          = filemd5("${path.module}/../web/index.html")
  content_type  = "text/html; charset=utf-8"
  cache_control = "no-cache"
}

# Valores que solo existen al desplegar (URL de la API) van aparte del HTML
resource "aws_s3_object" "config" {
  bucket = aws_s3_bucket.web.id
  key    = "config.js"
  content = "window.CONFIG = ${jsonencode({
    apiUrl          = "${aws_apigatewayv2_api.api.api_endpoint}/clasificar"
    apiBase         = aws_apigatewayv2_api.api.api_endpoint
    spotifyClientId = var.spotify_client_id
    redirectUri     = local.web_url
  })};"
  content_type  = "application/javascript"
  cache_control = "no-cache"
}

# ---------- Lambda: clasificación con Bedrock ----------

# Un solo zip con las dos Lambdas: refinar.py importa los prompts y helpers de clasificar.py
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda"
  excludes    = ["test_clasificar.py", "test_refinar.py", "__pycache__/**", ".venv/**", ".pytest_cache/**"]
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

resource "aws_iam_role" "lambda" {
  name               = "${local.prefijo}-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.assume_lambda.json
}

resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Con inference profile hay que permitir el profile Y el modelo en cada región de destino
locals {
  politica_bedrock = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = "bedrock:InvokeModel"
      Resource = concat(
        [for m in local.modelos : "arn:aws:bedrock:${local.region}:${data.aws_caller_identity.actual.account_id}:inference-profile/us.${m}"],
        flatten([for r in local.regiones_perf : [for m in local.modelos : "arn:aws:bedrock:${r}::foundation-model/${m}"]])
      )
    }]
  })
}

resource "aws_iam_role_policy" "bedrock" {
  name   = "invocar-nova"
  role   = aws_iam_role.lambda.id
  policy = local.politica_bedrock
}

# La API solo encola y lee resultados del refinado
resource "aws_iam_role_policy" "api_refinado" {
  name = "encolar-y-leer-refinado"
  role = aws_iam_role.lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "sqs:SendMessage", Resource = aws_sqs_queue.refinar.arn },
      { Effect = "Allow", Action = "dynamodb:Query", Resource = aws_dynamodb_table.refinado.arn },
    ]
  })
}

resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${local.prefijo}-clasificar"
  retention_in_days = 7
}

resource "aws_lambda_function" "clasificar" {
  function_name    = "${local.prefijo}-clasificar"
  role             = aws_iam_role.lambda.arn
  runtime          = "python3.12"
  handler          = "clasificar.lambda_handler"
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  timeout          = 29 # el máximo que espera API Gateway
  memory_size      = 256

  environment {
    variables = {
      MODEL_ID          = "us.${local.modelos[0]}"
      FALLBACK_MODEL_ID = "us.${local.modelos[1]}"
      COLA_URL          = aws_sqs_queue.refinar.url
      TABLA_REFINADO    = aws_dynamodb_table.refinado.name
    }
  }

  depends_on = [aws_cloudwatch_log_group.lambda, aws_iam_role_policy_attachment.lambda_logs]
}

# ---------- Refinado del mood con letras: cola FIFO → worker → DynamoDB ----------

# Caché de letras de LRCLIB por id de canción ("" = LRCLIB no la tiene)
resource "aws_dynamodb_table" "letras" {
  name         = "${local.prefijo}-letras"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"

  attribute {
    name = "id"
    type = "S"
  }

  ttl {
    attribute_name = "expira" # 30 días
    enabled        = true
  }
}

# Moods corregidos por trabajo (un análisis); la página los consulta con GET /refinar/{trabajo}
resource "aws_dynamodb_table" "refinado" {
  name         = "${local.prefijo}-refinado"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "trabajo"
  range_key    = "cancion"

  attribute {
    name = "trabajo"
    type = "S"
  }

  attribute {
    name = "cancion"
    type = "S"
  }

  ttl {
    attribute_name = "expira" # 1 día
    enabled        = true
  }
}

resource "aws_sqs_queue" "refinar_dlq" {
  name                      = "${local.prefijo}-refinar-dlq.fifo"
  fifo_queue                = true
  message_retention_seconds = 345600 # 4 días para revisar qué falló
}

# FIFO con un solo MessageGroupId: Lambda entrega un mensaje a la vez, así LRCLIB recibe
# una sola petición a la vez sin reservar concurrencia (la cuenta tiene un límite de 10 compartido)
resource "aws_sqs_queue" "refinar" {
  name                        = "${local.prefijo}-refinar.fifo"
  fifo_queue                  = true
  content_based_deduplication = true
  visibility_timeout_seconds  = 540   # 6 × timeout del worker, como recomienda AWS
  message_retention_seconds   = 86400 # si nadie lo procesa en un día, ya no sirve

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.refinar_dlq.arn
    maxReceiveCount     = 3
  })
}

resource "aws_iam_role" "worker" {
  name               = "${local.prefijo}-worker-role"
  assume_role_policy = data.aws_iam_policy_document.assume_lambda.json
}

resource "aws_iam_role_policy_attachment" "worker_logs" {
  role       = aws_iam_role.worker.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "worker_bedrock" {
  name   = "invocar-nova"
  role   = aws_iam_role.worker.id
  policy = local.politica_bedrock
}

resource "aws_iam_role_policy" "worker_datos" {
  name = "cola-y-tablas"
  role = aws_iam_role.worker.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes", "sqs:ChangeMessageVisibility"]
        Resource = aws_sqs_queue.refinar.arn
      },
      { Effect = "Allow", Action = ["dynamodb:BatchGetItem", "dynamodb:BatchWriteItem"], Resource = aws_dynamodb_table.letras.arn },
      { Effect = "Allow", Action = "dynamodb:BatchWriteItem", Resource = aws_dynamodb_table.refinado.arn },
    ]
  })
}

resource "aws_cloudwatch_log_group" "worker" {
  name              = "/aws/lambda/${local.prefijo}-refinar"
  retention_in_days = 7
}

resource "aws_lambda_function" "refinar" {
  function_name    = "${local.prefijo}-refinar"
  role             = aws_iam_role.worker.arn
  runtime          = "python3.12"
  handler          = "refinar.lambda_handler"
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  timeout          = 90 # 10 canciones × ~0,5 s de LRCLIB + reintentos por 503 + Nova
  memory_size      = 256

  environment {
    variables = {
      MODEL_ID          = "us.${local.modelos[0]}"
      FALLBACK_MODEL_ID = "us.${local.modelos[1]}"
      TABLA_LETRAS      = aws_dynamodb_table.letras.name
      TABLA_REFINADO    = aws_dynamodb_table.refinado.name
    }
  }

  depends_on = [aws_cloudwatch_log_group.worker, aws_iam_role_policy_attachment.worker_logs]
}

resource "aws_lambda_event_source_mapping" "refinar" {
  event_source_arn = aws_sqs_queue.refinar.arn
  function_name    = aws_lambda_function.refinar.arn
  batch_size       = 1

  depends_on = [aws_iam_role_policy.worker_datos]
}

# ---------- API Gateway (HTTP API) ----------

resource "aws_apigatewayv2_api" "api" {
  name          = "${local.prefijo}-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = concat(["https://${aws_s3_bucket.web.bucket_regional_domain_name}"], var.cors_extra)
    allow_methods = ["GET", "POST", "OPTIONS"]
    allow_headers = ["content-type"]
    max_age       = 3600
  }
}

resource "aws_apigatewayv2_integration" "lambda" {
  api_id                 = aws_apigatewayv2_api.api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.clasificar.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "clasificar" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "POST /clasificar"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_route" "refinar" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "POST /refinar"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_apigatewayv2_route" "refinado" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "GET /refinar/{trabajo}"
  target    = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/apigateway/${local.prefijo}-api"
  retention_in_days = 7
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.api.id
  name        = "$default"
  auto_deploy = true

  # Tope de gasto: cada petición es una llamada a Bedrock
  default_route_settings {
    throttling_burst_limit = 10
    throttling_rate_limit  = 5
  }

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.api.arn
    format = jsonencode({
      requestId = "$context.requestId", ip = "$context.identity.sourceIp", ruta = "$context.routeKey",
      status    = "$context.status", latenciaMs = "$context.responseLatency", error = "$context.integrationErrorMessage"
    })
  }
}

resource "aws_lambda_permission" "api" {
  statement_id  = "AllowApiGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.clasificar.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.api.execution_arn}/*/*" # las 3 rutas de esta API
}
