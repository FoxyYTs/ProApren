"""Worker de la cola FIFO: busca letras en LRCLIB (una a la vez) y Nova corrige el mood con ellas."""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from clasificar import MOODS, MOODS_TXT, TTL_REFINADO, conversar, dynamodb, json_del_modelo, normalizar

LRCLIB_URL = os.environ.get("LRCLIB_URL", "https://lrclib.net/api/search")
LRCLIB_UA = "Animo/1.0 (proyecto universitario PCJIC, Computacion en la Nube)"  # LRCLIB pide identificar la app
TABLA_LETRAS = os.environ.get("TABLA_LETRAS", "jyj-musica-letras")
TABLA_REFINADO = os.environ.get("TABLA_REFINADO", "jyj-musica-refinado")
MAX_LETRA = 600              # estrofa + coro: suficiente para el mood sin disparar los tokens
TTL_LETRAS = 30 * 24 * 3600
ESPERAS_503 = (2, 5)         # LRCLIB responde 503 "ServerOverloaded" si se le insiste

SISTEMA_MOOD = f"""Eres un experto en música, incluida la música latina y colombiana. Cada canción numerada \
trae título — artistas | álbum (año) | género, y debajo un fragmento de su letra. Elige UN mood para cada una, \
usando sobre todo el tema de la letra y el ritmo típico del género.

{MOODS_TXT}

Si dice "(instrumental)", no tiene letra: decide por el título, el género y lo que sepas de la canción.
Responde SOLO con JSON, sin texto extra, con la forma {{"1": "Melancólica", "2": "Feliz"}}."""


class LetraNoDisponible(Exception):
    """LRCLIB falló (red, 5xx): no se guarda en caché para intentarlo otro día."""


def buscar_letra(c):
    """Fragmento de la letra, "(instrumental)" o "" si LRCLIB no la tiene."""
    artista = c["artistas"].split(",")[0].strip()
    q = urllib.parse.urlencode({"track_name": c["nombre"], "artist_name": artista})
    req = urllib.request.Request(f"{LRCLIB_URL}?{q}", headers={"User-Agent": LRCLIB_UA})
    for espera in (*ESPERAS_503, None):
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                resultados = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return ""
            if e.code not in (429, 503) or espera is None:
                raise LetraNoDisponible(f"HTTP {e.code}") from e
            time.sleep(espera)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            raise LetraNoDisponible(type(e).__name__) from e
    utiles = [x for x in resultados if isinstance(x, dict) and (x.get("instrumental") or x.get("plainLyrics"))] \
        if isinstance(resultados, list) else []
    if c.get("duracion"):
        # Preferir la versión con la misma duración (±3 s): evita remixes y en vivo
        utiles.sort(key=lambda x: abs((x.get("duration") or 0) - c["duracion"]) > 3)
    if not utiles:
        return ""
    if utiles[0].get("instrumental"):
        return "(instrumental)"
    return " / ".join(l.strip() for l in utiles[0]["plainLyrics"].splitlines() if l.strip())[:MAX_LETRA]


def letras_con_cache(canciones):
    """Rellena c["letra"]. Primero DynamoDB; lo que falte, LRCLIB en serie, y se guarda."""
    ids = list({c["id"] for c in canciones})
    r = dynamodb.batch_get_item(RequestItems={TABLA_LETRAS: {"Keys": [{"id": i} for i in ids]}})
    # shortcut: se ignoran UnprocessedKeys (es solo caché); si faltan, se vuelven a pedir a LRCLIB
    en_cache = {it["id"]: it["letra"] for it in r["Responses"].get(TABLA_LETRAS, [])}
    nuevas = []
    for c in canciones:
        if c["id"] in en_cache:
            c["letra"] = en_cache[c["id"]]
            continue
        try:
            c["letra"] = buscar_letra(c)
            nuevas.append({"id": c["id"], "letra": c["letra"], "expira": int(time.time()) + TTL_LETRAS})
        except LetraNoDisponible as e:
            print(f"LRCLIB falló para {c['id']}: {e}")
            c["letra"] = ""
    with dynamodb.Table(TABLA_LETRAS).batch_writer(overwrite_by_pkeys=["id"]) as w:
        for item in nuevas:
            w.put_item(Item=item)
    return len(en_cache), len(nuevas)


def moods_con_letra(canciones):
    con_letra = [c for c in canciones if c["letra"]]
    if not con_letra:
        return {}, None, {"inputTokens": 0, "outputTokens": 0}
    texto, modelo, uso = conversar(SISTEMA_MOOD, con_letra, 12)
    crudo = json_del_modelo(texto)
    moods = {}
    for i, c in enumerate(con_letra, start=1):
        mood = normalizar(crudo.get(str(i), ""), MOODS, "")
        if mood:
            moods[c["id"]] = mood
    return moods, modelo, uso


def procesar(mensaje):
    trabajo, canciones = mensaje["trabajo"], mensaje["canciones"]
    desde_cache, de_lrclib = letras_con_cache(canciones)
    moods, modelo, uso = moods_con_letra(canciones)
    expira = int(time.time()) + TTL_REFINADO
    with dynamodb.Table(TABLA_REFINADO).batch_writer() as w:
        for c in canciones:
            item = {"trabajo": trabajo, "cancion": c["id"], "conLetra": bool(c["letra"]), "expira": expira}
            if c["id"] in moods:
                item["mood"] = moods[c["id"]]
            w.put_item(Item=item)
    print(json.dumps({"ruta": "refinar", "trabajo": trabajo, "canciones": len(canciones),
                      "letrasCache": desde_cache, "letrasLrclib": de_lrclib,
                      "conLetra": sum(1 for c in canciones if c["letra"]), "modelo": modelo, **uso}))


def lambda_handler(event, context):
    # batch_size = 1. Si algo falla (Bedrock, DynamoDB), la excepción devuelve el mensaje a la cola:
    # SQS lo reintenta y, tras 3 intentos, lo manda a la DLQ
    for record in event["Records"]:
        procesar(json.loads(record["body"]))
