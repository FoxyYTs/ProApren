#!/bin/bash
# Referencia de comandos AWS CLI usados en clase
# Computación en la Nube — ING01215 — 2026-2

# ── Configuración inicial ────────────────────────────────────────────────────

aws configure
# Solicita: Access Key ID, Secret Access Key, región (us-east-1), formato (json)


# ── Inspección general de la cuenta ─────────────────────────────────────────

# Listar todas las instancias EC2 con estado e IP
aws ec2 describe-instances \
  --query "Reservations[*].Instances[*].[InstanceId,State.Name,PublicIpAddress,InstanceType,KeyName,LaunchTime]" \
  --output table

# Listar solo instancias running
aws ec2 describe-instances \
  --filters "Name=instance-state-name,Values=running" \
  --query "Reservations[*].Instances[*].[InstanceId,PublicIpAddress,KeyName,SecurityGroups[*].GroupName]" \
  --output json

# Listar security groups
aws ec2 describe-security-groups \
  --query "SecurityGroups[*].[GroupId,GroupName,Description]" \
  --output table

# Listar key pairs
aws ec2 describe-key-pairs \
  --query "KeyPairs[*].[KeyName,KeyType,CreateTime]" \
  --output table

# Listar buckets S3
aws s3 ls

# Listar roles IAM
aws iam list-roles \
  --query "Roles[*].[RoleName,Arn]" \
  --output table

# Ver políticas de un rol
aws iam list-attached-role-policies --role-name rol-para-instancias-ec2 --output table

# Ver instance profiles de un rol
aws iam list-instance-profiles-for-role \
  --role-name rol-para-instancias-ec2 \
  --query "InstanceProfiles[*].[InstanceProfileName,Arn]" \
  --output table


# ── Buscar AMI de Amazon Linux 2023 ─────────────────────────────────────────

aws ec2 describe-images \
  --owners amazon \
  --filters "Name=name,Values=al2023-ami-2023*x86_64*" "Name=state,Values=available" \
  --query "sort_by(Images, &CreationDate)[-1].[ImageId,Name]" \
  --output table
# Resultado usado: ami-0db1c5c6dc64eb019


# ── Lanzar una instancia EC2 ─────────────────────────────────────────────────

aws ec2 run-instances \
  --image-id ami-0db1c5c6dc64eb019 \
  --instance-type t3.micro \
  --key-name jadg-1-kp \
  --security-group-ids sg-00b428a96b6d0291e \
  --iam-instance-profile Name=rol-para-instancias-ec2 \
  --user-data file://userdata-flask-api.sh \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=jadg-flask-api}]' \
  --query "Instances[0].[InstanceId,InstanceType,State.Name]" \
  --output table


# ── Gestión de instancias ────────────────────────────────────────────────────

# Esperar a que una instancia esté running
aws ec2 wait instance-running --instance-ids i-027a5d9616a7e16e8

# Ver IP pública de una instancia
aws ec2 describe-instances \
  --instance-ids i-027a5d9616a7e16e8 \
  --query "Reservations[0].Instances[0].[InstanceId,State.Name,PublicIpAddress]" \
  --output table

# Iniciar instancia detenida
aws ec2 start-instances --instance-ids <INSTANCE_ID>

# Detener instancia
aws ec2 stop-instances --instance-ids <INSTANCE_ID>

# Terminar (eliminar) instancia
aws ec2 terminate-instances --instance-ids <INSTANCE_ID>


# ── Conexión SSH ─────────────────────────────────────────────────────────────

chmod 400 jadg-1-kp.pem
ssh -i jadg-1-kp.pem ec2-user@<IP_PUBLICA>

# Ver logs del servicio Flask dentro de la instancia
sudo journalctl -u jadg-flask-api -f
