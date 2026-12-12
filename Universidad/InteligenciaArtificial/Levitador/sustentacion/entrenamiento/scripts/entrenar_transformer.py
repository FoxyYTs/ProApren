#!/usr/bin/env python3
"""
Entrena el transformer de la clase (atencion sobre los ultimos 3 pasos) para que
imite la correccion del control difuso, y genera include/transformer.h.

Arquitectura del profesor (d = 3, una cabeza, salida lineal del ultimo paso):
    X (3 pasos x [error, de/dt, correccion_anterior]) + P (posicion aprendida)
    Q = X Wq, K = X Wk, V = X Wv,  A = softmax(Q K^T / sqrt(3)),  Z = A V
    correccion = Z[ultimo] Wo + b
Arreglos sobre el ejemplo de clase (ver vault, IA-Clase-Transformers):
  - ventanas deslizantes de corridas reales del difuso, no 1 secuencia inventada
  - entradas y salida normalizadas (media / desviacion), constantes en el .h
  - predice la correccion (PWM - equilibrio), no el PWM absoluto: conserva la integral
  - codificacion posicional aprendida P (3x3)
  - mismos datos y muestreo balanceado que la red (entrenar_ann.py), validacion aparte
  - Adam en mini-lotes en vez de descenso simple con lr 1e-5 (con eso no aprende)

Uso (desde la raiz del proyecto):
    .venv/bin/python scripts/entrenar_transformer.py
"""

import argparse
import csv
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from entrenar_ann import (EQUILIBRIO_MAX, EQUILIBRIO_MIN, KI_EQUILIBRIO,  # noqa: E402
                          PWM_EQUILIBRIO_INICIAL, probabilidades)

PASOS = 3  # cuántos pasos de historia mira
NOMBRES = ("Wq", "Wk", "Wv", "P", "Wo", "b")


def leer_ventanas(ruta, metodos):  # arma ejemplos de 3 pasos seguidos
    """X: (N, 3, 3) con filas [e, de/dt, correccion_anterior]; y: correccion actual."""
    with open(ruta) as f:
        filas = list(csv.DictReader(f))
    X, y = [], []
    for metodo in metodos:  # centroide y centro de sumas
        eq, t_prev, serie = PWM_EQUILIBRIO_INICIAL, None, []  # equilibrio inicial y serie vacía
        for r in (r for r in filas if r["metodo"] == metodo):
            t, e = float(r["t_s"]), float(r["error_cm"])
            if t_prev is not None:  # misma integral que pasoControl()
                eq = min(EQUILIBRIO_MAX, max(EQUILIBRIO_MIN, eq - KI_EQUILIBRIO * e * (t - t_prev)))  # recalcula el equilibrio como en el ESP32
            t_prev = t
            serie.append((e, float(r["derror_cms"]), float(r["pwm"]) + 0.5 - eq))  # error, velocidad y corrección (PWM - equilibrio)
        s = np.array(serie)  # serie como matriz
        filas_in = np.c_[s[1:, :2], s[:-1, 2]]  # [e_k, de_k, corr_{k-1}]
        for k in range(PASOS - 1, len(filas_in)):  # ventana deslizante
            X.append(filas_in[k - PASOS + 1:k + 1])  # 3 pasos seguidos
            y.append(s[k + 1, 2])  # la corrección que dio el difuso en el último
    if not X:
        raise SystemExit(f"Sin filas de {metodos} en {ruta}")
    return np.array(X), np.array(y)


def forward(p, X):  # HACIA ADELANTE: la misma cuenta que transformer.h
    Xp = X + p["P"]  # suma la posición
    Q, K, V = Xp @ p["Wq"], Xp @ p["Wk"], Xp @ p["Wv"]  # consulta, clave y valor
    S = Q @ K.transpose(0, 2, 1) / np.sqrt(3)  # puntajes de atención, divididos entre raíz de 3
    A = np.exp(S - S.max(-1, keepdims=True))  # softmax: exponencial...
    A /= A.sum(-1, keepdims=True)  # ...y cada fila suma 1
    Z = A @ V  # mezcla los valores según la atención
    pred = Z[:, -1] @ p["Wo"] + p["b"]  # salida lineal, solo del último paso
    return pred, (Xp, Q, K, V, A, Z)  # predicción y cuentas intermedias


def gradientes(p, X, y):
    """MSE y sus derivadas, retropropagando a mano por la atencion (como en clase)."""
    pred, (Xp, Q, K, V, A, Z) = forward(p, X)  # hacia adelante
    n = len(X)  # ejemplos del lote
    dpred = 2 * (pred - y) / n  # derivada del error cuadrático medio
    g = {"Wo": Z[:, -1].T @ dpred, "b": dpred.sum()}  # gradiente de la capa de salida
    dZ = np.zeros_like(Z)  # solo el último paso influye
    dZ[:, -1] = dpred[:, None] * p["Wo"]  # gradiente que llega a Z
    dA = dZ @ V.transpose(0, 2, 1)  # gradiente de la atención
    dV = A.transpose(0, 2, 1) @ dZ  # gradiente de los valores
    dS = A * (dA - (dA * A).sum(-1, keepdims=True)) / np.sqrt(3)  # derivada del softmax
    dQ, dK = dS @ K, dS.transpose(0, 2, 1) @ Q  # gradiente de consultas y claves
    XpT = Xp.transpose(0, 2, 1)  # entrada traspuesta
    g["Wq"], g["Wk"], g["Wv"] = (XpT @ dQ).sum(0), (XpT @ dK).sum(0), (XpT @ dV).sum(0)  # gradiente de las tres matrices
    g["P"] = (dQ @ p["Wq"].T + dK @ p["Wk"].T + dV @ p["Wv"].T).sum(0)  # gradiente de la posición
    return float(np.mean((pred - y) ** 2)), g  # error y gradientes


def chequear_gradiente(rng):
    p = {k: rng.normal(0, 0.5, s) for k, s in zip(NOMBRES, [(3, 3)] * 4 + [(3,), ()])}
    X, y = rng.normal(size=(5, 3, 3)), rng.normal(size=5)
    _, g = gradientes(p, X, y)
    for k in NOMBRES:
        num = np.zeros_like(np.asarray(p[k], dtype=float))
        for idx in np.ndindex(num.shape):
            for signo in (1, -1):
                q = {kk: np.array(v, dtype=float) for kk, v in p.items()}
                q[k][idx] += signo * 1e-6
                num[idx] += signo * gradientes(q, X, y)[0] / 2e-6
        assert np.allclose(num, g[k], atol=1e-5), (k, num, g[k])


def entrenar(X, y, prob, epocas, lote, lr, rng):  # ENTRENAMIENTO con Adam
    p = {k: rng.normal(0, 0.3, s) for k, s in zip(NOMBRES, [(3, 3)] * 3 + [(3, 3), (3,), ()])}  # pesos iniciales pequeños y al azar
    p["P"] *= 0.1  # la posición empieza casi en 0
    m = {k: np.zeros_like(np.asarray(v, dtype=float)) for k, v in p.items()}  # promedio de los gradientes
    v2 = {k: np.zeros_like(x) for k, x in m.items()}  # promedio de los gradientes al cuadrado
    for t in range(1, epocas + 1):  # repite las iteraciones
        i = rng.choice(len(X), size=lote, p=prob)  # lote de 64 ejemplos balanceados
        _, g = gradientes(p, X[i], y[i])  # calcula los gradientes
        for k in NOMBRES:  # Adam
            m[k] = 0.9 * m[k] + 0.1 * g[k]  # inercia: 90 % de lo anterior
            v2[k] = 0.999 * v2[k] + 0.001 * g[k] ** 2  # tamaño típico del gradiente
            p[k] = p[k] - lr * (m[k] / (1 - 0.9 ** t)) / (np.sqrt(v2[k] / (1 - 0.999 ** t)) + 1e-8)  # corrige cada peso con un paso adaptado
    return p  # pesos entrenados


class Transformer:
    """Modelo entrenado + normalizacion: correccion de PWM a partir de 3 filas sin escalar."""

    def __init__(self, p, media, desv, y_media, y_desv):
        self.p, self.media, self.desv, self.y_media, self.y_desv = p, media, desv, y_media, y_desv

    def predecir(self, X):
        pred = forward(self.p, (np.asarray(X) - self.media) / self.desv)[0]
        return np.clip(pred * self.y_desv + self.y_media, -45, 45)


def c_mat(m):
    return "{" + ", ".join("{" + ", ".join(f"{x:.8f}f" for x in fila) + "}" for fila in m) + "}"


def c_vec(v):
    return "{" + ", ".join(f"{x:.8f}f" for x in v) + "}"


def generar_header(tr, ruta):
    p = tr.p
    texto = f"""// Generado por scripts/entrenar_transformer.py. No editar a mano.
// Transformer de una cabeza sobre los ultimos 3 pasos [error, de/dt, correccion_anterior].
#pragma once
#include <math.h>

const float TR_MEDIA[3] = {c_vec(tr.media)};
const float TR_DESV[3] = {c_vec(tr.desv)};
const float TR_Y_MEDIA = {tr.y_media:.8f}f, TR_Y_DESV = {tr.y_desv:.8f}f;
const float TR_WQ[3][3] = {c_mat(p["Wq"])};
const float TR_WK[3][3] = {c_mat(p["Wk"])};
const float TR_WV[3][3] = {c_mat(p["Wv"])};
const float TR_P[3][3] = {c_mat(p["P"])};
const float TR_WO[3] = {c_vec(p["Wo"])};
const float TR_B = {float(p["b"]):.8f}f;

// hist[0] = paso mas viejo, hist[2] = paso actual. Devuelve la correccion de PWM.
inline float transformerCorreccion(const float hist[3][3]) {{
  float x[3][3], q[3][3], k[3][3], v[3][3];
  for (int t = 0; t < 3; t++)
    for (int j = 0; j < 3; j++) x[t][j] = (hist[t][j] - TR_MEDIA[j]) / TR_DESV[j] + TR_P[t][j];
  for (int t = 0; t < 3; t++)
    for (int j = 0; j < 3; j++) {{
      q[t][j] = k[t][j] = v[t][j] = 0;
      for (int i = 0; i < 3; i++) {{
        q[t][j] += x[t][i] * TR_WQ[i][j];
        k[t][j] += x[t][i] * TR_WK[i][j];
        v[t][j] += x[t][i] * TR_WV[i][j];
      }}
    }}
  // solo hace falta la fila de atencion del ultimo paso
  float s[3], smax = -1e30f, suma = 0;
  for (int t = 0; t < 3; t++) {{
    s[t] = (q[2][0] * k[t][0] + q[2][1] * k[t][1] + q[2][2] * k[t][2]) / sqrtf(3.0f);
    smax = fmaxf(smax, s[t]);
  }}
  for (int t = 0; t < 3; t++) {{ s[t] = expf(s[t] - smax); suma += s[t]; }}
  float salida = TR_B;
  for (int j = 0; j < 3; j++) {{
    float z = 0;
    for (int t = 0; t < 3; t++) z += s[t] / suma * v[t][j];
    salida += z * TR_WO[j];
  }}
  return fmaxf(-45.0f, fminf(45.0f, salida * TR_Y_DESV + TR_Y_MEDIA));
}}
"""
    with open(ruta, "w") as f:
        f.write(texto)


def verificar_header(tr, ruta, X):
    """Compila el forward en C++ y comprueba que da lo mismo que Python."""
    with tempfile.TemporaryDirectory() as d:
        fuente = os.path.join(d, "t.cpp")
        with open(fuente, "w") as f:
            f.write(f'#include <cstdio>\n#include "{os.path.abspath(ruta)}"\n'
                    "int main(){float h[3][3];while(scanf(\"%f %f %f %f %f %f %f %f %f\",&h[0][0],&h[0][1],&h[0][2],"
                    "&h[1][0],&h[1][1],&h[1][2],&h[2][0],&h[2][1],&h[2][2])==9)printf(\"%.5f\\n\",transformerCorreccion(h));}\n")
        subprocess.run(["g++", "-O2", "-o", os.path.join(d, "t"), fuente], check=True)
        entrada = "\n".join(" ".join(f"{x:.6f}" for x in w.ravel()) for w in X)
        salida = subprocess.run([os.path.join(d, "t")], input=entrada, capture_output=True, text=True, check=True).stdout
    c = np.array([float(x) for x in salida.split()])
    assert np.allclose(c, tr.predecir(X), atol=1e-2), "header != transformer"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--train", default="Datos/error_tiempo_corrida3.csv")
    a.add_argument("--test", default="Datos/error_tiempo.csv")
    a.add_argument("--metodos", default="centroide,centro_sumas")
    a.add_argument("--epocas", type=int, default=20000)
    a.add_argument("--lote", type=int, default=64)
    a.add_argument("--lr", type=float, default=0.003)
    a.add_argument("--seed", type=int, default=2)
    a.add_argument("--out", default="include/transformer.h")
    args = a.parse_args()

    rng = np.random.default_rng(args.seed)
    chequear_gradiente(rng)
    metodos = args.metodos.split(",")
    Xtr, ytr = leer_ventanas(args.train, metodos)
    Xte, yte = leer_ventanas(args.test, metodos)

    media, desv = Xtr.reshape(-1, 3).mean(0), Xtr.reshape(-1, 3).std(0)  # para normalizar las entradas
    y_media, y_desv = ytr.mean(), ytr.std()  # para normalizar la salida
    prob = probabilidades(Xtr[:, -1, :2])  # mismo balance por zonas que la red
    p = entrenar((Xtr - media) / desv, (ytr - y_media) / y_desv, prob, args.epocas, args.lote, args.lr, rng)  # entrena con los datos normalizados
    tr = Transformer(p, media, desv, y_media, y_desv)  # modelo listo

    rmse = lambda X, y: float(np.sqrt(np.mean((tr.predecir(X) - y) ** 2)))
    print(f"Ventanas: train {len(Xtr)} | test {len(Xte)}")
    print(f"RMSE correccion PWM: train {rmse(Xtr, ytr):.2f} | test {rmse(Xte, yte):.2f}")
    A = forward(p, (Xte - media) / desv)[1][4][:, -1].mean(0)
    print(f"Atencion media del ultimo paso sobre [t-2, t-1, t]: {np.round(A, 3)}")
    generar_header(tr, args.out)  # escribe transformer.h
    verificar_header(tr, args.out, Xte[:200])
    print(f"Pesos guardados en {args.out} (forward C++ verificado)")


if __name__ == "__main__":
    main()
