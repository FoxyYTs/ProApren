import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError, NoCredentialsError
from flask import Flask, request, jsonify
from flask_cors import CORS

REGION = os.environ.get('AWS_REGION', 'us-east-1')
DB_TABLE = os.environ.get('DB_TABLE', 'jyj-petmatch-pets')
ADOPTIONS_TABLE = os.environ.get('ADOPTIONS_TABLE', 'jyj-petmatch-adoptions')
S3_BUCKET = os.environ.get('S3_BUCKET', 'jyj-fotos')

Server = Flask(__name__)
CORS(Server)

s3 = boto3.client('s3', region_name=REGION)
dynamodb = boto3.resource('dynamodb', region_name=REGION)
petsTable = dynamodb.Table(DB_TABLE)
adoptionsTable = dynamodb.Table(ADOPTIONS_TABLE)

PET_FIELDS = ['nombre', 'tipo', 'tamano', 'ubicacion', 'descripcion', 'refugio']
FILTERS = ['tipo', 'tamano', 'ubicacion']


def to_json(item):
    # DynamoDB devuelve los números como Decimal, que jsonify no sabe serializar
    if isinstance(item, list):
        return [to_json(i) for i in item]
    if isinstance(item, dict):
        return {k: to_json(v) for k, v in item.items()}
    if isinstance(item, Decimal):
        return int(item) if item % 1 == 0 else float(item)
    return item


def aws_error(e, recurso):
    if isinstance(e, NoCredentialsError):
        return jsonify({'error': 'El Task Role no tiene credenciales o no está adjunto a la Task'}), 500
    return jsonify({'error': f"Fallo en {recurso}: {e.response['Error']['Code']}"}), 502


@Server.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200


@Server.route('/pets', methods=['GET'])
def list_pets():
    # Filtros opcionales: /pets?tipo=perro&tamano=mediano&ubicacion=Medellin
    condition = None
    for field in FILTERS:
        value = request.args.get(field)
        if value:
            expr = Attr(field).eq(value)
            condition = expr if condition is None else condition & expr

    try:
        # scan() recorre toda la tabla — aceptable para ~5.000 mascotas en el examen
        params = {'FilterExpression': condition} if condition is not None else {}
        response = petsTable.scan(**params)
        items = response.get('Items', [])
        while 'LastEvaluatedKey' in response:
            response = petsTable.scan(ExclusiveStartKey=response['LastEvaluatedKey'], **params)
            items.extend(response.get('Items', []))
    except (ClientError, NoCredentialsError) as e:
        return aws_error(e, f"DynamoDB ({DB_TABLE})")

    return jsonify(to_json(items)), 200


@Server.route('/pets/<pet_id>', methods=['GET'])
def get_pet(pet_id):
    try:
        response = petsTable.get_item(Key={'id': pet_id})
    except (ClientError, NoCredentialsError) as e:
        return aws_error(e, f"DynamoDB ({DB_TABLE})")

    if 'Item' not in response:
        return jsonify({'error': f'No existe la mascota {pet_id}'}), 404

    return jsonify(to_json(response['Item'])), 200


@Server.route('/pets', methods=['POST'])
def create_pet():
    # Acepta JSON (sin fotos) o multipart/form-data con uno o varios archivos en el campo 'fotos'
    if request.content_type and request.content_type.startswith('multipart/form-data'):
        data = request.form.to_dict()
        files = request.files.getlist('fotos')
    else:
        data = request.get_json(silent=True) or {}
        files = []

    if not data.get('nombre') or not data.get('tipo'):
        return jsonify({'error': 'Se requieren los campos nombre y tipo'}), 400

    pet_id = str(uuid.uuid4())
    fotos = list(data.get('fotos', [])) if isinstance(data.get('fotos'), list) else []

    for file in files:
        if file.filename == '':
            continue
        extension = os.path.splitext(file.filename)[1] or '.jpg'
        s3_key = f"pets/{pet_id}/{uuid.uuid4()}{extension}"
        try:
            s3.upload_fileobj(file, S3_BUCKET, s3_key, ExtraArgs={'ContentType': file.mimetype})
        except (ClientError, NoCredentialsError) as e:
            return aws_error(e, f"S3 ({S3_BUCKET})")
        # El navegador descarga la foto directo de S3, sin pasar por el backend
        fotos.append(f"https://{S3_BUCKET}.s3.{REGION}.amazonaws.com/{s3_key}")

    item = {'id': pet_id, 'fotos': fotos, 'estado': 'disponible',
            'creado': datetime.now(timezone.utc).isoformat()}
    for field in PET_FIELDS:
        if data.get(field):
            item[field] = data[field]
    if data.get('edad') not in (None, ''):
        item['edad'] = Decimal(str(data['edad']))

    try:
        petsTable.put_item(Item=item)
    except (ClientError, NoCredentialsError) as e:
        return aws_error(e, f"DynamoDB ({DB_TABLE})")

    return jsonify(to_json(item)), 201


@Server.route('/adoptions', methods=['POST'])
def create_adoption():
    data = request.get_json(silent=True) or {}

    if not data.get('pet_id') or not data.get('nombre') or not data.get('email'):
        return jsonify({'error': 'Se requieren los campos pet_id, nombre y email'}), 400

    try:
        pet = petsTable.get_item(Key={'id': data['pet_id']})
    except (ClientError, NoCredentialsError) as e:
        return aws_error(e, f"DynamoDB ({DB_TABLE})")

    if 'Item' not in pet:
        return jsonify({'error': f"No existe la mascota {data['pet_id']}"}), 404

    item = {
        'id': str(uuid.uuid4()),
        'pet_id': data['pet_id'],
        'nombre': data['nombre'],
        'email': data['email'],
        'telefono': data.get('telefono') or '',
        'mensaje': data.get('mensaje', ''),
        'estado': 'pendiente',
        'creado': datetime.now(timezone.utc).isoformat()
    }

    try:
        adoptionsTable.put_item(Item=item)
    except (ClientError, NoCredentialsError) as e:
        return aws_error(e, f"DynamoDB ({ADOPTIONS_TABLE})")

    return jsonify(item), 201


def mask_email(email):
    # El historial es público: no exponer datos de contacto completos
    user, _, domain = (email or '').partition('@')
    return f"{user[:1]}***@{domain}" if domain else ''


def mask_phone(phone):
    phone = str(phone or '')
    return f"***{phone[-3:]}" if len(phone) > 3 else ''


@Server.route('/adoptions', methods=['GET'])
def list_adoptions():
    # Historial de solicitudes, opcionalmente filtrado: /adoptions?pet_id=<id>
    pet_id = request.args.get('pet_id')
    try:
        params = {'FilterExpression': Attr('pet_id').eq(pet_id)} if pet_id else {}
        response = adoptionsTable.scan(**params)
        items = response.get('Items', [])
        while 'LastEvaluatedKey' in response:
            response = adoptionsTable.scan(ExclusiveStartKey=response['LastEvaluatedKey'], **params)
            items.extend(response.get('Items', []))
    except (ClientError, NoCredentialsError) as e:
        return aws_error(e, f"DynamoDB ({ADOPTIONS_TABLE})")

    # Datos básicos de cada mascota (una lectura por mascota distinta)
    pets = {}
    for pid in {i.get('pet_id') for i in items if i.get('pet_id')}:
        try:
            pet = petsTable.get_item(Key={'id': pid}).get('Item', {})
        except (ClientError, NoCredentialsError) as e:
            return aws_error(e, f"DynamoDB ({DB_TABLE})")
        pets[pid] = {'nombre': pet.get('nombre'), 'tipo': pet.get('tipo'),
                     'foto': (pet.get('fotos') or [None])[0]}

    result = []
    for i in items:
        pet = pets.get(i.get('pet_id'), {})
        result.append({
            'id': i.get('id'),
            'pet_id': i.get('pet_id'),
            'pet_nombre': pet.get('nombre'),
            'pet_tipo': pet.get('tipo'),
            'pet_foto': pet.get('foto'),
            'nombre': i.get('nombre'),
            'email': mask_email(i.get('email')),
            'telefono': mask_phone(i.get('telefono')),
            'mensaje': i.get('mensaje', ''),
            'estado': i.get('estado'),
            'creado': i.get('creado')
        })
    result.sort(key=lambda a: a.get('creado') or '', reverse=True)

    return jsonify(to_json(result)), 200


if __name__ == '__main__':
    Server.run(host='0.0.0.0', port=8080)
