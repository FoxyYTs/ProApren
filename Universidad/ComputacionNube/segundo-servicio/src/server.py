from flask import Flask
from flask import request
from flask import jsonify
import boto3

Server = Flask(__name__)

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
usersTable = dynamodb.Table('jadg-table')

@Server.route('/', methods=['POST'])
def hello():

    data = request.get_json(silent=True)

    if not data or 'id' not in data or 'nombre' not in data:
        return jsonify({'error': 'Se requieren los campos id y nombre'}), 400

    usersTable.put_item(
        Item={
            'id': data['id'],
            'nombre': data['nombre']
        }
    )

    return jsonify({'message': 'Item insertado correctamente'}), 201

if __name__ == '__main__':
    Server.run(host='0.0.0.0')
