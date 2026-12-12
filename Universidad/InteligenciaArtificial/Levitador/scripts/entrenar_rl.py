#!/usr/bin/env python3
"""
Entrena en el levitador el Q-learning (m5) o el mixto (m6) con el comando e<n>
del firmware y guarda la curva de aprendizaje (lineas EPISODIO,... del ESP32).

Uso (desde la raiz del proyecto, con el monitor serial de VS Code cerrado):
    .venv/bin/python scripts/entrenar_rl.py --metodo 5 --episodios 60 --borrar
    .venv/bin/python scripts/entrenar_rl.py --metodo 6 --episodios 60 --borrar
Despues, las pruebas de 120 s:
    .venv/bin/python scripts/leer_error.py --order 5 --warmup 0 --out Datos/error_ql.csv --plot-out Datos/error_ql.png
    .venv/bin/python scripts/leer_error.py --order 6 --warmup 0 --out Datos/error_mixto.csv --plot-out Datos/error_mixto.png

Cada episodio dura 20 s + 3 s de caida: 60 episodios son ~23 min.
La tabla queda guardada en la flash del ESP32, asi que leer_error.py (que lo reinicia) la usa.
"""

import argparse
import csv
import sys
import time

import matplotlib.pyplot as plt

SALIDA = {5: "Datos/error_ql_curva", 6: "Datos/error_mixto_curva"}
ETIQUETA = {5: "Q-learning", 6: "Hybrid Transformer + RL"}
COLOR = {5: "#17a2b8", 6: "#e67e22"}


def parsear_episodio(linea):
    """'EPISODIO,3,0.282,7.41,-1100.5' -> (3, 0.282, 7.41, -1100.5); otra linea -> None."""
    partes = linea.split(",")
    if len(partes) != 5 or partes[0] != "EPISODIO" or partes[1] == "n":
        return None
    try:
        return int(partes[1]), float(partes[2]), float(partes[3]), float(partes[4])
    except ValueError:
        return None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--metodo", type=int, choices=(5, 6), required=True, help="5 Q-learning, 6 mixto")
    p.add_argument("--episodios", type=int, default=60)
    p.add_argument("--borrar", action="store_true", help="Empezar con la tabla en ceros (comando r)")
    p.add_argument("--setpoint", type=float, default=15.0)
    p.add_argument("--port", default="/dev/ttyACM0")
    p.add_argument("--baud", type=int, default=115200)
    p.add_argument("--out", default=None, help="Prefijo de salida (por defecto Datos/error_ql_curva o Datos/error_mixto_curva)")
    args = p.parse_args()
    out = args.out or SALIDA[args.metodo]

    import serial

    curva = []
    with serial.Serial(args.port, args.baud, timeout=2) as ser:
        ser.dtr, ser.rts = False, True  # mismo reset limpio que leer_error.py
        time.sleep(0.2)
        ser.rts = False
        time.sleep(7)
        ser.reset_input_buffer()
        for comando in [f"s{args.setpoint:g}", f"m{args.metodo}"] + (["r"] if args.borrar else []) + [f"e{args.episodios}"]:
            ser.write((comando + "\n").encode())
            time.sleep(0.3)
        limite = time.time() + args.episodios * 30 + 60
        while time.time() < limite:
            linea = ser.readline().decode(errors="ignore").strip()
            if linea == "FIN_ENTRENAMIENTO":
                break
            ep = parsear_episodio(linea)
            if ep:
                curva.append(ep)
                print(f"episodio {ep[0]:3d}  epsilon {ep[1]:.3f}  error medio {ep[2]:5.2f} cm")
            elif linea.startswith(("ENTRENANDO", "TABLA_Q")):
                print(linea)
        else:
            print("Se agoto el tiempo sin ver FIN_ENTRENAMIENTO; se guarda lo capturado.", file=sys.stderr)

    if not curva:
        sys.exit("No llego ningun episodio: revisar que el monitor serial este cerrado (fuser /dev/ttyACM0).")
    with open(out + ".csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["episodio", "epsilon", "error_medio_cm", "retorno"])
        w.writerows(curva)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot([c[0] for c in curva], [c[2] for c in curva], marker="o", markersize=3, color=COLOR[args.metodo],
            label=ETIQUETA[args.metodo])
    ax.set_xlabel("Episode")
    ax.set_ylabel("Mean |error| (cm)")
    ax.set_title(f"{ETIQUETA[args.metodo]} training (real levitator)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    for ext in (".png", ".pdf"):
        fig.savefig(out + ext, dpi=150)
    print(f"Guardado {out}.csv y {out}.png/.pdf")


if __name__ == "__main__":
    assert parsear_episodio("EPISODIO,3,0.282,7.41,-1100.5") == (3, 0.282, 7.41, -1100.5)
    assert parsear_episodio("EPISODIO,n,epsilon,error_medio_cm,retorno") is None
    main()
