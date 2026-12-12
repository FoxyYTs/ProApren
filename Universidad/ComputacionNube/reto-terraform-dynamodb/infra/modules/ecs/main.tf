data "aws_vpc" "this" {
  id = var.vpc_id
}

# ---------- Security group: solo el ALB puede entrar ----------

resource "aws_security_group" "tasks" {
  name        = "${var.prefix}-sg-tasks"
  description = "Tasks de la API: entrada solo desde el SG del ALB"
  vpc_id      = var.vpc_id
  tags        = { Name = "${var.prefix}-sg-tasks" }
}

resource "aws_vpc_security_group_ingress_rule" "from_alb" {
  security_group_id            = aws_security_group.tasks.id
  description                  = "Puerto de la API desde el ALB"
  referenced_security_group_id = var.alb_sg_id
  from_port                    = var.app_port
  to_port                      = var.app_port
  ip_protocol                  = "tcp"
}

resource "aws_vpc_security_group_egress_rule" "alb_to_tasks" {
  security_group_id            = var.alb_sg_id
  description                  = "ALB hacia las Tasks"
  referenced_security_group_id = aws_security_group.tasks.id
  from_port                    = var.app_port
  to_port                      = var.app_port
  ip_protocol                  = "tcp"
}

# HTTPS hacia los endpoints de la VPC (ECR, Logs)
resource "aws_vpc_security_group_egress_rule" "https_vpc" {
  security_group_id = aws_security_group.tasks.id
  description       = "HTTPS a los endpoints de interfaz"
  cidr_ipv4         = data.aws_vpc.this.cidr_block
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
}

# HTTPS hacia S3 y DynamoDB por los endpoints gateway (sus IPs vienen en prefix lists)
data "aws_prefix_list" "gateway" {
  for_each = toset(["s3", "dynamodb"])
  name     = "com.amazonaws.${var.region}.${each.key}"
}

resource "aws_vpc_security_group_egress_rule" "https_gateway" {
  for_each          = data.aws_prefix_list.gateway
  security_group_id = aws_security_group.tasks.id
  description       = "HTTPS a ${each.key} por el endpoint gateway"
  prefix_list_id    = each.value.id
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
}

# ---------- IAM ----------

data "aws_iam_policy_document" "assume_ecs" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

# Execution role: lo usa ECS para bajar la imagen de ECR y escribir logs
resource "aws_iam_role" "execution" {
  name               = "${var.prefix}-ecs-execution-role"
  assume_role_policy = data.aws_iam_policy_document.assume_ecs.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# Task role: lo usa la app. Solo las 4 acciones que hace, solo sobre esta tabla.
resource "aws_iam_role" "task" {
  name               = "${var.prefix}-ecs-task-role"
  assume_role_policy = data.aws_iam_policy_document.assume_ecs.json
}

resource "aws_iam_role_policy" "dynamodb" {
  name = "dynamodb-tasks"
  role = aws_iam_role.task.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:DeleteItem", "dynamodb:Scan"]
      Resource = var.table_arn
    }]
  })
}

# ---------- ECS ----------

resource "aws_cloudwatch_log_group" "api" {
  name              = "/ecs/${var.prefix}-api"
  retention_in_days = 7
}

resource "aws_ecs_cluster" "this" {
  name = "${var.prefix}-cluster"
}

resource "aws_ecs_task_definition" "api" {
  family                   = "${var.prefix}-api"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([{
    name         = "api"
    image        = var.image
    essential    = true
    portMappings = [{ containerPort = var.app_port, protocol = "tcp" }]
    environment = [
      { name = "TABLE_NAME", value = var.table_name },
      { name = "AWS_REGION", value = var.region },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.api.name
        awslogs-region        = var.region
        awslogs-stream-prefix = "api"
      }
    }
  }])
}

resource "aws_ecs_service" "api" {
  name            = "${var.prefix}-api"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [aws_security_group.tasks.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = var.target_group_arn
    container_name   = "api"
    container_port   = var.app_port
  }

  health_check_grace_period_seconds = 30

  # Si el despliegue no se estabiliza, ECS vuelve solo a la revisión anterior
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  # El apply termina cuando las Tasks están sanas detrás del ALB: lista para la demo
  wait_for_steady_state = true

  depends_on = [aws_iam_role_policy.dynamodb, aws_iam_role_policy_attachment.execution]
}
