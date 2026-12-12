import base64
import json
import os
import re
import uuid

import boto3
from botocore.config import Config

BUCKET = os.environ["BUCKET"]
MAX_MB = 10
TIPOS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}

# Endpoint regional + firma v4: el endpoint global responde 307 y rompe CORS en el navegador
s3 = boto3.client("s3", endpoint_url=f"https://s3.{os.environ['AWS_REGION']}.amazonaws.com",
                  config=Config(signature_version="s3v4"))


def respuesta(status, body):
    # Los headers CORS los pone la Function URL
    return {"statusCode": status, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(body, ensure_ascii=False)}


def crear_subida(datos):
    tipo = datos.get("tipo", "")
    if tipo not in TIPOS:
        return respuesta(400, {"error": "Solo se permiten imágenes JPG, PNG, WEBP o GIF."})
    base = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(datos.get("nombre", "imagen")).rsplit(".", 1)[0]).strip("-")[:40]
    key = f"uploads/{uuid.uuid4().hex[:6]}-{base or 'imagen'}.{TIPOS[tipo]}"
    # Las condiciones hacen que S3 rechace otro tipo o un archivo más grande
    upload = s3.generate_presigned_post(
        BUCKET, key, Fields={"Content-Type": tipo},
        Conditions=[{"Content-Type": tipo}, ["content-length-range", 1, MAX_MB * 1024 * 1024]],
        ExpiresIn=300)
    return respuesta(201, {"key": key, "nombre": key.removeprefix("uploads/"), "upload": upload})


def listar():
    objs = s3.list_objects_v2(Bucket=BUCKET, Prefix="registros/").get("Contents", [])
    objs.sort(key=lambda o: o["LastModified"], reverse=True)
    registros = []
    for o in objs[:30]:  # shortcut: solo los 30 más recientes, paginar si se necesita más
        r = json.loads(s3.get_object(Bucket=BUCKET, Key=o["Key"])["Body"].read())
        r["url"] = s3.generate_presigned_url("get_object", Params={"Bucket": BUCKET, "Key": r["key"]}, ExpiresIn=900)
        registros.append(r)
    return respuesta(200, {"registros": registros})


def lambda_handler(event, context):
    metodo = event["requestContext"]["http"]["method"]
    try:
        if metodo == "POST":
            body = event.get("body") or "{}"
            if event.get("isBase64Encoded"):
                body = base64.b64decode(body).decode()
            return crear_subida(json.loads(body))
        if metodo == "GET":
            return listar()
        return respuesta(405, {"error": f"Método no permitido: {metodo}"})
    except json.JSONDecodeError:
        return respuesta(400, {"error": "El body debe ser JSON"})
