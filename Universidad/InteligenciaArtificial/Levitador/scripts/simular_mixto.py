#!/usr/bin/env python3
"""
Emula el controlador mixto (transformer + aprendizaje por refuerzo) y lo compara
con el Q-learning puro, el transformer solo, la red m3 y el difuso en la misma planta.

Mixto: correccion = transformer(ultimos 3 pasos)  +  ajuste elegido por una tabla Q.
  - El transformer es el de include/transformer.h (entrenar_transformer.py, imita
    al difuso) y no se toca. Su entrada es [e, de/dt, correccion_anterior] x 3 pasos.
  - La tabla Q usa los mismos 45 estados y la misma recompensa que m5, pero sus
    acciones son ajustes pequenos (Q_ACCIONES_MIXTO) sumados al transformer.
La planta, el Q-learning y el difuso se importan de simular_qlearning.py.

Uso:
    .venv/bin/python scripts/simular_mixto.py
    .venv/bin/python scripts/simular_mixto.py --episodios 100 --semillas 1 2 3
"""

import argparse
import csv
import math
import os
import random
import re
import sys

import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
from comparar import metricas  # noqa: E402
import simular_qlearning as sq  # noqa: E402

Q_ACCIONES_MIXTO = [-6, -3, -1.5, 0, 1.5, 3, 6]  # +-6: el mejor del barrido (barrido_parametros_rl.py)
# "base": el transformer recibe como correccion_anterior su propia salida, sin el ajuste Q
# (si recibe el total, la exploracion del Q le mete entradas que nunca vio al entrenar)
REALIMENTACION = "base"
HEADER = os.path.join(os.path.dirname(__file__), "..", "include", "red_neuronal.h")


def cargar_red(ruta=HEADER):
    txt = open(ruta).read()
    num = lambda s: [float(x) for x in re.findall(r"-?\d+\.\d+(?:e-?\d+)?", s)]
    esc = {k: float(re.search(rf"{k} = (-?[\d.]+)f", txt).group(1))
           for k in ("ANN_ESC_ERROR", "ANN_ESC_DERIVADA", "ANN_ESC_SALIDA")}
    n = int(re.search(r"ANN_OCULTAS = (\d+)", txt).group(1))
    oculta = num(re.search(r"ANN_PESOS_OCULTA\[3\]\[ANN_OCULTAS\] = \{(.*?)\};", txt, re.S).group(1))
    salida = num(re.search(r"ANN_PESOS_SALIDA\[ANN_OCULTAS \+ 1\] = \{(.*?)\};", txt, re.S).group(1))
    assert len(oculta) == 3 * n and len(salida) == n + 1
    W = [oculta[i * n:(i + 1) * n] for i in range(3)]

    def red(e, de):  # mismo forward que redNeuronal() del firmware
        x = [1.0, max(-1, min(1, e / esc["ANN_ESC_ERROR"])), max(-1, min(1, de / esc["ANN_ESC_DERIVADA"]))]
        s = salida[n] + sum(math.tanh(sum(x[j] * W[j][i] for j in range(3))) * salida[i] for i in range(n))
        return math.tanh(s) * esc["ANN_ESC_SALIDA"]
    return red


RED = cargar_red()


def cargar_transformer(ruta=os.path.join(os.path.dirname(__file__), "..", "include", "transformer.h")):
    import numpy as np
    from entrenar_transformer import Transformer
    txt = open(ruta).read()
    num = lambda nombre: np.array([float(x) for x in re.findall(r"-?\d+\.\d+",
                                   re.search(rf"{nombre}(?:\[3\])+ = (\{{.*?\}});", txt).group(1))])
    escalar = lambda nombre: float(re.search(rf"{nombre} = (-?[\d.]+)f", txt).group(1))
    p = {k: num(f"TR_{k.upper()}").reshape(3, 3) for k in ("Wq", "Wk", "Wv", "P")}
    p["Wo"], p["b"] = num("TR_WO"), escalar("TR_B")
    tr = Transformer(p, num("TR_MEDIA"), num("TR_DESV"), escalar("TR_Y_MEDIA"), escalar("TR_Y_DESV"))
    return lambda hist: float(tr.predecir([hist])[0])


TRANSFORMER = cargar_transformer()


class ControladorMixto(sq.Controlador):
    """Igual que el de m5, pero la accion Q se suma al transformer.
    Metodos: "mixto" (transformer + Q), "transformer" (solo), "red" (m3 sola)."""

    def reiniciar(self):
        super().reiniciar()
        self.buf, self.corr_prev = [], 0.0

    def q_learning(self, e, de, setpoint):
        return self._correccion(e, de, setpoint)

    def _correccion(self, e, de, setpoint):
        if self.real == "red":
            return RED(e, de)
        self.buf = (self.buf + [[e, de, self.corr_prev]])[-3:]
        base = TRANSFORMER([self.buf[0]] * (3 - len(self.buf)) + self.buf)  # al inicio repite el primer paso
        self.corr_prev = base
        if self.real == "transformer":
            return base
        acciones = sq.Q_ACCIONES
        sq.Q_ACCIONES = Q_ACCIONES_MIXTO  # reutiliza la actualizacion de m5 con otras acciones
        try:
            h = e + setpoint
            if h < sq.Q_ALTURA_FONDO or h > sq.Q_ALTURA_TOPE:  # extremos: solo el transformer, sin aprender
                self.s_prev = -1
                return base
            total = base + sq.Controlador.q_learning(self, e, de, setpoint)
            if REALIMENTACION == "total":
                self.corr_prev = total
            return total
        finally:
            sq.Q_ACCIONES = acciones

    def paso(self, lectura, setpoint):
        self.real, self.metodo = self.metodo, "q_learning"  # paso() solo llama a q_learning() con ese nombre
        try:
            return super().paso(lectura, setpoint)
        finally:
            self.metodo = self.real


def entrenar(ctrl, rng, episodios, setpoint):
    ctrl.explorar, curva = True, []
    for ep in range(1, episodios + 1):
        filas = sq.correr(ctrl, sq.Planta(rng, rng.uniform(135, 155)), sq.EPISODIO_S, setpoint)
        curva.append((ep, ctrl.epsilon, sum(abs(f[1]) for f in filas) / len(filas), ctrl.retorno))
        ctrl.epsilon = max(sq.Q_EPSILON_MIN, ctrl.epsilon * sq.Q_EPSILON_DECAE)
    ctrl.explorar = False
    return curva


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--episodios", type=int, default=100)
    p.add_argument("--semillas", type=int, nargs="+", default=[1, 2, 3])
    p.add_argument("--prueba-s", type=int, default=120)
    p.add_argument("--setpoint", type=float, default=15.0)
    p.add_argument("--out", default="Datos/sim_mixto")
    args = p.parse_args()

    nombres = {"centroide": "Fuzzy (centroid)", "red": "ANN", "transformer": "Transformer",
               "q_learning": "Q-learning", "mixto": "Hybrid Transformer + RL"}
    colores = {"centroide": "#2b7de9", "red": "#8e44ad", "transformer": "#7f8c8d",
               "q_learning": "#17a2b8", "mixto": "#e67e22"}
    resumen = {m: [] for m in nombres}
    curvas, primera = {}, None

    for semilla in args.semillas:
        rng = random.Random(semilla)
        ql = sq.Controlador("q_learning", [[0.0] * len(sq.Q_ACCIONES) for _ in range(sq.Q_N_ESTADOS)], rng)
        mx = ControladorMixto("mixto", [[0.0] * len(Q_ACCIONES_MIXTO) for _ in range(sq.Q_N_ESTADOS)], rng)
        c_ql = entrenar(ql, rng, args.episodios, args.setpoint)
        c_mx = entrenar(mx, rng, args.episodios, args.setpoint)
        if primera is None:
            curvas = {"q_learning": c_ql, "mixto": c_mx}

        eq, seed_ruido = rng.uniform(135, 155), rng.random()  # misma planta y mismo ruido para los 4
        ctrls = {"centroide": sq.Controlador("centroide", None, rng), "red": ControladorMixto("red", None, rng),
                 "transformer": ControladorMixto("transformer", None, rng), "q_learning": ql, "mixto": mx}
        pruebas = {m: sq.correr(c, sq.Planta(random.Random(seed_ruido), eq), args.prueba_s, args.setpoint)
                   for m, c in ctrls.items()}
        print(f"\nSemilla {semilla}, equilibrio de la planta {eq:.1f}")
        for m, filas in pruebas.items():
            r = metricas([[f[0], f[1]] for f in filas])
            resumen[m].append(r)
            print(f"  {m:<11} prom {r[0]:.2f}  max {r[1]:.2f}  osc {r[2]:.2f}  conv {r[3]:.2f}")
        if primera is None:
            primera = pruebas

    print("\nPromedio de las semillas (prom, max, osc, conv):")
    with open(args.out + "_resumen.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metodo", "semillas", "error_prom_cm", "error_max_cm", "oscilacion_cm", "convergencia_s"])
        for m, rs in resumen.items():
            prom = [sum(r[i] for r in rs) / len(rs) for i in range(4)]
            w.writerow([m, len(rs)] + [f"{x:.2f}" for x in prom])
            print(f"  {m:<11} " + "  ".join(f"{x:.2f}" for x in prom))

    with open(args.out + ".csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metodo", "t_s", "error_cm", "derror_cms", "altura_cm", "pwm"])
        for m, filas in primera.items():
            w.writerows([m] + [f"{x:.3f}" if isinstance(x, float) else x for x in fila] for fila in filas)
    with open(args.out + "_curva.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metodo", "episodio", "epsilon", "error_medio_cm", "retorno"])
        for m, c in curvas.items():
            w.writerows([m, *fila] for fila in c)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 8))
    for m in ("q_learning", "mixto"):
        ax1.plot([c[0] for c in curvas[m]], [c[2] for c in curvas[m]], marker="o", markersize=2,
                 color=colores[m], label=nombres[m])
    ax1.set_xlabel("Episode")
    ax1.set_ylabel("Mean |error| (cm)")
    ax1.set_title("Training (simulated plant)")
    ax1.grid(True, alpha=0.3)
    ax1.legend()
    for m, filas in primera.items():
        ax2.plot([f[0] for f in filas], [f[1] for f in filas], linewidth=1.0, color=colores[m], label=nombres[m])
    ax2.axhline(0, color="black", linestyle="--", linewidth=1.2, label="Reference (error = 0)")
    ax2.set_xlabel("Time (s)")
    ax2.set_ylabel("Error (cm)")
    ax2.set_title("Error vs Time — simulated")
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc="lower right")
    fig.tight_layout()
    for ext in (".png", ".pdf"):
        fig.savefig(args.out + ext, dpi=150)
    print(f"\nGuardado {args.out}.csv, _resumen.csv, _curva.csv y .png/.pdf")


if __name__ == "__main__":
    # autochequeo: red y transformer cargados empujan hacia arriba abajo del setpoint y frenan arriba
    assert abs(RED(0, 0)) < 10 and RED(-15, 0) > 20 and RED(10, 30) < -20, (RED(0, 0), RED(-15, 0), RED(10, 30))
    assert TRANSFORMER([[-15, 0, 35]] * 3) > 20 and TRANSFORMER([[10, 30, -35]] * 3) < -20
    sys.exit(main())
