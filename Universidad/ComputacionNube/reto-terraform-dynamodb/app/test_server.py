import os
import sys

os.environ.update(TABLE_NAME='tasks-test', AWS_REGION='us-east-1', AWS_DEFAULT_REGION='us-east-1',
                  AWS_ACCESS_KEY_ID='test', AWS_SECRET_ACCESS_KEY='test')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import boto3
import pytest
from moto import mock_aws


@pytest.fixture
def client():
    with mock_aws():
        boto3.client('dynamodb').create_table(
            TableName='tasks-test', BillingMode='PAY_PER_REQUEST',
            AttributeDefinitions=[{'AttributeName': 'id', 'AttributeType': 'S'}],
            KeySchema=[{'AttributeName': 'id', 'KeyType': 'HASH'}])
        sys.modules.pop('server', None)
        import server
        yield server.Server.test_client()


def test_health(client):
    assert client.get('/health').status_code == 200


def test_crud(client):
    r = client.post('/tasks', json={'texto': '  Comprar café  '})
    assert r.status_code == 201
    tarea = r.get_json()
    assert tarea['texto'] == 'Comprar café' and tarea['id']

    lista = client.get('/tasks').get_json()
    assert lista['total'] == 1 and lista['tasks'][0]['id'] == tarea['id']

    assert client.get(f"/tasks/{tarea['id']}").get_json() == tarea
    assert client.delete(f"/tasks/{tarea['id']}").status_code == 200
    assert client.get(f"/tasks/{tarea['id']}").status_code == 404
    assert client.delete(f"/tasks/{tarea['id']}").status_code == 404


@pytest.mark.parametrize('body', [None, {}, {'texto': ''}, {'texto': '   '}, {'texto': 5}, {'texto': 'x' * 501}])
def test_validacion(client, body):
    assert client.post('/tasks', json=body).status_code == 400
