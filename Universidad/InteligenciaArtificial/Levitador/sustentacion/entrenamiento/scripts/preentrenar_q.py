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

ALFA, ALFA_FINAL, GAMMA, LAMBDA = 0.1, 0.02, 0.95, 0.8  # tasa de aprendizaje inicial y final, descuento y trazas
EPISODIOS, SEMILLAS = 1000, 24  # episodios por tabla y cuántas tablas se entrenan
SALIDA = "include/tabla_q.h"  # archivo que usa el ESP32


class ControladorTrazas(sq.Controlador):  # Q-learning con trazas de elegibilidad
    def __init__(self, Q, rng, alfa=ALFA):
        self.alfa, self.aprender, self.trazas = alfa, True, {}  # trazas = acciones recientes que comparten la recompensa
        super().__init__("q_learning", Q, rng)

    def reiniciar(self):
        super().reiniciar()
        self.trazas = {}  # cada episodio empieza sin trazas

    def q_learning(self, e, de, setpoint):
        h = e + setpoint  # altura de la pelota
        if h < sq.Q_ALTURA_FONDO or h > sq.Q_ALTURA_TOPE:  # pegada al fondo o al tope
            self.s_prev, self.trazas = -1, {}  # no aprende de ese paso
            return sq.Q_ACCIONES[-1] if h < sq.Q_ALTURA_FONDO else sq.Q_ACCIONES[0]  # fondo: +35; tope: -35
        Q, s = self.Q, sq.estado_q(e, de)  # tabla y estado actual
        if self.s_prev >= 0 and self.aprender:  # si hubo un paso anterior
            delta = -abs(e) - 0.02 * abs(de) + GAMMA * max(Q[s]) - Q[self.s_prev][self.a_prev]  # sorpresa: recompensa + gamma * mejor futuro - lo que esperaba
            self.trazas = {k: v * GAMMA * LAMBDA for k, v in self.trazas.items()  # las trazas viejas se van apagando (gamma * lambda)
                           if k[0] != self.s_prev and v * GAMMA * LAMBDA > 0.01}
            self.trazas[(self.s_prev, self.a_prev)] = 1.0  # la última acción tiene traza 1
            for (i, j), v in self.trazas.items():  # recorre las acciones recientes
                Q[i][j] += self.alfa * delta * v  # cada una aprende según su traza
        if self.explorar and self.rng.random() < self.epsilon:  # epsilon-greedy
            a = self.rng.randrange(len(sq.Q_ACCIONES))  # acción al azar
        else:
            a = Q[s].index(max(Q[s]))  # mejor acción
        self.s_prev, self.a_prev = s, a  # recuerda el paso
        return sq.Q_ACCIONES[a]  # corrección de PWM


def planta_al_azar(rng):  # un levitador simulado distinto cada vez
    sq.TAU_VENTILADOR = rng.uniform(0.2, 0.5)  # retardo del ventilador (s)
    sq.TAU_PELOTA = rng.uniform(0.15, 0.4)  # retardo de la pelota (s)
    sq.K_VEL = rng.uniform(0.4, 0.8)  # cm/s que gana por cada punto de PWM
    return sq.Planta(rng, rng.uniform(135, 155))  # equilibrio entre 135 y 155


def evaluar(Q, semilla, n=10):  # prueba una tabla sin explorar ni aprender
    """Error medio en n plantas, con la tabla congelada y sin explorar."""
    rng = random.Random(semilla)
    c = ControladorTrazas([f[:] for f in Q], rng)
    c.aprender = False  # tabla congelada
    total = 0.0
    for _ in range(n):  # n levitadores distintos
        filas = sq.correr(c, planta_al_azar(rng), 120, 15.0)  # prueba de 120 s
        total += sum(abs(f[1]) for f in filas) / len(filas)  # acumula el error promedio
    return total / n


def entrenar(semilla):  # entrena una tabla completa
    rng = random.Random(semilla)  # semilla de esta tabla
    c = ControladorTrazas([[0.0] * len(sq.Q_ACCIONES) for _ in range(sq.Q_N_ESTADOS)], rng)  # tabla en ceros
    c.explorar = True  # permite acciones al azar
    for k in range(EPISODIOS):  # 1000 episodios
        avance = k / EPISODIOS  # de 0 a 1
        c.alfa = ALFA + (ALFA_FINAL - ALFA) * avance  # la tasa baja de 0,1 a 0,02
        c.epsilon = 0.3 * 0.16 ** avance  # 0.3 -> 0.05
        sq.correr(c, planta_al_azar(rng), sq.EPISODIO_S, 15.0)  # un episodio de 20 s
    return evaluar(c.Q, 5000), semilla, c.Q  # nota de la tabla, semilla y tabla


def main():
    with Pool() as p:  # usa todos los núcleos del PC
        res = sorted(p.map(entrenar, range(1, SEMILLAS + 1), chunksize=1))  # ordena de mejor a peor
    print("validacion por semilla:", " ".join(f"{r[0]:.2f}" for r in res))
    val, semilla, Q = res[0]  # se queda con la mejor
    prueba = evaluar(Q, 9000, 30)  # la evalúa en otros levitadores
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
