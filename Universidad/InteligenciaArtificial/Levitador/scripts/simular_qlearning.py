#!/usr/bin/env python3
"""
Emula el levitador para probar el Q-learning (m5) sin el ESP32.

El controlador es una copia linea por linea del de src/main.cpp (mediana de 3,
filtro de de/dt, accion integral sobre el equilibrio, tabla Q, epsilon-greedy,
episodios de EPISODIO_S desde el fondo). Lo unico inventado es la planta,
ajustada a mano a Datos/error_tiempo.csv (corrida real del centroide):
  - el ventilador responde con retardo de primer orden (TAU_VENTILADOR)
  - la pelota es muy amortiguada: su velocidad tiende a K_VEL*(PWM - equilibrio)
  - en el fondo no despega hasta equilibrio + EMPUJE_DESPEGUE (real: ~198 con eq ~137)
  - cerca del tope se queda pegada (el aire se frena contra la tapa): el
    equilibrio baja hasta ALIVIO_TOPE PWM en los ultimos cm
  - el equilibrio real cambia entre corridas (135-155) -> la integral sirve
  - HC-SR04 con ruido, ecos perdidos y lecturas sueltas falsas
Para validar el modelo corre tambien el difuso por centroide y lo compara.

Uso:
    .venv/bin/python scripts/simular_qlearning.py
    .venv/bin/python scripts/simular_qlearning.py --episodios 150 --seed 3
"""

import argparse
import csv
import random
import sys

import matplotlib.pyplot as plt

from comparar import metricas

# ---- Constantes copiadas de src/main.cpp ----
TUBE_LENGTH_CM = 31.0
INTERVALO_CONTROL_S = 0.060
ALFA_DERIVADA = 0.5
PWM_EQUILIBRIO_INICIAL = 152
KI_EQUILIBRIO = 0.4
EQUILIBRIO_MIN, EQUILIBRIO_MAX = 130.0, 185.0

Q_BORDES_ERROR = [-8, -4, -2, -0.75, 0.75, 2, 4, 8]
Q_BORDES_DERIVADA = [-25, -8, 8, 25]
Q_N_DERIVADA = len(Q_BORDES_DERIVADA) + 1
Q_N_ESTADOS = (len(Q_BORDES_ERROR) + 1) * Q_N_DERIVADA
Q_ACCIONES = [-35, -20, -8, 0, 8, 20, 35]
Q_ALFA, Q_GAMMA = 0.3, 0.95
Q_EPSILON_INICIAL, Q_EPSILON_MIN, Q_EPSILON_DECAE = 0.3, 0.02, 0.97
Q_ALTURA_FONDO, Q_ALTURA_TOPE = 1.0, 29.5
EPISODIO_S = 20

# Difuso (centroide), para validar la planta contra la corrida real
E_SETS = [(-40, -40, -8, -2), (-4, 0, 0, 4), (2, 8, 40, 40)]
D_SETS = [(-400, -400, -25, -5), (-10, 0, 0, 10), (5, 25, 400, 400)]
S = {"mb": (-45, -35, -35, -25), "b": (-22, -14, -14, -6), "m": (-6, 0, 0, 6),
     "a": (6, 14, 14, 22), "ma": (25, 35, 35, 45)}
REGLAS = [["ma", "ma", "m"], ["a", "m", "b"], ["m", "b", "mb"]]

# ---- Planta (inventada, ajustada a la corrida real) ----
DT_FISICA = 0.005
TAU_VENTILADOR = 0.3      # s
TAU_PELOTA = 0.25         # s
K_VEL = 0.6               # cm/s por unidad de PWM sobre el equilibrio
EMPUJE_DESPEGUE = 50      # PWM extra para despegar del fondo
ALIVIO_TOPE = 15          # PWM que baja el equilibrio pegada al tope
RUIDO_CM = 0.3
P_SIN_ECO, P_ECO_FALSO = 0.03, 0.02


def pertenencia(t, x):
    a, b, c, d = t
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    return (x - a) / (b - a) if x < b else (d - x) / (d - c)


def difuso_centroide(e, de):
    fuerza = [[min(pertenencia(E_SETS[i], e), pertenencia(D_SETS[j], de)) for j in range(3)] for i in range(3)]
    num = den = 0.0
    x = -45.0
    while x <= 45.001:
        agr = max((min(fuerza[i][j], pertenencia(S[REGLAS[i][j]], x))
                   for i in range(3) for j in range(3) if fuerza[i][j] > 0), default=0.0)
        num += x * agr
        den += agr
        x += 0.5
    return num / den if den > 0 else 0.0


def franja(x, bordes):
    return sum(x >= b for b in bordes)


def estado_q(e, de):
    return franja(e, Q_BORDES_ERROR) * Q_N_DERIVADA + franja(de, Q_BORDES_DERIVADA)


class Planta:
    def __init__(self, rng, equilibrio):
        self.rng, self.eq = rng, equilibrio
        self.h = self.v = 0.0
        self.pwm_ef = 0.0

    def avanzar(self, pwm, segundos):
        for _ in range(round(segundos / DT_FISICA)):
            self.pwm_ef += (pwm - self.pwm_ef) * DT_FISICA / TAU_VENTILADOR
            eq = self.eq - ALIVIO_TOPE * min(max((self.h - 24) / 7, 0), 1)
            if self.h <= 0 and self.pwm_ef < eq + EMPUJE_DESPEGUE:
                self.v = 0.0  # apoyada en el fondo
                continue
            self.v += (K_VEL * (self.pwm_ef - eq) - self.v) * DT_FISICA / TAU_PELOTA
            self.h += self.v * DT_FISICA
            if self.h <= 0 or self.h >= TUBE_LENGTH_CM:
                self.h = min(max(self.h, 0.0), TUBE_LENGTH_CM)
                self.v = 0.0

    def leer(self):
        r = self.rng.random()
        if r < P_SIN_ECO:
            return None
        if r < P_SIN_ECO + P_ECO_FALSO:
            return self.rng.uniform(0, TUBE_LENGTH_CM)
        return min(max(self.h + self.rng.gauss(0, RUIDO_CM), 0.0), TUBE_LENGTH_CM)


class Controlador:
    """pasoControl() + qLearning() de src/main.cpp."""

    def __init__(self, metodo, Q, rng):
        self.metodo, self.Q, self.rng = metodo, Q, rng
        self.epsilon, self.explorar = Q_EPSILON_INICIAL, False
        self.reiniciar()

    def reiniciar(self):
        self.hist, self.e_prev, self.d_filt = [], None, 0.0
        self.eq = PWM_EQUILIBRIO_INICIAL
        self.s_prev, self.a_prev, self.retorno = -1, 0, 0.0

    def q_learning(self, e, de, setpoint):
        h = e + setpoint
        if h < Q_ALTURA_FONDO or h > Q_ALTURA_TOPE:  # en los extremos no se aprende
            self.s_prev = -1
            return Q_ACCIONES[-1] if h < Q_ALTURA_FONDO else Q_ACCIONES[0]
        Q, s = self.Q, estado_q(e, de)
        if self.s_prev >= 0:
            r = -abs(e) - 0.02 * abs(de)
            q = Q[self.s_prev][self.a_prev]
            Q[self.s_prev][self.a_prev] = q + Q_ALFA * (r + Q_GAMMA * max(Q[s]) - q)
            self.retorno += r
        if self.explorar and self.rng.random() < self.epsilon:
            a = self.rng.randrange(len(Q_ACCIONES))
        else:
            a = Q[s].index(max(Q[s]))  # empate -> la primera, como mejorAccion()
        self.s_prev, self.a_prev = s, a
        return Q_ACCIONES[a]

    def paso(self, lectura, setpoint):
        if lectura is None:
            return None
        self.hist = (self.hist + [lectura])[-3:]
        h = sorted(self.hist)[1] if len(self.hist) == 3 else lectura
        e = h - setpoint
        if self.e_prev is not None:
            self.d_filt = ALFA_DERIVADA * (e - self.e_prev) / INTERVALO_CONTROL_S + (1 - ALFA_DERIVADA) * self.d_filt
            self.eq = min(max(self.eq - KI_EQUILIBRIO * e * INTERVALO_CONTROL_S, EQUILIBRIO_MIN), EQUILIBRIO_MAX)
        self.e_prev = e
        corr = self.q_learning(e, self.d_filt, setpoint) if self.metodo == "q_learning" else difuso_centroide(e, self.d_filt)
        pwm = min(max(int(self.eq + corr), 0), 255)
        return e, self.d_filt, h, pwm


def correr(ctrl, planta, segundos, setpoint):
    """Un episodio / prueba desde el fondo. Devuelve filas t,e,de,h,pwm."""
    ctrl.reiniciar()
    filas, pwm = [], 0
    for k in range(round(segundos / INTERVALO_CONTROL_S)):
        out = ctrl.paso(planta.leer(), setpoint)
        if out:
            pwm = out[3]
            filas.append([k * INTERVALO_CONTROL_S, *out])
        planta.avanzar(pwm, INTERVALO_CONTROL_S)  # sin eco el PWM se queda igual
    return filas


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--episodios", type=int, default=100)
    p.add_argument("--prueba-s", type=int, default=120)
    p.add_argument("--setpoint", type=float, default=15.0)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--out", default="Datos/sim_qlearning")
    args = p.parse_args()

    rng = random.Random(args.seed)
    Q = [[0.0] * len(Q_ACCIONES) for _ in range(Q_N_ESTADOS)]
    ctrl = Controlador("q_learning", Q, rng)

    # Entrenamiento: como el comando e<n>
    ctrl.explorar = True
    curva = []
    print("episodio,epsilon,error_medio_cm,retorno")
    for ep in range(1, args.episodios + 1):
        filas = correr(ctrl, Planta(rng, rng.uniform(135, 155)), EPISODIO_S, args.setpoint)
        err = sum(abs(f[1]) for f in filas) / len(filas)
        curva.append((ep, ctrl.epsilon, err, ctrl.retorno))
        print(f"{ep},{ctrl.epsilon:.3f},{err:.2f},{ctrl.retorno:.1f}")
        ctrl.epsilon = max(Q_EPSILON_MIN, ctrl.epsilon * Q_EPSILON_DECAE)
    ctrl.explorar = False

    # Prueba voraz (como t120) contra el difuso, misma planta y mismo ruido
    eq_prueba = rng.uniform(135, 155)
    seed_prueba = rng.random()
    pruebas = {}
    for metodo in ("q_learning", "centroide"):
        c = ctrl if metodo == "q_learning" else Controlador(metodo, Q, rng)
        pruebas[metodo] = correr(c, Planta(random.Random(seed_prueba), eq_prueba), args.prueba_s, args.setpoint)

    print(f"\nPrueba {args.prueba_s} s, equilibrio de la planta {eq_prueba:.1f}")
    print(f"{'metodo':<12} | prom |e| | max |e| conv | oscilacion | convergencia s")
    for m, filas in pruebas.items():
        mae, emax, osc, tconv = metricas([[f[0], f[1]] for f in filas])
        print(f"{m:<12} | {mae:8.2f} | {emax:12.2f} | {osc:10.2f} | {tconv:8.2f}")

    with open(args.out + ".csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metodo", "t_s", "error_cm", "derror_cms", "altura_cm", "pwm"])
        for m, filas in pruebas.items():
            w.writerows([m] + [f"{x:.3f}" if isinstance(x, float) else x for x in fila] for fila in filas)
    with open(args.out + "_curva.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["episodio", "epsilon", "error_medio_cm", "retorno"])
        w.writerows(curva)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 8))
    ax1.plot([c[0] for c in curva], [c[2] for c in curva], marker="o", markersize=3, color="#17a2b8")
    ax1.set_xlabel("Episode")
    ax1.set_ylabel("Mean |error| (cm)")
    ax1.set_title("Q-learning training (simulated plant)")
    ax1.grid(True, alpha=0.3)
    for m, etiqueta, color in (("centroide", "Fuzzy (centroid)", "#2b7de9"), ("q_learning", "Q-learning", "#17a2b8")):
        ax2.plot([f[0] for f in pruebas[m]], [f[1] for f in pruebas[m]], linewidth=1.2, color=color, label=etiqueta)
    ax2.axhline(0, color="black", linestyle="--", linewidth=1.2, label="Reference (error = 0)")
    ax2.set_xlabel("Time (s)")
    ax2.set_ylabel("Error (cm)")
    ax2.set_title("Error vs Time — simulated")
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc="lower right")
    fig.tight_layout()
    for ext in (".png", ".pdf"):
        fig.savefig(args.out + ext, dpi=150)
    print(f"\nGuardado {args.out}.csv, {args.out}_curva.csv y {args.out}.png/.pdf")


if __name__ == "__main__":
    # autochequeo: las franjas coinciden con estadoQ() del firmware
    assert estado_q(-15, 0) == 2 and estado_q(0, 0) == 4 * Q_N_DERIVADA + 2 and estado_q(20, 30) == Q_N_ESTADOS - 1
    sys.exit(main())
