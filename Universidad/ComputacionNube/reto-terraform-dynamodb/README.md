# Reto Terraform — API de tareas en ECS Fargate + DynamoDB (`jyj-`)

Toda la infraestructura está en Terraform, con estado remoto compartido en S3 y bloqueo nativo.

```
Internet → ALB (subredes públicas, :80) → ECS Fargate x2 (subredes privadas, :8080) → DynamoDB
                                              │ sin NAT: ECR, S3, Logs y DynamoDB por VPC endpoints
```

## Estructura

```
bootstrap/          bucket del estado remoto (se aplica una sola vez, estado local)
app/                API Flask + Dockerfile + tests
infra/
  backend.tf        backend S3 con use_lockfile = true
  main.tf           compone los módulos
  modules/
    network/        VPC, 2 subredes públicas, 2 privadas, IGW, endpoints (S3, DynamoDB, ECR, Logs)
    dynamodb/       tabla jyj-reto-tasks (PK id, on-demand)
    ecr/            repositorio + build y push de la imagen dentro del apply
    alb/            ALB, target group (/health), listener :80, SG del ALB
    ecs/            cluster, Task Definition, Service, SG de Tasks, roles IAM, log group
```

## Requisitos (en la máquina que hace el apply)

- Terraform >= 1.10 (por `use_lockfile`)
- AWS CLI con credenciales de la cuenta
- Docker corriendo (el módulo `ecr` construye y sube la imagen)

## 1. Estado remoto (una sola vez, lo hace un solo integrante)

```bash
cd bootstrap
terraform init
terraform apply     # crea jyj-reto-tfstate-<account_id>
```

El bucket tiene versionado, cifrado, bloqueo de acceso público y `prevent_destroy`. No se borra con el resto de la infraestructura.

## 2. Desplegar (cualquiera de los dos)

```bash
cd infra
terraform init      # se conecta al estado compartido en S3
terraform plan
terraform apply     # ~5 min; termina cuando las Tasks están sanas detrás del ALB
terraform output api_url
```

**Bloqueo:** mientras uno hace `plan` o `apply`, Terraform escribe `terraform.tfstate.tflock` en el bucket. Si el otro intenta al mismo tiempo, recibe `Error acquiring the state lock` en vez de pisar el estado.

## 3. Probar

```bash
URL=$(terraform output -raw api_url)
curl $URL/health
curl -X POST $URL/tasks -H 'Content-Type: application/json' -d '{"texto":"Preparar la demo"}'
curl $URL/tasks
curl $URL/tasks/<id>
curl -X DELETE $URL/tasks/<id>

# Ver que el dato está en DynamoDB
aws dynamodb scan --table-name $(terraform output -raw table_name)
```

## 4. Destruir

```bash
terraform destroy   # borra todo menos el bucket del estado
```

## Decisiones

| Decisión | Por qué |
|---|---|
| **VPC endpoints en vez de NAT Gateway** | Las subredes privadas no tienen salida a internet: las Tasks solo alcanzan ECR, S3, Logs y DynamoDB. Además, no gasta Elastic IP (la cuota de la cuenta compartida es 5) |
| **Tag de imagen = hash del código** | Si cambia `app/`, cambia el tag y la Task Definition, y ECS despliega la imagen nueva. Con `:latest`, ECS no se entera del cambio |
| **Build y push dentro del apply** (`terraform_data` + `local-exec`) | Resuelve el orden ECR → imagen → Service en un solo `terraform apply` desde una carpeta limpia |
| **Task role con 4 acciones sobre una tabla** | Mínimo privilegio: `PutItem`, `GetItem`, `DeleteItem` y `Scan` sobre el ARN de `jyj-reto-tasks` |
| **SG encadenados** | ALB: 80 desde internet → Tasks: 8080 solo desde el SG del ALB → salida solo HTTPS a endpoints |
| **`TABLE_NAME` por variable de entorno** | La app no arranca sin ella; el mismo contenedor sirve en cualquier cuenta |
| **`wait_for_steady_state` + circuit breaker** | `apply` no termina hasta que la API responde; si la imagen está rota, ECS vuelve a la versión anterior |

**Otra cuenta:** cambiar `bucket` en `infra/backend.tf` por `jyj-reto-tfstate-<nuevo_account_id>`, o usar `terraform init -backend-config="bucket=..."`.

## Tests de la app

```bash
cd app
uv run --no-project --with Flask==3.1.2 --with boto3==1.40.55 --with 'moto[dynamodb]' --with pytest python -m pytest -q
```
