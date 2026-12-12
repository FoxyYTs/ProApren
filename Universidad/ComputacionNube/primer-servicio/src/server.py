from flask import Flask
from flask import request
from flask import jsonify
import boto3
from boto3.dynamodb.conditions import Attr, Key, And

Server = Flask(__name__)

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
usersTable = dynamodb.Table('jadg-table')

@Server.route('/', methods=['GET'])
def hello():
    
    id = request.args.get('id')
    
    if not id:
        return jsonify({'error': 'Missing id parameter'}), 400
    
    response = usersTable.query(
        KeyConditionExpression=Key('id').eq(id)
    )
    
    return jsonify(response['Items'])

if __name__ == '__main__':
    Server.run(host='0.0.0.0')