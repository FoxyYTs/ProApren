variable "name" {
  type = string
}

variable "region" {
  type = string
}

variable "app_dir" {
  description = "Carpeta con el Dockerfile de la API"
  type        = string
}

resource "aws_ecr_repository" "this" {
  name                 = var.name
  image_tag_mutability = "IMMUTABLE"
  force_delete         = true # terraform destroy borra el repo aunque tenga imágenes

  image_scanning_configuration {
    scan_on_push = true
  }
}

locals {
  # El tag es el hash del código: si cambia la app, cambia el tag y la Task Definition,
  # y ECS despliega la imagen nueva (con :latest ECS no se entera del cambio).
  app_files = sort(concat(tolist(fileset(var.app_dir, "{Dockerfile,requirements.txt}")), tolist(fileset(var.app_dir, "src/**/*.py"))))
  tag       = substr(sha1(join("", [for f in local.app_files : filesha1("${var.app_dir}/${f}")])), 0, 12)
  image_uri = "${aws_ecr_repository.this.repository_url}:${local.tag}"
  registry  = split("/", aws_ecr_repository.this.repository_url)[0]
}

# Construye y sube la imagen dentro del mismo apply: el ECS Service depende de esto,
# así que nunca arranca apuntando a una imagen que todavía no existe en ECR.
resource "terraform_data" "push" {
  input            = local.image_uri
  triggers_replace = [local.image_uri]

  provisioner "local-exec" {
    command = <<-EOT
      set -e
      aws ecr get-login-password --region ${var.region} | docker login --username AWS --password-stdin ${local.registry}
      docker build --platform linux/amd64 -t ${local.image_uri} "${var.app_dir}"
      docker push ${local.image_uri}
    EOT
  }
}

output "image_uri" {
  # Sale de terraform_data (no de local) para que quien la use espere al push
  value = terraform_data.push.output
}
