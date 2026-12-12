import io
import json
import os
import sys
import time
from datetime import datetime, timezone

import boto3
from PIL import Image, ImageOps

REGION = os.environ.get('AWS_REGION', 'us-east-1')
# Llegan por variable desde la Lambda (containerOverrides) — una Task por imagen
SOURCE_BUCKET = os.environ.get('SOURCE_BUCKET')
SOURCE_KEY = os.environ.get('SOURCE_KEY')
# Fijas en la Task Definition
DEST_BUCKET = os.environ.get('DEST_BUCKET', 'jadg-thumbs-miniaturas')
TABLE_NAME = os.environ.get('TABLE_NAME', 'jadg-thumbs-registros')
THUMB_SIZE = int(os.environ.get('THUMB_SIZE', '200'))
MAX_PIXELS = 50_000_000  # evita bombas de descompresión

Image.MAX_IMAGE_PIXELS = MAX_PIXELS

s3 = boto3.client('s3', region_name=REGION)
table = boto3.resource('dynamodb', region_name=REGION).Table(TABLE_NAME)


def now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def task_arn():
    # ECS inyecta esta URL en Fargate; fuera de ECS (pruebas locales) no existe
    url = os.environ.get('ECS_CONTAINER_METADATA_URI_V4')
    if not url:
        return 'local'
    try:
        from urllib.request import urlopen
        with urlopen(f'{url}/task', timeout=2) as r:
            meta = json.load(r)
        return f"{meta.get('TaskARN')} ({meta.get('AvailabilityZone')})"
    except Exception:
        return 'desconocido'


def registrar(estado, detalle, **campos):
    """Agrega un evento al historial de la imagen y lo imprime en CloudWatch."""
    evento = {'ts': now(), 'etapa': 'contenedor', 'estado': estado, 'detalle': detalle}
    expr = 'SET #estado = :e, actualizado = :t, eventos = list_append(if_not_exists(eventos, :vacio), :ev)'
    valores = {':e': estado, ':t': evento['ts'], ':ev': [evento], ':vacio': []}
    nombres = {'#estado': 'estado'}
    for i, (k, v) in enumerate(campos.items()):
        expr += f', #c{i} = :c{i}'
        nombres[f'#c{i}'] = k
        valores[f':c{i}'] = v
    table.update_item(
        Key={'id': SOURCE_KEY}, UpdateExpression=expr,
        ExpressionAttributeNames=nombres, ExpressionAttributeValues=valores,
    )
    print(json.dumps({'registro': {'id': SOURCE_KEY, **evento, **campos}}, ensure_ascii=False, default=str))


def generar_miniatura(datos):
    img = Image.open(io.BytesIO(datos))
    formato_original = img.format
    img = ImageOps.exif_transpose(img)  # respeta la orientación de fotos de celular
    ancho, alto = img.size
    img.thumbnail((THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS)

    salida = io.BytesIO()
    if img.mode in ('RGBA', 'LA', 'P'):
        img.save(salida, format='PNG', optimize=True)
        ext, content_type = 'png', 'image/png'
    else:
        img.convert('RGB').save(salida, format='JPEG', quality=85, optimize=True)
        ext, content_type = 'jpg', 'image/jpeg'
    return salida.getvalue(), ext, content_type, formato_original, (ancho, alto), img.size


def main():
    if not SOURCE_BUCKET or not SOURCE_KEY:
        print(json.dumps({'error': 'Faltan las variables SOURCE_BUCKET y SOURCE_KEY'}))
        return 2

    inicio = time.monotonic()
    registrar('PROCESANDO', f'Contenedor iniciado, leyendo s3://{SOURCE_BUCKET}/{SOURCE_KEY}', task=task_arn())
    try:
        obj = s3.get_object(Bucket=SOURCE_BUCKET, Key=SOURCE_KEY)
        datos = obj['Body'].read()
        miniatura, ext, content_type, formato, dim_orig, dim_mini = generar_miniatura(datos)

        dest_key = f"{SOURCE_KEY.rsplit('.', 1)[0]}.{ext}"
        s3.put_object(
            Bucket=DEST_BUCKET, Key=dest_key, Body=miniatura, ContentType=content_type,
            Metadata={'origen': f's3://{SOURCE_BUCKET}/{SOURCE_KEY}'},
        )
        duracion = int((time.monotonic() - inicio) * 1000)
        registrar(
            'COMPLETADO',
            f'Miniatura {dim_mini[0]}x{dim_mini[1]} guardada en s3://{DEST_BUCKET}/{dest_key} en {duracion} ms',
            bucket_destino=DEST_BUCKET, key_miniatura=dest_key,
            formato_original=formato or 'desconocido',
            dimensiones_original=f'{dim_orig[0]}x{dim_orig[1]}',
            dimensiones_miniatura=f'{dim_mini[0]}x{dim_mini[1]}',
            bytes_original=len(datos), bytes_miniatura=len(miniatura),
            duracion_ms=duracion,
        )
        return 0
    except Exception as e:
        registrar('ERROR', f'{type(e).__name__}: {e}')
        return 1


if __name__ == '__main__':
    sys.exit(main())
