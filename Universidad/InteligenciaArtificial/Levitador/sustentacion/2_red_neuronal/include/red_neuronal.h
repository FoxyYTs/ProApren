// Generado por scripts/entrenar_ann.py (centroide,centro_sumas, 10 ocultas). No editar a mano.
#pragma once
#include <math.h>

const int ANN_OCULTAS = 10;
const float ANN_ESC_ERROR = 20.0f;
const float ANN_ESC_DERIVADA = 50.0f;
const float ANN_ESC_SALIDA = 45.0f;
// Filas: bias, error, derivada. Columnas: neuronas ocultas.
const float ANN_PESOS_OCULTA[3][ANN_OCULTAS] = {
  {-0.37206589f, 0.12804019f, 0.00287639f, -0.15592709f, 0.29120217f, -0.55619302f, 0.35484891f, -0.25805884f, 1.15989908f, 0.27932065f},
  {-0.59622607f, -0.16750064f, 0.20865044f, 0.16984532f, 0.94852294f, -0.10602314f, 0.65282371f, -0.03393825f, -0.35282574f, -0.29355066f},
  {-0.38745106f, -1.28377642f, 1.07671812f, 1.07324271f, -0.92129608f, 2.07430794f, 0.63393953f, 0.94846498f, -8.81208202f, -1.82317321f}
};
// Una por neurona oculta y la ultima es el bias.
const float ANN_PESOS_SALIDA[ANN_OCULTAS + 1] = {-0.26257014f, -0.80528490f, 0.67800285f, 0.77674995f, -0.60935910f, 1.30456796f, 0.43315514f, 0.64492043f, 2.11279110f, -1.15919866f, 0.78882794f};

// Correccion de PWM para error (cm) y derivada del error (cm/s).
inline float redNeuronal(float error, float derivada) {
  const float entrada[3] = {
    1.0f,
    fmaxf(-1.0f, fminf(1.0f, error / ANN_ESC_ERROR)),
    fmaxf(-1.0f, fminf(1.0f, derivada / ANN_ESC_DERIVADA)),
  };
  float salida = ANN_PESOS_SALIDA[ANN_OCULTAS];
  for (int i = 0; i < ANN_OCULTAS; i++) {
    float suma = 0;
    for (int j = 0; j < 3; j++) suma += entrada[j] * ANN_PESOS_OCULTA[j][i];
    salida += tanhf(suma) * ANN_PESOS_SALIDA[i];
  }
  return tanhf(salida) * ANN_ESC_SALIDA;
}
