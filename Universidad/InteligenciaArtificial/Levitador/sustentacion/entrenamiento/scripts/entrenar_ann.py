#!/usr/bin/env python3
"""
Entrena una red neuronal que imita al control difuso del levitador, con los
datos reales de scripts/leer_error.py, y genera include/red_neuronal.h para el
ESP32. Es la red del coche de aprendemachinelearning.com (entradas en [-1, 1],
neurona de bias, capas tanh, entrenamiento por retropropagacion) con otras
entradas y salidas:

    entradas: error (cm) y de/dt (cm/s)     salida: correccion de PWM

La correccion no esta en el CSV: PWM = equilibrio + correccion, y el equilibrio
se recalcula con la misma accion integral de pasoControl() en src/main.cpp.

Uso (desde la raiz del proyecto):
    .venv/bin/python scripts/entrenar_ann.py
    .venv/bin/python scripts/entrenar_ann.py --metodos centroide --ocultas 6  # otra red
"""

import argparse
import csv
import re

import numpy as np

# MODIFICACIÓN: activación de la capa oculta (--activacion tanh | relu | sigmoide)
ACTIVACION = "tanh"


def activar(z):  # función de activación de la capa oculta
    if ACTIVACION == "relu":
        return np.maximum(0, z)  # ReLU: 0 si es negativo, igual si es positivo
    if ACTIVACION == "sigmoide":
        return 1 / (1 + np.exp(-z))  # sigmoide: de 0 a 1
    return np.tanh(z)  # tanh: de -1 a 1 (la original)


def derivada_activacion(h):  # derivada, escrita con la salida h de la neurona
    if ACTIVACION == "relu":
        return (h > 0) * 1.0
    if ACTIVACION == "sigmoide":
        return h * (1 - h)
    return 1 - h * h


ACTIVACION_C = {"tanh": "tanhf(z)", "relu": "fmaxf(0.0f, (z))", "sigmoide": "(1.0f / (1.0f + expf(-(z))))"}  # la misma en C para el ESP32

# Constantes de src/main.cpp
PWM_EQUILIBRIO_INICIAL = 152.0
KI_EQUILIBRIO = 0.4
EQUILIBRIO_MIN, EQUILIBRIO_MAX = 130.0, 185.0

# Escalas a [-1, 1]: cubren lo medido (|e| <= 16 cm, |de/dt| <= 45 cm/s)
ESC_ERROR, ESC_DERIVADA, ESC_SALIDA = 20.0, 50.0, 45.0
CELDA_ERROR, CELDA_DERIVADA = 2.0, 5.0  # cm, cm/s


def leer_corrida(ruta, metodos, altura_max=None):  # arma los ejemplos (entrada -> respuesta correcta)
    """Devuelve X = [error, de/dt] sin escalar e y = correccion de PWM."""
    with open(ruta) as f:  # abre el CSV de una prueba real del difuso
        filas = list(csv.DictReader(f))  # una fila por ciclo de 60 ms
    X, y = [], []  # entradas y respuestas
    for metodo in metodos:  # centroide y centro de sumas
        eq, t_prev = PWM_EQUILIBRIO_INICIAL, None  # el equilibrio empieza en 152, como en el ESP32
        for r in (r for r in filas if r["metodo"] == metodo):  # recorre los ciclos de ese método
            t, e = float(r["t_s"]), float(r["error_cm"])  # tiempo y error medidos
            if t_prev is not None:  # desde el segundo ciclo
                eq = min(EQUILIBRIO_MAX, max(EQUILIBRIO_MIN, eq - KI_EQUILIBRIO * e * (t - t_prev)))  # repite la integral del firmware para saber el equilibrio
            t_prev = t  # recuerda el tiempo
            if altura_max is not None and float(r["altura_cm"]) > altura_max:  # MODIFICACIÓN: solo datos de la zona baja del tubo
                continue
            X.append([e, float(r["derror_cms"])])  # entrada: error y velocidad
            y.append(float(r["pwm"]) + 0.5 - eq)  # +0.5: el firmware trunca a entero
    if not X:
        raise SystemExit(f"Sin filas de {metodos} en {ruta}")
    return np.array(X), np.array(y)  # ejemplos listos


def escalar(X):
    return np.clip(X / [ESC_ERROR, ESC_DERIVADA], -1, 1)  # divide por las escalas y recorta a [-1, 1]


def probabilidades(X):
    """Igual peso a cada zona (error, de/dt): el despegue son pocas muestras frente
    al regimen permanente, y sin esto la red no aprende a frenar la subida."""
    zonas = np.floor(X / [CELDA_ERROR, CELDA_DERIVADA]).astype(int)  # a qué celda de 2 cm x 5 cm/s pertenece cada ejemplo
    _, inv, cuenta = np.unique(zonas, axis=0, return_inverse=True, return_counts=True)  # cuántos ejemplos hay en cada celda
    p = 1.0 / cuenta[inv.ravel()]  # celda con pocos ejemplos = más probabilidad de salir
    return p / p.sum()  # las probabilidades suman 1


class NeuralNetwork:
    """Red 2 -> ocultas -> 1 con tanh y bias como entrada constante 1."""

    def __init__(self, ocultas, rng):
        self.w1 = rng.uniform(-1, 1, (3, ocultas))  # pesos iniciales al azar: entradas -> ocultas
        self.w2 = rng.uniform(-1, 1, ocultas + 1)  # pesos iniciales al azar: ocultas -> salida

    def predict(self, X):
        h = activar(np.c_[np.ones(len(X)), X] @ self.w1)  # salida de la capa oculta
        return np.tanh(np.c_[h, np.ones(len(X))] @ self.w2)  # salida de la red

    def fit(self, X, y, p, learning_rate, epochs, rng):
        # como en el articulo, cada "epoca" es una muestra al azar
        Xb = np.c_[np.ones(len(X)), X]  # agrega la entrada de bias (1)
        for paso, i in enumerate(rng.choice(len(X), size=epochs, p=p), 1):  # toma un ejemplo al azar, según su probabilidad
            h = activar(Xb[i] @ self.w1)  # hacia adelante: capa oculta
            hb = np.append(h, 1.0)  # agrega el bias de la salida
            o = np.tanh(hb @ self.w2)  # hacia adelante: predicción
            d_o = (o - y[i]) * (1 - o * o)  # error de la salida por la derivada de tanh
            d_h = d_o * self.w2[:-1] * derivada_activacion(h)  # RETROPROPAGACIÓN: reparte el error entre las ocultas
            self.w2 -= learning_rate * d_o * hb  # corrige los pesos de salida en contra del error
            self.w1 -= learning_rate * np.outer(Xb[i], d_h)  # corrige los pesos de entrada
            if paso % max(1, epochs // 6) == 0:  # MODIFICACIÓN: muestra la convergencia 6 veces durante el entrenamiento
                print(f"  paso {paso:>7}: RMSE {np.sqrt(np.mean((self.predict(X) - y) ** 2)) * ESC_SALIDA:.2f} PWM")


def rmse(red, X, y):
    return float(np.sqrt(np.mean((red.predict(escalar(X)) * ESC_SALIDA - y) ** 2)))  # error típico entre la red y el difuso, en PWM


def lista_c(valores):
    return "{" + ", ".join(f"{v:.8f}f" for v in valores) + "}"


def generar_header(red, ruta, origen):
    ocultas = red.w1.shape[1]
    filas = ",\n  ".join(lista_c(f) for f in red.w1)
    texto = f"""// Generado por scripts/entrenar_ann.py ({origen}). No editar a mano.
#pragma once
#include <math.h>
#define ACTIVAR(z) {ACTIVACION_C[ACTIVACION]}  // activacion de la capa oculta: {ACTIVACION}

const int ANN_OCULTAS = {ocultas};
const float ANN_ESC_ERROR = {ESC_ERROR:.1f}f;
const float ANN_ESC_DERIVADA = {ESC_DERIVADA:.1f}f;
const float ANN_ESC_SALIDA = {ESC_SALIDA:.1f}f;
// Filas: bias, error, derivada. Columnas: neuronas ocultas.
const float ANN_PESOS_OCULTA[3][ANN_OCULTAS] = {{
  {filas}
}};
// Una por neurona oculta y la ultima es el bias.
const float ANN_PESOS_SALIDA[ANN_OCULTAS + 1] = {lista_c(red.w2)};

// Correccion de PWM para error (cm) y derivada del error (cm/s).
inline float redNeuronal(float error, float derivada) {{
  const float entrada[3] = {{
    1.0f,
    fmaxf(-1.0f, fminf(1.0f, error / ANN_ESC_ERROR)),
    fmaxf(-1.0f, fminf(1.0f, derivada / ANN_ESC_DERIVADA)),
  }};
  float salida = ANN_PESOS_SALIDA[ANN_OCULTAS];
  for (int i = 0; i < ANN_OCULTAS; i++) {{
    float suma = 0;
    for (int j = 0; j < 3; j++) suma += entrada[j] * ANN_PESOS_OCULTA[j][i];
    salida += ACTIVAR(suma) * ANN_PESOS_SALIDA[i];
  }}
  return tanhf(salida) * ANN_ESC_SALIDA;
}}
"""
    with open(ruta, "w") as f:
        f.write(texto)


def verificar_header(red, ruta):
    """El header debe reproducir la red entrenada (redondeo de float aparte)."""
    with open(ruta) as f:
        n = [float(x) for x in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?(?=f[,}\s])", f.read().split("ANN_PESOS_OCULTA")[1])]
    pesos = np.r_[red.w1.ravel(), red.w2]
    assert len(n) >= len(pesos) and np.allclose(n[:len(pesos)], pesos, rtol=0, atol=1e-7), "header != red"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--train", default="Datos/error_tiempo_corrida3.csv", help="Corrida de entrenamiento")
    p.add_argument("--test", default="Datos/error_tiempo.csv", help="Corrida que la red no ve")
    # centro_sumas solo llega a e = +7 cm: sin centroide la red da correcciones de signo
    # contrario con la pelota muy por encima del setpoint
    p.add_argument("--metodos", default="centroide,centro_sumas", help="Metodos fuzzy a imitar, separados por coma")
    p.add_argument("--altura-max", type=float, default=None, help="MODIFICACIÓN: entrena solo con alturas por debajo de este valor (cm)")
    p.add_argument("--activacion", choices=["tanh", "relu", "sigmoide"], default="tanh", help="MODIFICACIÓN: activación de la capa oculta")
    p.add_argument("--ocultas", type=int, default=10)
    p.add_argument("--epochs", type=int, default=600000)
    p.add_argument("--learning-rate", type=float, default=0.03)
    p.add_argument("--seed", type=int, default=2)
    p.add_argument("--out", default="include/red_neuronal.h")
    args = p.parse_args()
    global ACTIVACION
    ACTIVACION = args.activacion  # MODIFICACIÓN: elige la activación

    metodos = args.metodos.split(",")  # qué defuzzificaciones se copian
    Xtr, ytr = leer_corrida(args.train, metodos, args.altura_max)  # datos para aprender (filtrados si se pide)
    print(f"Ejemplos de entrenamiento: {len(Xtr)} | error visto de {Xtr[:, 0].min():.1f} a {Xtr[:, 0].max():.1f} cm")
    Xte, yte = leer_corrida(args.test, metodos)  # datos de otra prueba, para evaluar

    rng = np.random.default_rng(args.seed)  # semilla fija: siempre da el mismo resultado
    red = NeuralNetwork(args.ocultas, rng)  # crea la red
    red.fit(escalar(Xtr), ytr / ESC_SALIDA, probabilidades(Xtr), args.learning_rate, args.epochs, rng)  # la entrena

    print(f"RMSE correccion PWM: train {rmse(red, Xtr, ytr):.2f} | test {rmse(red, Xte, yte):.2f}")
    generar_header(red, args.out, f"{args.metodos}, {args.ocultas} ocultas")  # escribe red_neuronal.h
    verificar_header(red, args.out)  # comprueba que los pesos se escribieron bien
    print(f"Pesos guardados en {args.out}")


if __name__ == "__main__":
    main()
