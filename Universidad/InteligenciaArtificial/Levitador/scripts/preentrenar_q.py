#!/usr/bin/env python3
"""
Preentrena la tabla Q de m5 en la planta emulada y la exporta a include/tabla_q.h
(comando 'p' del firmware).

Mismos estados, acciones y recompensa que el firmware. Cambia el entrenamiento:
  - Q(lambda) con trazas de reemplazo: reparte cada recompensa entre las ultimas
    acciones, porque la pelota tarda mas de un ciclo (60 ms) en reaccionar
  - 1000 episodios con alfa decreciente, cada uno con una planta distinta
    (retardos, ganancia y equilibrio al azar) para que no dependa del emulador
Entrena varias semillas y se queda con la mejor en plantas de validacion;
el error que imprime al final es de otras plantas (prueba).

Uso: .venv/bin/python scripts/preentrenar_q.py
"""
import os
import random
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(__file__))
import simular_qlearning as sq  # noqa: E402

ALFA, ALFA_FINAL, GAMMA, LAMBDA = 0.1, 0.02, 0.95, 0.8
EPISODIOS, SEMILLAS = 1000, 24
SALIDA = "include/tabla_q.h"


class ControladorTrazas(sq.Controlador):
    def __init__(self, Q, rng, alfa=ALFA):
        self.alfa, self.aprender, self.trazas = alfa, True, {}
        super().__init__("q_learning", Q, rng)

    def reiniciar(self):
        super().reiniciar()
        self.trazas = {}

    def q_learning(self, e, de, setpoint):
        h = e + setpoint
        if h < sq.Q_ALTURA_FONDO or h > sq.Q_ALTURA_TOPE:
            self.s_prev, self.trazas = -1, {}
            return sq.Q_ACCIONES[-1] if h < sq.Q_ALTURA_FONDO else sq.Q_ACCIONES[0]
        Q, s = self.Q, sq.estado_q(e, de)
        if self.s_prev >= 0 and self.aprender:
            delta = -abs(e) - 0.02 * abs(de) + GAMMA * max(Q[s]) - Q[self.s_prev][self.a_prev]
            self.trazas = {k: v * GAMMA * LAMBDA for k, v in self.trazas.items()
                           if k[0] != self.s_prev and v * GAMMA * LAMBDA > 0.01}
            self.trazas[(self.s_prev, self.a_prev)] = 1.0
            for (i, j), v in self.trazas.items():
                Q[i][j] += self.alfa * delta * v
        if self.explorar and self.rng.random() < self.epsilon:
            a = self.rng.randrange(len(sq.Q_ACCIONES))
        else:
            a = Q[s].index(max(Q[s]))
        self.s_prev, self.a_prev = s, a
        return sq.Q_ACCIONES[a]


def planta_al_azar(rng):
    sq.TAU_VENTILADOR = rng.uniform(0.2, 0.5)
    sq.TAU_PELOTA = rng.uniform(0.15, 0.4)
    sq.K_VEL = rng.uniform(0.4, 0.8)
    return sq.Planta(rng, rng.uniform(135, 155))


def evaluar(Q, semilla, n=10):
    """Error medio en n plantas, con la tabla congelada y sin explorar."""
    rng = random.Random(semilla)
    c = ControladorTrazas([f[:] for f in Q], rng)
    c.aprender = False
    total = 0.0
    for _ in range(n):
        filas = sq.correr(c, planta_al_azar(rng), 120, 15.0)
        total += sum(abs(f[1]) for f in filas) / len(filas)
    return total / n


def entrenar(semilla):
    rng = random.Random(semilla)
    c = ControladorTrazas([[0.0] * len(sq.Q_ACCIONES) for _ in range(sq.Q_N_ESTADOS)], rng)
    c.explorar = True
    for k in range(EPISODIOS):
        avance = k / EPISODIOS
        c.alfa = ALFA + (ALFA_FINAL - ALFA) * avance
        c.epsilon = 0.3 * 0.16 ** avance  # 0.3 -> 0.05
        sq.correr(c, planta_al_azar(rng), sq.EPISODIO_S, 15.0)
    return evaluar(c.Q, 5000), semilla, c.Q


def main():
    with Pool() as p:
        res = sorted(p.map(entrenar, range(1, SEMILLAS + 1), chunksize=1))
    print("validacion por semilla:", " ".join(f"{r[0]:.2f}" for r in res))
    val, semilla, Q = res[0]
    prueba = evaluar(Q, 9000, 30)
    print(f"semilla {semilla}: validacion {val:.2f} cm, prueba {prueba:.2f} cm")
    with open(SALIDA, "w") as f:
        f.write("// Generado por scripts/preentrenar_q.py: no editar a mano.\n"
                f"// {EPISODIOS} episodios simulados, semilla {semilla}; error simulado en prueba {prueba:.2f} cm\n"
                "#pragma once\n\n"
                f"const float TABLA_Q_PREENTRENADA[{len(Q)}][{len(Q[0])}] = {{\n")
        f.writelines("  {" + ", ".join(f"{x:.4f}f" for x in fila) + "},\n" for fila in Q)
        f.write("};\n")
    print("Guardado", SALIDA)


if __name__ == "__main__":
    main()
