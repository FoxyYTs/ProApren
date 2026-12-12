# /// script
# requires-python = ">=3.11"
# dependencies = ["spotipy>=2.25"]
# ///
"""Estadísticas personales de Spotify.

  uv run spotify_stats.py playlists          -> salida/canciones.csv, duplicados.txt, top.txt
  uv run spotify_stats.py duplicados         -> rehace duplicados.txt desde canciones.csv (sin red)
  uv run spotify_stats.py historial <carpeta> -> salida/historial.txt (export "historial ampliado")
  uv run spotify_stats.py test               -> autochequeo sin red

Requiere SPOTIFY_CLIENT_ID en el entorno (app de developer.spotify.com con
redirect URI http://127.0.0.1:8888/callback). Usa PKCE: no hace falta el secret.
"""
import csv
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).parent / "salida"
SCOPES = "playlist-read-private playlist-read-collaborative user-top-read user-library-read"
DUP_PLAYLISTS = {"patatax", "♥ Tus me gusta"}  # vacío = todas
RANGES = {"short_term": "Últimas ~4 semanas", "medium_term": "Últimos ~6 meses", "long_term": "Todo el tiempo"}


def norm(name, artist):
    """Clave para detectar la misma canción con IDs distintos (single vs álbum, remaster...)."""
    name = re.sub(r"\s*[-(\[].*?(remaster|version|versión|edit|mono|stereo|live|en vivo).*$", "", name, flags=re.I)
    return f"{name.strip().lower()}|{artist.strip().lower()}"


def client():
    import spotipy
    from spotipy.oauth2 import SpotifyPKCE

    cid = os.environ.get("SPOTIFY_CLIENT_ID") or sys.exit("Falta SPOTIFY_CLIENT_ID en el entorno")
    cache = Path.home() / ".cache" / "spotify-stats-token"
    return spotipy.Spotify(auth_manager=SpotifyPKCE(
        client_id=cid, redirect_uri="http://127.0.0.1:8888/callback", scope=SCOPES, cache_path=str(cache)))


def paginate(sp, page):
    while page:
        yield from page["items"]
        page = sp.next(page)


def rows_from(playlist, items):
    for it in items:
        t = it.get("track") or it.get("item")  # Spotify renombró el campo en 2026; soporta ambos
        if not t or t.get("type") != "track":  # pistas borradas, podcasts
            continue
        artists = ", ".join(a["name"] for a in t["artists"])
        yield {"playlist": playlist, "cancion": t["name"], "artistas": artists, "album": t["album"]["name"],
               "duracion": f"{t['duration_ms'] // 60000}:{t['duration_ms'] // 1000 % 60:02d}",
               "id": t.get("id") or "", "clave": norm(t["name"], t["artists"][0]["name"] if t["artists"] else "")}


def cmd_playlists():
    from spotipy.exceptions import SpotifyException

    sp = client()
    me = sp.current_user()["id"]
    rows = list(rows_from("♥ Tus me gusta", paginate(sp, sp.current_user_saved_tracks(limit=50))))
    for pl in paginate(sp, sp.current_user_playlists(limit=50)):
        try:
            rows += rows_from(pl["name"], paginate(sp, sp.playlist_items(pl["id"], limit=100)))
        except SpotifyException as e:  # playlists ajenas/editoriales pueden dar 403 en modo desarrollo
            print(f"  omitida '{pl['name']}' (dueño {pl['owner']['id']}{', tuya' if pl['owner']['id'] == me else ''}): {e.http_status}")
    OUT.mkdir(exist_ok=True)
    with open(OUT / "canciones.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["playlist"])
        w.writeheader()
        w.writerows(rows)
    (OUT / "duplicados.txt").write_text(duplicates_report(rows), encoding="utf-8")
    (OUT / "top.txt").write_text(top_report(sp), encoding="utf-8")
    print(f"{len(rows)} pistas -> {OUT}/canciones.csv, duplicados.txt, top.txt")


def duplicates_report(rows):
    by_key = defaultdict(list)
    for r in rows:
        if DUP_PLAYLISTS and r["playlist"] not in DUP_PLAYLISTS:
            continue
        by_key[r["clave"]].append(r)
    within, across = [], []
    for group in by_key.values():
        if len(group) < 2:
            continue
        counts = Counter(r["playlist"] for r in group)
        label = f"{group[0]['cancion']} — {group[0]['artistas']}"
        within += [f"  {label}  ×{n} en '{pl}'" for pl, n in counts.items() if n > 1]
        if len(counts) > 1:
            across.append(f"  {label}\n      en: {', '.join(sorted(counts))}")
    return ("REPETIDAS DENTRO DE UNA MISMA PLAYLIST\n" + ("\n".join(sorted(within)) or "  (ninguna)")
            + "\n\nEN VARIAS PLAYLISTS\n" + ("\n".join(sorted(across)) or "  (ninguna)") + "\n")


def cmd_duplicados():
    """Regenera duplicados.txt desde canciones.csv sin llamar a la API."""
    with open(OUT / "canciones.csv", encoding="utf-8") as f:
        (OUT / "duplicados.txt").write_text(duplicates_report(list(csv.DictReader(f))), encoding="utf-8")
    print(f"-> {OUT}/duplicados.txt")


def top_report(sp):
    out = []
    for rng, label in RANGES.items():
        tracks = sp.current_user_top_tracks(limit=50, time_range=rng)["items"]
        artists = sp.current_user_top_artists(limit=50, time_range=rng)["items"]
        out.append(f"=== {label} ===\n-- Canciones --")
        out += [f"{i:2}. {t['name']} — {', '.join(a['name'] for a in t['artists'])}" for i, t in enumerate(tracks, 1)]
        out.append("-- Artistas --")
        out += [f"{i:2}. {a['name']}" for i, a in enumerate(artists, 1)]
        out.append("")
    return "\n".join(out)


def history_report(plays, n=50):
    """plays: registros del export ampliado (Streaming_History_Audio_*.json)."""
    songs, artists, years = Counter(), Counter(), Counter()
    for p in plays:
        if not p.get("master_metadata_track_name"):  # podcasts/audiolibros
            continue
        ms = p["ms_played"]
        songs[f"{p['master_metadata_track_name']} — {p['master_metadata_album_artist_name']}"] += ms
        artists[p["master_metadata_album_artist_name"]] += ms
        years[p["ts"][:4]] += ms

    def h(ms):
        return f"{ms / 3_600_000:8.1f} h"

    out = [f"TOTAL: {h(sum(years.values())).strip()} en {len(plays)} reproducciones", "", "-- Por año --"]
    out += [f"{y}  {h(ms)}" for y, ms in sorted(years.items())]
    out += ["", f"-- Top {n} artistas por tiempo --"]
    out += [f"{i:3}. {h(ms)}  {a}" for i, (a, ms) in enumerate(artists.most_common(n), 1)]
    out += ["", f"-- Top {n} canciones por tiempo --"]
    out += [f"{i:3}. {h(ms)}  {s}" for i, (s, ms) in enumerate(songs.most_common(n), 1)]
    return "\n".join(out) + "\n"


def cmd_historial(folder):
    files = glob.glob(os.path.join(folder, "**", "Streaming_History_Audio_*.json"), recursive=True)
    if not files:
        sys.exit(f"No hay Streaming_History_Audio_*.json en {folder}")
    plays = [p for f in files for p in json.loads(Path(f).read_text(encoding="utf-8"))]
    OUT.mkdir(exist_ok=True)
    (OUT / "historial.txt").write_text(history_report(plays), encoding="utf-8")
    print(f"{len(plays)} reproducciones de {len(files)} archivos -> {OUT}/historial.txt")


def cmd_test():
    DUP_PLAYLISTS.clear()
    assert norm("Song - 2011 Remaster", "A") == norm("Song", "a")
    assert norm("Song (Live)", "A") == norm("Song", "A")
    assert norm("Song", "A") != norm("Song", "B")
    r = lambda pl, k: {"playlist": pl, "clave": k, "cancion": k, "artistas": "x"}
    rep = duplicates_report([r("P1", "a"), r("P1", "a"), r("P2", "a"), r("P1", "b")])
    assert "×2 en 'P1'" in rep and "en: P1, P2" in rep and "b —" not in rep
    p = lambda ms, t="T": {"ts": "2024-01-01T00:00:00Z", "ms_played": ms,
                            "master_metadata_track_name": t, "master_metadata_album_artist_name": "Art"}
    rep = history_report([p(3_600_000), p(3_600_000), p(1000, None)])
    assert "TOTAL: 2.0 h" in rep and "2024       2.0 h" in rep
    DUP_PLAYLISTS.add("P1")
    assert "en: P1, P2" not in duplicates_report([r("P1", "a"), r("P2", "a")])
    print("ok")


if __name__ == "__main__":
    cmd, *args = sys.argv[1:] or ["playlists"]
    {"playlists": cmd_playlists, "duplicados": cmd_duplicados, "historial": cmd_historial, "test": cmd_test}[cmd](*args)
