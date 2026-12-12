import json
import os
import time
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import boto3

CLUSTER = os.environ.get('CLUSTER', 'jadg-thumbs-cluster')
TASK_DEFINITION = os.environ.get('TASK_DEFINITION', 'jadg-thumbs-task')  # sin revisión = la última ACTIVE
CONTAINER_NAME = os.environ.get('CONTAINER_NAME', 'jadg-thumbs-worker')
# Varias subredes en distintas AZ: Fargate reparte las Tasks y si una AZ falla usa otra
SUBNETS = [s.strip() for s in os.environ.get('SUBNETS', '').split(',') if s.strip()]
SECURITY_GROUPS = [s.strip() for s in os.environ.get('SECURITY_GROUPS', '').split(',') if s.strip()]
TABLE_NAME = os.environ.get('TABLE_NAME', 'jadg-thumbs-registros')
EXTENSIONES = ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp')
INTENTOS = 3

ecs = boto3.client('ecs')
table = boto3.resource('dynamodb').Table(TABLE_NAME)


def now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def log(paso, **datos):
    """Una línea JSON por paso: CloudWatch la muestra expandible con el cuerpo completo."""
    print(json.dumps({'paso': paso, **datos}, ensure_ascii=False, default=str))


def registrar(image_id, estado, detalle, **campos):
    """Agrega un evento al historial de la imagen; crea el registro si se subió por consola/CLI."""
    evento = {'ts': now(), 'etapa': 'lambda-trigger', 'estado': estado, 'detalle': detalle}
    expr = ('SET #estado = :e, actualizado = :t, creado = if_not_exists(creado, :t), '
            'nombre_original = if_not_exists(nombre_original, :n), '
            'eventos = list_append(if_not_exists(eventos, :vacio), :ev)')
    nombres = {'#estado': 'estado'}
    valores = {':e': estado, ':t': evento['ts'], ':n': image_id, ':ev': [evento], ':vacio': []}
    for i, (k, v) in enumerate(campos.items()):
        expr += f', #c{i} = :c{i}'
        nombres[f'#c{i}'] = k
        valores[f':c{i}'] = v
    table.update_item(Key={'id': image_id}, UpdateExpression=expr,
                      ExpressionAttributeNames=nombres, ExpressionAttributeValues=valores)
    registro = {'id': image_id, **evento, **campos}
    log('REGISTRO_DYNAMODB', tabla=TABLE_NAME, registro=registro)
    return registro


def lanzar_task(bucket, key):
    """RunTask con reintentos: Fargate puede responder 'failures' por falta de capacidad en una AZ."""
    ultimo_error = None
    for intento in range(1, INTENTOS + 1):
        peticion = dict(
            cluster=CLUSTER,
            taskDefinition=TASK_DEFINITION,
            launchType='FARGATE',
            count=1,
            networkConfiguration={'awsvpcConfiguration': {
                'subnets': SUBNETS,
                'securityGroups': SECURITY_GROUPS,
                'assignPublicIp': 'ENABLED',  # sin NAT: la IP pública le da salida a ECR y S3
            }},
            overrides={'containerOverrides': [{
                'name': CONTAINER_NAME,
                'environment': [
                    {'name': 'SOURCE_BUCKET', 'value': bucket},
                    {'name': 'SOURCE_KEY', 'value': key},
                ],
            }]},
            startedBy='jadg-thumbs-trigger',
        )
        log('ECS_RUNTASK_PETICION', intento=intento, peticion=peticion)
        try:
            resp = ecs.run_task(**peticion)
            resp.pop('ResponseMetadata', None)
            log('ECS_RUNTASK_RESPUESTA', intento=intento, respuesta=resp)
            if resp['tasks']:
                return resp['tasks'][0]['taskArn'], intento
            ultimo_error = json.dumps(resp['failures'])
        except Exception as e:
            ultimo_error = f'{type(e).__name__}: {e}'
        log('ECS_RUNTASK_FALLO', intento=intento, de=INTENTOS, error=ultimo_error)
        time.sleep(2 ** intento)
    raise RuntimeError(ultimo_error)


def lambda_handler(event, context):
    log('EVENTO_RECIBIDO', request_id=context.aws_request_id, evento=event)
    log('CONFIGURACION', cluster=CLUSTER, task_definition=TASK_DEFINITION, contenedor=CONTAINER_NAME,
        subredes=SUBNETS, security_groups=SECURITY_GROUPS, tabla=TABLE_NAME)
    registros = []
    for rec in event.get('Records', []):
        if not rec.get('eventName', '').startswith('ObjectCreated'):
            log('EVENTO_IGNORADO', motivo='No es ObjectCreated', evento=rec.get('eventName'))
            continue
        bucket = rec['s3']['bucket']['name']
        key = unquote_plus(rec['s3']['object']['key'])  # S3 codifica espacios como '+'
        log('IMAGEN_DETECTADA', bucket=bucket, key=key, key_en_evento=rec['s3']['object']['key'],
            bytes=rec['s3']['object'].get('size'), ip_origen=rec.get('requestParameters', {}).get('sourceIPAddress'))

        if not key.lower().endswith(EXTENSIONES):
            registros.append(registrar(key, 'ERROR', f'Formato no soportado, no se lanza contenedor ({key})'))
            continue

        registrar(key, 'SUBIDA', f'Imagen recibida en s3://{bucket}/{key} '
                                 f"({rec['s3']['object'].get('size', 0)} bytes)",
                  bucket_origen=bucket, bytes_original=rec['s3']['object'].get('size', 0))
        try:
            task_arn, intento = lanzar_task(bucket, key)
            registros.append(registrar(key, 'EN_COLA', f'Task Fargate lanzada (intento {intento})',
                                       task=task_arn, request_id=context.aws_request_id))
        except Exception as e:
            registrar(key, 'ERROR', f'No se pudo lanzar la Task tras {INTENTOS} intentos: {e}')
            log('ERROR_FINAL', key=key, error=str(e), nota='S3 reintentará la invocación')
            # Al relanzar, S3 reintenta la invocación asíncrona (hasta 2 veces más)
            raise

    respuesta = {'statusCode': 200, 'body': json.dumps({'procesadas': len(registros), 'registros': registros},
                                                       ensure_ascii=False)}
    log('RESPUESTA', respuesta=respuesta)
    return respuesta
