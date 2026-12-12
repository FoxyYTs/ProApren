import os
import uuid
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from flask import Flask, request, jsonify
from flask_cors import CORS

REGION = 'us-east-1'
S3_BUCKET = 'jcr-rekognition-imagenes'
TABLE_NAME = 'jcr-ImageLabels'

Server = Flask(__name__)
CORS(Server)

s3 = boto3.client('s3', region_name=REGION)
rekognition = boto3.client('rekognition', region_name=REGION)
dynamodb = boto3.resource('dynamodb', region_name=REGION)
tabla = dynamodb.Table(TABLE_NAME)


@Server.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200


@Server.route('/upload', methods=['POST'])
def upload():
    if 'imagen' not in request.files:
        return jsonify({'error': "Falta el campo 'imagen' (multipart/form-data)"}), 400

    file = request.files['imagen']
    if file.filename == '':
        return jsonify({'error': 'Nombre de archivo vacío'}), 400

    image_id = str(uuid.uuid4())
    extension = os.path.splitext(file.filename)[1] or '.jpg'
    s3_key = f"{image_id}{extension}"

    try:
        s3.upload_fileobj(file, S3_BUCKET, s3_key, ExtraArgs={'ContentType': file.mimetype})
    except NoCredentialsError:
        return jsonify({'error': 'El Task Role no tiene credenciales o no está adjunto a la Task'}), 500
    except ClientError as e:
        return jsonify({'error': f"Fallo al subir a S3 ({S3_BUCKET}): {e.response['Error']['Code']}"}), 502

    try:
        rekog_response = rekognition.detect_labels(
            Image={'S3Object': {'Bucket': S3_BUCKET, 'Name': s3_key}},
            MaxLabels=10,
            MinConfidence=70
        )
    except ClientError as e:
        return jsonify({'error': f"Fallo al llamar a Rekognition: {e.response['Error']['Code']}"}), 502

    labels = [
        {'Name': label['Name'], 'Confidence': round(label['Confidence'], 2)}
        for label in rekog_response['Labels']
    ]

    image_url = f"https://{S3_BUCKET}.s3.{REGION}.amazonaws.com/{s3_key}"

    try:
        tabla.put_item(Item={
            'imageId': image_id,
            's3_key': s3_key,
            'image_url': image_url,
            'labels': [
                {'Name': l['Name'], 'Confidence': Decimal(str(l['Confidence']))}
                for l in labels
            ]
        })
    except ClientError as e:
        return jsonify({'error': f"Fallo al guardar en DynamoDB ({TABLE_NAME}): {e.response['Error']['Code']}"}), 502

    return jsonify({
        'imageId': image_id,
        'image_url': image_url,
        'labels': labels
    }), 201


@Server.route('/historial', methods=['GET'])
def historial():
    # scan() recorre toda la tabla — aceptable para esta demo, no usar así en producción a escala
    try:
        response = tabla.scan()
    except ClientError as e:
        return jsonify({'error': f"Fallo al leer DynamoDB ({TABLE_NAME}): {e.response['Error']['Code']}"}), 502

    items = [
        {
            'imageId': item.get('imageId'),
            'image_url': item.get('image_url'),
            'labels': [
                {'Name': l['Name'], 'Confidence': float(l['Confidence'])}
                for l in item.get('labels', [])
            ]
        }
        for item in response.get('Items', [])
    ]

    return jsonify(items), 200


if __name__ == '__main__':
    Server.run(host='0.0.0.0', port=5000)
