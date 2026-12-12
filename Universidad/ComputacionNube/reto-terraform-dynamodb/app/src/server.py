import os
import uuid
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from flask import Flask, jsonify, request

# Terraform inyecta el nombre de la tabla; sin él la app no arranca (nada hardcodeado)
TABLE_NAME = os.environ['TABLE_NAME']
REGION = os.environ.get('AWS_REGION', 'us-east-1')
MAX_TEXTO = 500

Server = Flask(__name__)
Server.json.ensure_ascii = False  # tildes legibles en las respuestas
# Sin credenciales en el código: dentro de Fargate el SDK las toma del Task Role
table = boto3.resource('dynamodb', region_name=REGION).Table(TABLE_NAME)


@Server.errorhandler(ClientError)
@Server.errorhandler(NoCredentialsError)
def aws_error(e):
    if isinstance(e, NoCredentialsError):
        return jsonify({'error': 'La Task no tiene credenciales: revisa el Task Role'}), 500
    return jsonify({'error': f"DynamoDB respondió {e.response['Error']['Code']}"}), 502


@Server.route('/', methods=['GET'])
def index():
    return jsonify({'servicio': 'jyj-tasks-api', 'tabla': TABLE_NAME,
                    'rutas': ['GET /health', 'POST /tasks', 'GET /tasks', 'GET /tasks/<id>', 'DELETE /tasks/<id>']})


@Server.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200


@Server.route('/tasks', methods=['POST'])
def crear():
    datos = request.get_json(silent=True) or {}
    texto = datos.get('texto')
    if not isinstance(texto, str) or not texto.strip():
        return jsonify({'error': 'Envía un JSON con "texto" (string no vacío)'}), 400
    if len(texto) > MAX_TEXTO:
        return jsonify({'error': f'"texto" no puede pasar de {MAX_TEXTO} caracteres'}), 400

    tarea = {'id': str(uuid.uuid4()), 'texto': texto.strip(),
             'creada': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    table.put_item(Item=tarea)
    return jsonify(tarea), 201


@Server.route('/tasks', methods=['GET'])
def listar():
    tareas, kwargs = [], {}
    while True:  # Scan devuelve máx. 1 MB por página
        page = table.scan(**kwargs)
        tareas += page['Items']
        if 'LastEvaluatedKey' not in page:
            break
        kwargs['ExclusiveStartKey'] = page['LastEvaluatedKey']
    tareas.sort(key=lambda t: t.get('creada', ''), reverse=True)
    return jsonify({'total': len(tareas), 'tasks': tareas})


@Server.route('/tasks/<task_id>', methods=['GET'])
def obtener(task_id):
    tarea = table.get_item(Key={'id': task_id}).get('Item')
    if not tarea:
        return jsonify({'error': f'No existe la tarea {task_id}'}), 404
    return jsonify(tarea)


@Server.route('/tasks/<task_id>', methods=['DELETE'])
def borrar(task_id):
    viejo = table.delete_item(Key={'id': task_id}, ReturnValues='ALL_OLD').get('Attributes')
    if not viejo:
        return jsonify({'error': f'No existe la tarea {task_id}'}), 404
    return jsonify({'borrada': viejo})
