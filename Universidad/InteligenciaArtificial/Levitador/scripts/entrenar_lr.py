#!/usr/bin/env python3
"""
Ajusta una regresion lineal que imita al control difuso del levitador y genera
include/regresion_lineal.h. Usa los mismos datos, entradas y balance de zonas
que scripts/entrenar_ann.py, para comparar los dos en igualdad de condiciones:

    correccion de PWM = b + a1 * error + a2 * de/dt

Uso (desde la raiz del proyecto):
    .venv/bin/python scripts/entrenar_lr.py
"""

import argparse

import numpy as np

from entrenar_ann import ESC_SALIDA, escalar, leer_corrida, probabilidades


def predecir(coef, X):
    return np.clip(np.c_[np.ones(len(X)), escalar(X)] @ coef, -ESC_SALIDA, ESC_SALIDA)


def rmse(coef, X, y):
    return float(np.sqrt(np.mean((predecir(coef, X) - y) ** 2)))


def ajustar(X, y):
    """Minimos cuadrados ponderados con las probabilidades de cada zona."""
    raiz = np.sqrt(probabilidades(X))
    A = np.c_[np.ones(len(X)), escalar(X)]
    return np.linalg.lstsq(A * raiz[:, None], y * raiz, rcond=None)[0]


def generar_header(coef, ruta, origen):
    from entrenar_ann import ESC_DERIVADA, ESC_ERROR
    b, a1, a2 = coef
    texto = f"""// Generado por scripts/entrenar_lr.py ({origen}). No editar a mano.
#pragma once
#include <math.h>

// Correccion de PWM para error (cm) y derivada del error (cm/s).
inline float regresionLineal(float error, float derivada) {{
  float e = fmaxf(-1.0f, fminf(1.0f, error / {ESC_ERROR:.1f}f));
  float d = fmaxf(-1.0f, fminf(1.0f, derivada / {ESC_DERIVADA:.1f}f));
  float salida = {b:.8f}f + {a1:.8f}f * e + {a2:.8f}f * d;
  return fmaxf(-{ESC_SALIDA:.1f}f, fminf({ESC_SALIDA:.1f}f, salida));
}}
"""
    with open(ruta, "w") as f:
        f.write(texto)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--train", default="Datos/error_tiempo_corrida3.csv", help="Corrida de entrenamiento")
    p.add_argument("--test", default="Datos/error_tiempo.csv", help="Corrida que el modelo no ve")
    p.add_argument("--metodos", default="centroide,centro_sumas", help="Metodos fuzzy a imitar, separados por coma")
    p.add_argument("--out", default="include/regresion_lineal.h")
    args = p.parse_args()

    metodos = args.metodos.split(",")
    Xtr, ytr = leer_corrida(args.train, metodos)
    Xte, yte = leer_corrida(args.test, metodos)
    coef = ajustar(Xtr, ytr)

    # el difuso sube la potencia si la pelota esta abajo y frena si sube
    assert coef[1] < 0 and coef[2] < 0, f"signos invalidos: {coef}"
    print(f"Coeficientes (entradas escaladas): b={coef[0]:.2f} a_error={coef[1]:.2f} a_derivada={coef[2]:.2f}")
    print(f"RMSE correccion PWM: train {rmse(coef, Xtr, ytr):.2f} | test {rmse(coef, Xte, yte):.2f}")
    generar_header(coef, args.out, args.metodos)
    print(f"Coeficientes guardados en {args.out}")


if __name__ == "__main__":
    main()
