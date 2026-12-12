// Generado por scripts/entrenar_lr.py (centroide,centro_sumas). No editar a mano.
#pragma once
#include <math.h>

// Correccion de PWM para error (cm) y derivada del error (cm/s).
inline float regresionLineal(float error, float derivada) {
  float e = fmaxf(-1.0f, fminf(1.0f, error / 20.0f));
  float d = fmaxf(-1.0f, fminf(1.0f, derivada / 50.0f));
  float salida = 2.11725789f + -36.04105776f * e + -42.72319886f * d;
  return fmaxf(-45.0f, fminf(45.0f, salida));
}
