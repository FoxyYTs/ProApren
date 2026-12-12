variable "prefix" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "public_subnet_ids" {
  type = list(string)
}

variable "app_port" {
  type = number
}

resource "aws_security_group" "alb" {
  name        = "${var.prefix}-sg-alb"
  description = "HTTP 80 desde internet hacia el ALB"
  vpc_id      = var.vpc_id
  tags        = { Name = "${var.prefix}-sg-alb" }
}

resource "aws_vpc_security_group_ingress_rule" "http" {
  security_group_id = aws_security_group.alb.id
  description       = "HTTP desde internet"
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 80
  to_port           = 80
  ip_protocol       = "tcp"
}

# La salida del ALB hacia las Tasks se declara en el módulo ecs (necesita el SG de ECS)

resource "aws_lb" "this" {
  name               = "${var.prefix}-alb"
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = var.public_subnet_ids
}

resource "aws_lb_target_group" "api" {
  name        = "${var.prefix}-tg-${var.app_port}"
  port        = var.app_port
  protocol    = "HTTP"
  vpc_id      = var.vpc_id
  target_type = "ip" # Fargate (awsvpc) registra IPs, no instancias

  deregistration_delay = 15

  health_check {
    path                = "/health"
    matcher             = "200"
    interval            = 15
    healthy_threshold   = 2
    unhealthy_threshold = 3
  }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.this.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.api.arn
  }
}

output "alb_sg_id" {
  value = aws_security_group.alb.id
}

# Sale del listener para que el ECS Service espere a que exista (si no, falla al registrar)
output "target_group_arn" {
  value = aws_lb_listener.http.default_action[0].target_group_arn
}

output "dns_name" {
  value = aws_lb.this.dns_name
}
