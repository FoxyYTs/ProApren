# Terraform — S3 + Lambda con interfaz web

Al subir una imagen a S3, una Lambda imprime el nombre del archivo. Una página web permite subir imágenes y ver lo que imprimió la Lambda.

```
Navegador ─▶ S3 jadg-terraform-web (página)
          ─▶ Lambda jadg-terraform-api (Function URL) ─▶ POST prefirmado
          ─▶ S3 jadg-terraform-imagenes/uploads/ ─(ObjectCreated)─▶ Lambda jadg-terraform-imprimir-nombre
                                                                   ├─ print("Archivo subido: …") → CloudWatch
                                                                   └─ registros/<nombre>.json  → lo lee la web
```

| Archivo | Qué hace |
|---|---|
| `terraform.tf` | Providers `hashicorp/aws ~> 6.0` y `hashicorp/archive ~> 2.7` |
| `main.tf` | 21 recursos: 2 buckets, 2 Lambdas, Function URL, roles IAM, notificación S3, website |
| `lambda/handler.py` | Lambda disparada por S3 (solo `uploads/`) |
| `lambda/api.py` | `POST` → POST prefirmado (JPG/PNG/WEBP/GIF, máx. 10 MB) · `GET` → últimos 30 registros |
| `web/index.html` | Página de subida y galería (la URL de la API llega en `config.js`, generado por Terraform) |

## Uso

```bash
terraform init
terraform plan
terraform apply
terraform output web_url          # abrir en el navegador

# Sin la web
aws s3 cp foto.jpg s3://jadg-terraform-imagenes/uploads/
aws logs tail /aws/lambda/jadg-terraform-imprimir-nombre --follow

terraform destroy                 # borra todo, incluidas las imágenes
```

No subir a Git: `terraform.tfstate*`, `.terraform/`, `lambda.zip`.
