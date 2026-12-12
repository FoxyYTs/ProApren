#!/usr/bin/env python3
"""
Dos graficas Error vs. Tiempo (media de maximos vs centroide, media de maximos
vs centro de sumas) y una tabla comparativa Fuzzy / ANN / LR.

Uso:
    python3 scripts/comparar.py
    python3 scripts/comparar.py --ann error_ann.csv --lr error_lr.csv

Los CSV de ANN y LR deben tener al menos las columnas t_s,error_cm.
Metricas (convergencia = primer instante desde el cual |e| <= BANDA durante SOSTEN s;
la primera entrada a la banda no sirve: la pelota cruza el 0 mientras sobrepasa):
  promedio de error  = media de |e| en toda la prueba
  error maximo       = max |e| despues de converger (el inicial siempre es el setpoint)
  oscilacion promedio= media pico a pico entre extremos consecutivos despues de converger
  tiempo convergencia= instante de convergencia
"""

import argparse
import csv
import math
import os
import sys

import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
from leer_error import METODOS, leer_csv  # noqa: E402

BANDA = 4.0  # cm: en permanente los tres metodos oscilan +-2-3 cm, una banda de 2 no se sostiene
SOSTEN = 5.0  # s seguidos dentro de la banda
HISTERESIS = 0.5  # cm: ignora el ruido del HC-SR04 al buscar picos


def picos(errores, h=HISTERESIS):
    """Extremos alternos (max/min) que se separan mas de h del anterior."""
    ext = [errores[0]]
    subiendo = None
    for e in errores[1:]:
        if subiendo is None:
            if abs(e - ext[-1]) > h:
                subiendo = e > ext[-1]
                ext.append(e)
        elif (subiendo and e > ext[-1]) or (not subiendo and e < ext[-1]):
            ext[-1] = e
        elif abs(e - ext[-1]) > h:
            subiendo = not subiendo
            ext.append(e)
    return ext


def metricas(filas):
    t = [f[0] for f in filas]
    e = [f[1] for f in filas]
    i0, dentro = None, None
    for i, x in enumerate(e):
        if abs(x) > BANDA:
            dentro = None
        elif dentro is None:
            dentro = i
        elif t[i] - t[dentro] >= SOSTEN:
            i0 = dentro
            break
    mae = sum(abs(x) for x in e) / len(e)
    if i0 is None:
        return mae, math.nan, math.nan, math.nan
    perm = e[i0:]
    ext = picos(perm)[1:]  # el primero es el punto de entrada, no un pico
    pp = [abs(a - b) for a, b in zip(ext, ext[1:])]
    osc = sum(pp) / len(pp) if pp else 0.0
    return mae, max(abs(x) for x in perm), osc, t[i0]


def leer_simple(ruta):
    with open(ruta) as f:
        return [[float(r["t_s"]), float(r["error_cm"])] for r in csv.DictReader(f)]


def graficar_par(datos, a, b, salida):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for mid, _, etiqueta, color in METODOS:
        if mid in (a, b):
            ax.plot([f[0] for f in datos[mid]], [f[1] for f in datos[mid]],
                    linewidth=1.3, color=color, label=etiqueta)
    ax.axhline(0, color="black", linestyle="--", linewidth=1.2, label="Reference (error = 0)")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Error (cm)")
    ax.set_title(f"Error vs Time — {METODOS[a][2]} vs {METODOS[b][2]}")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()
    for ext in (".png", ".pdf"):
        fig.savefig(salida + ext, dpi=150)
    print(f"Grafica guardada en {salida}.png/.pdf")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--csv", default="error_tiempo.csv", help="CSV fuzzy de leer_error.py")
    p.add_argument("--ann", help="CSV t_s,error_cm de la ANN")
    p.add_argument("--lr", help="CSV t_s,error_cm de la regresion lineal")
    p.add_argument("--ql", help="CSV t_s,error_cm de Q-learning")
    p.add_argument("--fuzzy", type=int, default=1,
                   help="Metodo fuzzy que va en la tabla (0 centroide, 1 media de maximos, 2 centro de sumas)")
    p.add_argument("--tabla-out", default="tabla_comparativa.csv")
    args = p.parse_args()

    datos = leer_csv(args.csv)
    graficar_par(datos, 1, 0, "error_tiempo_mom_vs_centroide")
    graficar_par(datos, 1, 2, "error_tiempo_mom_vs_centro_sumas")

    filas = [(f"Fuzzy ({METODOS[args.fuzzy][2]})", datos[args.fuzzy])]
    for nombre, ruta in (("ANN", args.ann), ("LR", args.lr), ("QL", args.ql)):
        if ruta:
            filas.append((nombre, leer_simple(ruta)))
        else:
            print(f"Sin datos de {nombre} (usa --{nombre.lower()}); queda vacia en la tabla.")
            filas.append((nombre, None))

    cab = ["Controlador", "Promedio de error (cm)", "Error maximo (cm)",
           "Oscilacion promedio (cm)", "Tiempo de convergencia (s)"]
    with open(args.tabla_out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cab)
        print("\n| " + " | ".join(cab) + " |\n|" + "---|" * len(cab))
        for nombre, d in filas:
            vals = [f"{v:.2f}" for v in metricas(d)] if d else ["—"] * 4
            w.writerow([nombre] + vals)
            print("| " + " | ".join([nombre] + vals) + " |")
    print(f"\nTabla guardada en {args.tabla_out}")


if __name__ == "__main__":
    # autochequeo de picos(): onda +-1 con ruido chico -> pico a pico 2
    assert picos([0, 1, 0.9, 1, -1, -0.8, -1, 1]) == [0, 1, -1, 1]
    main()
