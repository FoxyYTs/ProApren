import base64
import json
import os
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from botocore.config import Config

REGION = os.environ.get('AWS_REGION', 'us-east-1')
ORIGIN_BUCKET = os.environ.get('ORIGIN_BUCKET', 'jadg-thumbs-originales')
THUMBS_BUCKET = os.environ.get('THUMBS_BUCKET', 'jadg-thumbs-miniaturas')
TABLE_NAME = os.environ.get('TABLE_NAME', 'jadg-thumbs-registros')
MAX_MB = int(os.environ.get('MAX_MB', '10'))
URL_EXPIRA = 900  # segundos
TIPOS = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/gif': 'gif', 'image/bmp': 'bmp'}

# Endpoint regional + firma v4: evita redirecciones 307 del endpoint global que rompen CORS en el navegador
s3 = boto3.client('s3', region_name=REGION, endpoint_url=f'https://s3.{REGION}.amazonaws.com',
                  config=Config(signature_version='s3v4'))
table = boto3.resource('dynamodb', region_name=REGION).Table(TABLE_NAME)


def now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def to_json(item):
    # DynamoDB devuelve los números como Decimal
    if isinstance(item, list):
        return [to_json(i) for i in item]
    if isinstance(item, dict):
        return {k: to_json(v) for k, v in item.items()}
    if isinstance(item, Decimal):
        return int(item) if item % 1 == 0 else float(item)
    return item


def log(paso, **datos):
    """Una línea JSON por paso: CloudWatch la muestra expandible con el cuerpo completo."""
    print(json.dumps({'paso': paso, **datos}, ensure_ascii=False, default=str))


def respuesta(status, body):
    # Los headers CORS los agrega la configuración de la Function URL; no repetirlos aquí
    log('RESPUESTA', status=status, body=body)
    return {'statusCode': status, 'headers': {'Content-Type': 'application/json'},
            'body': json.dumps(body, ensure_ascii=False, default=str)}


def con_urls(item):
    item = to_json(item)
    item['url_original'] = s3.generate_presigned_url(
        'get_object', Params={'Bucket': item.get('bucket_origen', ORIGIN_BUCKET), 'Key': item['id']},
        ExpiresIn=URL_EXPIRA)
    if item.get('key_miniatura'):
        item['url_miniatura'] = s3.generate_presigned_url(
            'get_object', Params={'Bucket': item.get('bucket_destino', THUMBS_BUCKET), 'Key': item['key_miniatura']},
            ExpiresIn=URL_EXPIRA)
    return item


def crear_subida(datos):
    nombre = str(datos.get('nombre', 'imagen'))[:120]
    tipo = datos.get('tipo', '')
    tamano = int(datos.get('tamano', 0))
    if tipo not in TIPOS:
        return respuesta(400, {'error': f'Tipo no permitido ({tipo}). Usa JPG, PNG, WEBP, GIF o BMP.'})
    if tamano <= 0 or tamano > MAX_MB * 1024 * 1024:
        return respuesta(400, {'error': f'La imagen debe pesar entre 1 byte y {MAX_MB} MB.'})

    base = re.sub(r'[^a-zA-Z0-9_-]+', '-', nombre.rsplit('.', 1)[0]).strip('-')[:40] or 'imagen'
    key = f'{uuid.uuid4().hex[:8]}-{base}.{TIPOS[tipo]}'
    evento = {'ts': now(), 'etapa': 'api', 'estado': 'PENDIENTE',
              'detalle': f'URL de subida generada para "{nombre}" ({tamano} bytes), vence en {URL_EXPIRA // 60} min'}
    item = {'id': key, 'nombre_original': nombre, 'estado': 'PENDIENTE', 'creado': evento['ts'],
            'actualizado': evento['ts'], 'bucket_origen': ORIGIN_BUCKET, 'bytes_original': tamano,
            'eventos': [evento]}
    table.put_item(Item=item)
    log('REGISTRO_DYNAMODB', tabla=TABLE_NAME, registro=item)

    # POST prefirmado con condiciones: S3 rechaza archivos de otro tipo o más pesados
    upload = s3.generate_presigned_post(
        ORIGIN_BUCKET, key,
        Fields={'Content-Type': tipo},
        Conditions=[{'Content-Type': tipo}, ['content-length-range', 1, MAX_MB * 1024 * 1024]],
        ExpiresIn=URL_EXPIRA,
    )
    return respuesta(201, {'id': key, 'upload': upload, 'registro': {'id': key, **evento}})


def listar():
    items, kwargs = [], {}
    while True:
        page = table.scan(**kwargs)
        items += page['Items']
        if 'LastEvaluatedKey' not in page:
            break
        kwargs['ExclusiveStartKey'] = page['LastEvaluatedKey']
    items.sort(key=lambda i: i.get('creado', ''), reverse=True)
    imagenes = [con_urls(i) for i in items[:100]]
    resumen = {}
    for i in items:
        resumen[i.get('estado', '?')] = resumen.get(i.get('estado', '?'), 0) + 1
    return respuesta(200, {'total': len(items), 'resumen': resumen, 'imagenes': imagenes,
                           'registro': {'ts': now(), 'etapa': 'api', 'detalle': f'Listadas {len(imagenes)} de {len(items)} imágenes'}})


def detalle(image_id):
    item = table.get_item(Key={'id': image_id}).get('Item')
    if not item:
        return respuesta(404, {'error': f'No existe la imagen {image_id}'})
    return respuesta(200, con_urls(item))


def lambda_handler(event, context):
    metodo = event.get('requestContext', {}).get('http', {}).get('method', 'GET')
    ruta = event.get('rawPath', '/').rstrip('/') or '/'
    query = event.get('queryStringParameters') or {}
    http = event.get('requestContext', {}).get('http', {})
    log('PETICION_RECIBIDA', request_id=context.aws_request_id, metodo=metodo, ruta=ruta, query=query,
        ip_origen=http.get('sourceIp'), user_agent=http.get('userAgent'),
        origen=(event.get('headers') or {}).get('origin'), body=event.get('body'))
    try:
        if metodo == 'GET' and ruta in ('/', '/salud'):
            return respuesta(200, {'ok': True, 'servicio': 'jadg-thumbs-api', 'ts': now(),
                                   'buckets': [ORIGIN_BUCKET, THUMBS_BUCKET], 'tabla': TABLE_NAME})
        if metodo == 'POST' and ruta == '/subidas':
            body = event.get('body') or '{}'
            if event.get('isBase64Encoded'):
                body = base64.b64decode(body).decode()
            return crear_subida(json.loads(body))
        if metodo == 'GET' and ruta == '/imagenes':
            return listar()
        if metodo == 'GET' and ruta == '/imagen' and query.get('id'):
            return detalle(query['id'])
        return respuesta(404, {'error': f'Ruta no encontrada: {metodo} {ruta}'})
    except (ValueError, json.JSONDecodeError) as e:
        return respuesta(400, {'error': f'Petición inválida: {e}'})
    except Exception as e:
        log('ERROR', tipo=type(e).__name__, error=str(e))
        return respuesta(500, {'error': f'{type(e).__name__}: {e}', 'request_id': context.aws_request_id})
