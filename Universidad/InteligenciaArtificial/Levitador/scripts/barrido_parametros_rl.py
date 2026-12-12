#!/usr/bin/env python3
"""Barrido de parametros del Q-learning y del mixto (transformer + Q) en la planta
emulada: 3 semillas, 100 episodios, prueba de 120 s. Imprime prom, max, osc, conv.
Uso: .venv/bin/python scripts/barrido_parametros_rl.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import simular_qlearning as sq  # noqa: E402
import simular_mixto as sm  # noqa: E402
from comparar import metricas  # noqa: E402


def prueba(fab):
    out = []
    for s in (1, 2, 3):
        rng = random.Random(s)
        c = fab([[0.0] * 7 for _ in range(sq.Q_N_ESTADOS)], rng)
        sm.entrenar(c, rng, 100, 15.0)
        eq, sr = rng.uniform(135, 155), rng.random()
        f = sq.correr(c, sq.Planta(random.Random(sr), eq), 120, 15.0)
        out.append(metricas([[x[0], x[1]] for x in f]))
    return " ".join(f"{sum(r[i] for r in out) / 3:.2f}" for i in range(4))


mixto = lambda Q, r: sm.ControladorMixto("mixto", Q, r)
ql = lambda Q, r: sq.Controlador("q_learning", Q, r)
base = list(sm.Q_ACCIONES_MIXTO)
for realim in ("total", "base"):
    sm.REALIMENTACION = realim
    for k in (0.5, 1, 2):
        sm.Q_ACCIONES_MIXTO = [a * k for a in base]
        print(f"mixto realim={realim} acciones=+-{6 * k:g}: {prueba(mixto)}")
sm.REALIMENTACION, sm.Q_ACCIONES_MIXTO = "base", base
for a in (0.1, 0.3, 0.5):
    sq.Q_ALFA = a
    print(f"mixto alfa={a}: {prueba(mixto)}")
    print(f"q_learning alfa={a}: {prueba(ql)}")
sq.Q_ALFA = 0.3
for g in (0.8, 0.95):
    sq.Q_GAMMA = g
    print(f"q_learning gamma={g}: {prueba(ql)}")
