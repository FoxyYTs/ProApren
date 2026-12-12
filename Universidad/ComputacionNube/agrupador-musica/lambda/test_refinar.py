import json
import os
import urllib.error
import urllib.parse

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "test")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test")

import boto3
import pytest
from botocore.stub import Stubber
from moto import mock_aws

import clasificar
import refinar

TRABAJO = "0f8b6a2e-3c1d-4e5f-9a7b-1c2d3e4f5a6b"


@pytest.fixture
def aws(monkeypatch):
    with mock_aws():
        ddb = boto3.client("dynamodb")
        ddb.create_table(TableName=refinar.TABLA_LETRAS, BillingMode="PAY_PER_REQUEST",
                         KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
                         AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}])
        ddb.create_table(TableName=refinar.TABLA_REFINADO, BillingMode="PAY_PER_REQUEST",
                         KeySchema=[{"AttributeName": "trabajo", "KeyType": "HASH"},
                                    {"AttributeName": "cancion", "KeyType": "RANGE"}],
                         AttributeDefinitions=[{"AttributeName": "trabajo", "AttributeType": "S"},
                                               {"AttributeName": "cancion", "AttributeType": "S"}])
        cola = boto3.client("sqs").create_queue(
            QueueName="refinar.fifo", Attributes={"FifoQueue": "true", "ContentBasedDeduplication": "true"})
        monkeypatch.setattr(clasificar, "COLA_URL", cola["QueueUrl"])
        # Clientes creados dentro del mock
        monkeypatch.setattr(clasificar, "sqs", boto3.client("sqs"))
        monkeypatch.setattr(clasificar, "dynamodb", boto3.resource("dynamodb"))
        monkeypatch.setattr(refinar, "dynamodb", clasificar.dynamodb)
        yield cola["QueueUrl"]


@pytest.fixture
def stub():
    with Stubber(clasificar.bedrock) as s:
        yield s
        s.assert_no_pending_responses()


class FakeResp:
    def __init__(self, datos):
        self.datos = json.dumps(datos).encode()

    def read(self):
        return self.datos

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def lrclib(monkeypatch):
    """Simula LRCLIB por título; registra cada consulta."""
    respuestas, consultas = {}, []

    def urlopen(req, timeout):
        titulo = urllib.parse.parse_qs(urllib.parse.urlparse(req.full_url).query)["track_name"][0]
        consultas.append(titulo)
        r = respuestas.get(titulo, [])
        if isinstance(r, list) and r and isinstance(r[0], Exception):
            raise r.pop(0)
        if isinstance(r, Exception):
            raise r
        return FakeResp(r)

    monkeypatch.setattr(refinar.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(refinar.time, "sleep", lambda s: None)
    respuestas["_consultas"] = consultas
    return respuestas


def respuesta_modelo(texto):
    return {"output": {"message": {"role": "assistant", "content": [{"text": texto}]}},
            "stopReason": "end_turn", "usage": {"inputTokens": 300, "outputTokens": 10, "totalTokens": 310},
            "metrics": {"latencyMs": 300}}


def http_error(code):
    return urllib.error.HTTPError("https://lrclib.net", code, "x", None, None)


# ---------- API: POST /refinar y GET /refinar/{trabajo} ----------

def test_encola_en_mensajes_de_10_con_un_solo_grupo(aws):
    canciones = [{"id": f"t{i}", "nombre": f"C{i}", "artistas": ["A"], "genero": "Rock"} for i in range(25)]
    r = clasificar.lambda_handler({"routeKey": "POST /refinar",
                                   "body": json.dumps({"trabajo": TRABAJO, "canciones": canciones})}, None)
    assert r["statusCode"] == 202
    mensajes = []
    while True:
        m = clasificar.sqs.receive_message(QueueUrl=aws, MaxNumberOfMessages=10,
                                           AttributeNames=["MessageGroupId"]).get("Messages", [])
        if not m:
            break
        mensajes += m
        for x in m:
            clasificar.sqs.delete_message(QueueUrl=aws, ReceiptHandle=x["ReceiptHandle"])
    assert [len(json.loads(m["Body"])["canciones"]) for m in mensajes] == [10, 10, 5]
    assert {m["Attributes"]["MessageGroupId"] for m in mensajes} == {"lrclib"}


@pytest.mark.parametrize("trabajo", ["", "abc", "../../x"])
def test_trabajo_invalido(aws, trabajo):
    r = clasificar.lambda_handler({"routeKey": "POST /refinar",
                                   "body": json.dumps({"trabajo": trabajo, "canciones": [{"id": "x"}]})}, None)
    assert r["statusCode"] == 400
    r = clasificar.lambda_handler({"routeKey": "GET /refinar/{trabajo}", "pathParameters": {"trabajo": trabajo}}, None)
    assert r["statusCode"] == 400


# ---------- Worker ----------

def mensaje(*canciones):
    return {"Records": [{"body": json.dumps({"trabajo": TRABAJO, "canciones": [
        {"id": i, "nombre": n, "artistas": "Artista, Otro", "album": "", "anio": "", "duracion": d, "genero": "Pop"}
        for i, n, d in canciones]})}]}


def test_worker_busca_letras_guarda_cache_y_corrige_mood(aws, stub, lrclib):
    lrclib["Triste"] = [{"duration": 300, "plainLyrics": "en vivo"}, {"duration": 200, "plainLyrics": "Lloro\n\npor ti"}]
    lrclib["Sin letra"] = []
    lrclib["Instrumental"] = [{"instrumental": True}]
    stub.add_response("converse", respuesta_modelo('{"1": "Melancólica", "2": "Relajada"}'))

    refinar.lambda_handler(mensaje(("a", "Triste", 199), ("b", "Sin letra", None), ("c", "Instrumental", None)), None)

    r = clasificar.lambda_handler({"routeKey": "GET /refinar/{trabajo}", "pathParameters": {"trabajo": TRABAJO}}, None)
    body = json.loads(r["body"])
    assert body["procesadas"] == 3
    assert body["resultados"] == {"a": {"mood": "Melancólica", "conLetra": True},
                                  "b": {"mood": None, "conLetra": False},
                                  "c": {"mood": "Relajada", "conLetra": True}}
    letras = clasificar.dynamodb.Table(refinar.TABLA_LETRAS)
    assert letras.get_item(Key={"id": "a"})["Item"]["letra"] == "Lloro / por ti"
    assert letras.get_item(Key={"id": "b"})["Item"]["letra"] == ""  # "no la tiene" también se cachea


def test_worker_usa_cache_y_no_llama_a_lrclib(aws, stub, lrclib):
    clasificar.dynamodb.Table(refinar.TABLA_LETRAS).put_item(Item={"id": "a", "letra": "Feliz feliz", "expira": 1})
    stub.add_response("converse", respuesta_modelo('{"1": "Feliz"}'))
    refinar.lambda_handler(mensaje(("a", "Triste", None)), None)
    assert lrclib["_consultas"] == []


def test_lrclib_saturado_reintenta_y_no_cachea_si_sigue_fallando(aws, lrclib):
    lrclib["Ocupada"] = [http_error(503), http_error(503), http_error(503)]
    refinar.lambda_handler(mensaje(("a", "Ocupada", None)), None)  # sin letra: Nova no se llama
    assert lrclib["_consultas"] == ["Ocupada"] * 3
    assert "Item" not in clasificar.dynamodb.Table(refinar.TABLA_LETRAS).get_item(Key={"id": "a"})


def test_lrclib_se_recupera_tras_un_503(aws, stub, lrclib):
    lrclib["Ocupada"] = [http_error(503), {"plainLyrics": "hola"}]  # primero 503, luego la letra
    stub.add_response("converse", respuesta_modelo('{"1": "Feliz"}'))
    refinar.lambda_handler(mensaje(("a", "Ocupada", None)), None)
    assert lrclib["_consultas"] == ["Ocupada", "Ocupada"]
    assert clasificar.dynamodb.Table(refinar.TABLA_LETRAS).get_item(Key={"id": "a"})["Item"]["letra"] == "hola"


def test_letra_se_recorta(lrclib):
    lrclib["Larga"] = [{"plainLyrics": "la la la\n" * 500}]
    assert len(refinar.buscar_letra({"id": "x", "nombre": "Larga", "artistas": "A"})) == refinar.MAX_LETRA


def test_error_de_bedrock_devuelve_el_mensaje_a_la_cola(aws, stub, lrclib):
    lrclib["Triste"] = [{"plainLyrics": "lloro"}]
    stub.add_client_error("converse", service_error_code="AccessDeniedException", http_status_code=403)
    with pytest.raises(Exception):
        refinar.lambda_handler(mensaje(("a", "Triste", None)), None)


def test_prompt_de_mood_manda_genero_y_letra(aws, stub, lrclib):
    lrclib["Triste"] = [{"plainLyrics": "lloro"}]
    capturado = {}
    evento = "before-parameter-build.bedrock-runtime.Converse"

    def ver(params, **k):
        capturado["texto"] = params["messages"][0]["content"][0]["text"]

    clasificar.bedrock.meta.events.register(evento, ver)
    try:
        stub.add_response("converse", respuesta_modelo('{"1": "Melancólica"}'))
        refinar.lambda_handler(mensaje(("a", "Triste", None)), None)
    finally:
        clasificar.bedrock.meta.events.unregister(evento, ver)
    assert capturado["texto"] == "1. Triste — Artista, Otro | género: Pop\n   Letra: lloro"
