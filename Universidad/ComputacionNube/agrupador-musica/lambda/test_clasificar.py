import json
import os

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "test")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test")

import pytest
from botocore.stub import ANY, Stubber

import clasificar

CANCIONES = [{"id": "a1", "nombre": "Bohemian Rhapsody", "artistas": ["Queen"]},
             {"id": "b2", "nombre": "Tusa", "artistas": ["KAROL G", "Nicki Minaj"]}]


def respuesta_modelo(texto):
    return {"output": {"message": {"role": "assistant", "content": [{"text": texto}]}},
            "stopReason": "end_turn",
            "usage": {"inputTokens": 120, "outputTokens": 30, "totalTokens": 150},
            "metrics": {"latencyMs": 400}}


def evento(datos):
    return {"body": json.dumps(datos), "isBase64Encoded": False}


@pytest.fixture
def stub():
    with Stubber(clasificar.bedrock) as s:
        yield s
        s.assert_no_pending_responses()


def llamar(datos):
    r = clasificar.lambda_handler(evento(datos), None)
    return r["statusCode"], json.loads(r["body"])


def test_clasifica_genero_y_mood(stub):
    stub.add_response("converse", respuesta_modelo('{"1": ["Rock", "Nostálgica"], "2": ["Urbano/Reggaetón", "Energética/Fiesta"]}'),
                      {"modelId": clasificar.MODEL_ID, "system": ANY, "messages": ANY, "inferenceConfig": ANY})
    status, body = llamar({"canciones": CANCIONES})
    assert status == 200
    assert body["resultados"] == {"a1": {"genero": "Rock", "mood": "Nostálgica"},
                                  "b2": {"genero": "Urbano/Reggaetón", "mood": "Energética/Fiesta"}}
    assert body["modelo"] == clasificar.MODEL_ID
    assert body["usage"] == {"inputTokens": 120, "outputTokens": 30}


def test_valores_inventados_o_faltantes(stub):
    # Género fuera de la lista, mayúsculas distintas, cerca de ```json y canción 2 ausente
    stub.add_response("converse", respuesta_modelo('```json\n{"1": ["K-Pop", "FELIZ"]}\n```'))
    status, body = llamar({"canciones": CANCIONES})
    assert status == 200
    assert body["resultados"]["a1"] == {"genero": "Otro", "mood": "Feliz"}
    assert body["resultados"]["b2"] == {"genero": "Otro", "mood": "Sin clasificar"}


@pytest.mark.parametrize("texto", ["no sé", '{"1": ["Rock", ', '["Rock"]'])
def test_json_roto_devuelve_502(stub, texto):
    stub.add_response("converse", respuesta_modelo(texto))
    status, body = llamar({"canciones": CANCIONES})
    assert status == 502
    assert "inválida" in body["error"]


def test_respaldo_a_lite_si_micro_esta_saturado(stub):
    stub.add_client_error("converse", service_error_code="ThrottlingException", http_status_code=429)
    stub.add_response("converse", respuesta_modelo('{"1": ["Rock", "Feliz"], "2": ["Pop", "Feliz"]}'),
                      {"modelId": clasificar.FALLBACK_MODEL_ID, "system": ANY, "messages": ANY, "inferenceConfig": ANY})
    status, body = llamar({"canciones": CANCIONES})
    assert status == 200
    assert body["modelo"] == clasificar.FALLBACK_MODEL_ID


def test_ambos_modelos_caidos_devuelve_503(stub):
    stub.add_client_error("converse", service_error_code="ThrottlingException", http_status_code=429)
    stub.add_client_error("converse", service_error_code="ServiceUnavailableException", http_status_code=503)
    status, _ = llamar({"canciones": CANCIONES})
    assert status == 503


def test_acceso_denegado_no_usa_respaldo(stub):
    stub.add_client_error("converse", service_error_code="AccessDeniedException", http_status_code=403)
    status, body = llamar({"canciones": CANCIONES})
    assert status == 502
    assert "AccessDeniedException" in body["error"]


@pytest.mark.parametrize("datos", [{}, {"canciones": []}, {"canciones": "x"},
                                   {"canciones": [{"nombre": "sin id"}]},
                                   {"canciones": [{"id": str(i)} for i in range(101)]}])
def test_valida_entrada(datos):
    status, _ = llamar(datos)
    assert status == 400


def test_body_no_json():
    r = clasificar.lambda_handler({"body": "{roto"}, None)
    assert r["statusCode"] == 400


def test_recorta_textos_largos():
    limpias = clasificar.validar({"canciones": [{"id": "x", "nombre": "a" * 500, "artistas": ["b"] * 300}]})
    assert len(limpias[0]["nombre"]) == clasificar.MAX_TEXTO
    assert len(limpias[0]["artistas"]) == clasificar.MAX_TEXTO


def test_linea_incluye_album_y_anio():
    c = clasificar.validar({"canciones": [{"id": "x", "nombre": "Creep", "artistas": ["Radiohead"],
                                           "album": "Pablo Honey", "anio": "1993"}]})[0]
    assert clasificar.linea(1, c) == "1. Creep — Radiohead | Pablo Honey (1993)"


def test_linea_sin_album_ni_anio_valido():
    c = clasificar.validar({"canciones": [{"id": "x", "nombre": "Tusa", "artistas": "KAROL G", "anio": "abcd"}]})[0]
    assert c["anio"] == ""
    assert clasificar.linea(2, c) == "2. Tusa — KAROL G"


def test_prompt_tiene_todos_los_generos_y_moods():
    for v in clasificar.GENEROS + clasificar.MOODS:
        assert v in clasificar.SISTEMA

