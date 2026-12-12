import base64
import json
import os
import re

import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config
from botocore.exceptions import ClientError

GENEROS = ["Pop", "Rock", "Urbano/Reggaetón", "Hip-Hop/Rap", "Electrónica", "Salsa/Tropical",
           "Regional/Vallenato", "Baladas/Romántica", "Indie/Alternativo", "Metal", "Jazz/Blues",
           "Clásica", "Otro"]
MOODS = ["Feliz", "Melancólica", "Energética/Fiesta", "Relajada", "Romántica", "Intensa/Rabia",
         "Nostálgica"]
SIN_GENERO, SIN_MOOD = "Otro", "Sin clasificar"
MAX_CANCIONES = 100
MAX_TEXTO = 200
CANCIONES_POR_MENSAJE = 10  # el worker procesa un mensaje a la vez: ~10 × 0,5 s de LRCLIB + Nova
TTL_REFINADO = 24 * 3600

MODEL_ID = os.environ.get("MODEL_ID", "us.amazon.nova-micro-v1:0")
FALLBACK_MODEL_ID = os.environ.get("FALLBACK_MODEL_ID", "us.amazon.nova-lite-v1:0")
COLA_URL = os.environ.get("COLA_URL", "")
TABLA_REFINADO = os.environ.get("TABLA_REFINADO", "jyj-musica-refinado")
GRUPO_COLA = "lrclib"  # un solo grupo en la cola FIFO = un mensaje a la vez = una petición a LRCLIB a la vez
# Errores transitorios del modelo: con estos se intenta el modelo de respaldo
ERRORES_RESPALDO = {"ThrottlingException", "ServiceUnavailableException", "ModelNotReadyException",
                    "InternalServerException"}

# 2 intentos por modelo: con 3 + respaldo se arriesga pasar los 29 s de API Gateway
bedrock = boto3.client("bedrock-runtime",
                       config=Config(retries={"mode": "adaptive", "max_attempts": 2}, read_timeout=25))
sqs = boto3.client("sqs")
dynamodb = boto3.resource("dynamodb")

MOODS_TXT = """Moods (usa el nombre exacto). El mood es la sensación general al escucharla, sumando ritmo y tema de la letra:
- Feliz: alegre, optimista, letra positiva.
- Melancólica: tristeza, desamor, soledad, despecho lento.
- Energética/Fiesta: para bailar, celebrar o entrenar. Si la letra es triste pero el ritmo es de fiesta, elige esta.
- Relajada: tranquila y suave, para descansar o concentrarse.
- Romántica: enamoramiento, amor correspondido, sensualidad.
- Intensa/Rabia: enojo, protesta, agresividad, catarsis.
- Nostálgica: añoranza del pasado o de alguien que ya no está. No la uses solo porque la canción sea antigua."""

SISTEMA = f"""Eres un experto en música, incluida la música latina y colombiana. Para cada canción \
numerada elige UN género y UN mood. Cada línea trae: título — artistas | álbum (año).

Géneros (usa el nombre exacto):
- Pop: pop en cualquier idioma, pop latino y K-pop (Shakira, Morat, Taylor Swift). R&B moderno también va aquí.
- Rock: rock clásico, rock en español, punk, grunge (Soda Stereo, Queen, Nirvana).
- Urbano/Reggaetón: reggaetón, trap latino, dembow (Bad Bunny, KAROL G, Feid).
- Hip-Hop/Rap: rap y hip-hop, trap en inglés (Kendrick Lamar, Eminem, Canserbero).
- Electrónica: house, techno, EDM, ambient, synthwave (Daft Punk, Avicii, M83).
- Salsa/Tropical: salsa, merengue, bachata, cumbia, champeta (Marc Anthony, Romeo Santos, Grupo Niche).
- Regional/Vallenato: vallenato, regional mexicano, corridos, música popular (Silvestre Dangond, Peso Pluma, Jessi Uribe).
- Baladas/Romántica: baladas lentas en español y boleros (Luis Miguel, Camilo Sesto, Ricardo Arjona).
- Indie/Alternativo: indie, alternativo, lo-fi (Arctic Monkeys, Radiohead, Tame Impala).
- Metal: heavy, thrash, nu-metal (Metallica, System of a Down).
- Jazz/Blues: jazz, blues, soul y R&B clásico (Nina Simone, B.B. King).
- Clásica: música clásica y bandas sonoras orquestales.
- Otro: solo si ningún género anterior aplica.
Clasifica la canción, no la carrera del artista: si un artista de pop saca una salsa, es Salsa/Tropical.

{MOODS_TXT}

Ejemplo de entrada:
1. Creep — Radiohead | Pablo Honey (1993)
2. Vivir Mi Vida — Marc Anthony | 3.0 (2013)
3. La Gota Fría — Carlos Vives | Clásicos de la Provincia (1993)
4. Killing In The Name — Rage Against The Machine | Rage Against The Machine (1992)
5. Weightless — Marconi Union | Weightless (2012)
Salida:
{{"1": ["Indie/Alternativo", "Melancólica"], "2": ["Salsa/Tropical", "Feliz"], "3": ["Regional/Vallenato", "Energética/Fiesta"], "4": ["Metal", "Intensa/Rabia"], "5": ["Electrónica", "Relajada"]}}

Usa lo que sepas de la canción, del álbum y del año; si no la conoces, deduce por el artista y el título. \
Responde SOLO con el JSON, sin texto extra, con una entrada por cada número."""


def respuesta(status, body):
    # Los headers CORS los pone API Gateway
    return {"statusCode": status, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(body, ensure_ascii=False)}


def validar(datos):
    canciones = datos.get("canciones") if isinstance(datos, dict) else None
    if not isinstance(canciones, list) or not 1 <= len(canciones) <= MAX_CANCIONES:
        raise ValueError(f"'canciones' debe ser una lista de 1 a {MAX_CANCIONES} elementos")
    limpias = []
    for c in canciones:
        if not isinstance(c, dict) or not isinstance(c.get("id"), str) or not c["id"].strip():
            raise ValueError("Cada canción necesita un 'id' de texto")
        artistas = c.get("artistas", "")
        if isinstance(artistas, list):
            artistas = ", ".join(str(a) for a in artistas)
        anio = str(c.get("anio", ""))[:4]
        duracion = c.get("duracion")
        limpias.append({"id": c["id"][:64],
                        "nombre": str(c.get("nombre", ""))[:MAX_TEXTO],
                        "artistas": str(artistas)[:MAX_TEXTO],
                        "album": str(c.get("album", ""))[:MAX_TEXTO],
                        "anio": anio if anio.isdigit() else "",
                        "duracion": duracion if isinstance(duracion, (int, float)) and 0 < duracion < 7200 else None,
                        "genero": normalizar(c.get("genero", ""), GENEROS, "")})
    return limpias


def normalizar(valor, permitidos, defecto):
    # Nova a veces cambia mayúsculas o tildes de forma mínima; se compara sin distinguir mayúsculas
    por_minuscula = {p.lower(): p for p in permitidos}
    return por_minuscula.get(str(valor).strip().lower(), defecto)


class RespuestaInvalida(Exception):
    """Nova devolvió algo que no es el JSON pedido."""


def json_del_modelo(texto):
    inicio, fin = texto.find("{"), texto.rfind("}")  # quita ```json ... ``` si el modelo lo agrega
    try:
        crudo = json.loads(texto[inicio:fin + 1]) if 0 <= inicio < fin else None
    except json.JSONDecodeError:
        crudo = None
    if not isinstance(crudo, dict):
        raise RespuestaInvalida(texto[:200])
    return crudo


def interpretar(texto, canciones):
    crudo = json_del_modelo(texto)
    resultados = {}
    for i, c in enumerate(canciones, start=1):
        par = crudo.get(str(i))
        if not isinstance(par, list) or len(par) != 2:
            par = [SIN_GENERO, SIN_MOOD]
        resultados[c["id"]] = {"genero": normalizar(par[0], GENEROS, SIN_GENERO),
                               "mood": normalizar(par[1], MOODS, SIN_MOOD)}
    return resultados


def linea(i, c):
    album = c.get("album", "")
    if c.get("anio"):
        album = f"{album} ({c['anio']})".strip()
    texto = f"{i}. {c['nombre']} — {c['artistas']}" + (f" | {album}" if album else "")
    if c.get("genero"):
        texto += f" | género: {c['genero']}"
    if c.get("letra"):
        texto += f"\n   Letra: {c['letra']}"
    return texto


def conversar(sistema, canciones, tokens_por_cancion):
    """Llama a Nova Micro y, si está saturado, a Nova Lite. Devuelve (texto, modelo, uso)."""
    lista = "\n".join(linea(i, c) for i, c in enumerate(canciones, start=1))
    modelo = MODEL_ID
    for intento in (MODEL_ID, FALLBACK_MODEL_ID):
        modelo = intento
        try:
            r = bedrock.converse(
                modelId=modelo,
                system=[{"text": sistema}],
                messages=[{"role": "user", "content": [{"text": lista}]}],
                inferenceConfig={"maxTokens": 100 + tokens_por_cancion * len(canciones), "temperature": 0},
            )
            break
        except ClientError as e:
            if e.response["Error"]["Code"] not in ERRORES_RESPALDO or modelo == FALLBACK_MODEL_ID:
                raise
            print(f"{modelo} falló con {e.response['Error']['Code']}, usando respaldo {FALLBACK_MODEL_ID}")
    uso = {"inputTokens": r["usage"]["inputTokens"], "outputTokens": r["usage"]["outputTokens"]}
    return r["output"]["message"]["content"][0]["text"], modelo, uso


def clasificar(canciones):
    # Medido en producción: ~15 tokens de salida por canción; 24 deja margen para que el JSON no se corte
    texto, modelo, uso = conversar(SISTEMA, canciones, 24)
    print(json.dumps({"ruta": "clasificar", "modelo": modelo, "canciones": len(canciones), **uso}))
    return {"resultados": interpretar(texto, canciones), "modelo": modelo, "usage": uso}


def encolar(trabajo, canciones):
    """Parte el lote en mensajes de 10 canciones y los manda a la cola FIFO."""
    mensajes = [canciones[i:i + CANCIONES_POR_MENSAJE] for i in range(0, len(canciones), CANCIONES_POR_MENSAJE)]
    entradas = [{"Id": str(n), "MessageGroupId": GRUPO_COLA,
                 "MessageBody": json.dumps({"trabajo": trabajo, "canciones": m}, ensure_ascii=False)}
                for n, m in enumerate(mensajes)]
    r = sqs.send_message_batch(QueueUrl=COLA_URL, Entries=entradas)  # ≤ 10 entradas: 100 canciones / 10
    if r.get("Failed"):
        raise RuntimeError(f"SQS rechazó {len(r['Failed'])} mensajes")
    return len(canciones)


def leer_refinado(trabajo):
    tabla = dynamodb.Table(TABLA_REFINADO)
    resultados, kwargs = {}, {"KeyConditionExpression": Key("trabajo").eq(trabajo)}
    while True:
        r = tabla.query(**kwargs)
        for item in r["Items"]:
            resultados[item["cancion"]] = {"mood": item.get("mood"), "conLetra": bool(item.get("conLetra"))}
        if "LastEvaluatedKey" not in r:
            return resultados
        kwargs["ExclusiveStartKey"] = r["LastEvaluatedKey"]


def cuerpo_json(event):
    body = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode()
    return json.loads(body)


ES_TRABAJO = re.compile(r"^[0-9a-f-]{36}$")


def lambda_handler(event, context):
    ruta = event.get("routeKey", "POST /clasificar")
    try:
        if ruta == "GET /refinar/{trabajo}":
            trabajo = (event.get("pathParameters") or {}).get("trabajo", "")
            if not ES_TRABAJO.match(trabajo):
                return respuesta(400, {"error": "Trabajo inválido"})
            res = leer_refinado(trabajo)
            return respuesta(200, {"resultados": res, "procesadas": len(res)})

        datos = cuerpo_json(event)
        canciones = validar(datos)
        if ruta == "POST /refinar":
            trabajo = str(datos.get("trabajo", ""))
            if not ES_TRABAJO.match(trabajo):
                raise ValueError("'trabajo' debe ser un UUID")
            return respuesta(202, {"encoladas": encolar(trabajo, canciones)})
        return respuesta(200, clasificar(canciones))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return respuesta(400, {"error": "El body debe ser JSON"})
    except ValueError as e:
        return respuesta(400, {"error": str(e)})
    except RespuestaInvalida as e:
        print(f"Respuesta inválida del modelo: {e}")
        return respuesta(502, {"error": "El modelo devolvió una respuesta inválida, intenta de nuevo"})
    except ClientError as e:
        codigo = e.response["Error"]["Code"]
        print(f"Error de AWS: {codigo}: {e}")
        estado = 503 if codigo in ERRORES_RESPALDO else 502
        return respuesta(estado, {"error": f"El servicio no está disponible ({codigo}), intenta de nuevo"})
    except RuntimeError as e:
        print(e)
        return respuesta(503, {"error": "No se pudo encolar el refinado, intenta de nuevo"})
