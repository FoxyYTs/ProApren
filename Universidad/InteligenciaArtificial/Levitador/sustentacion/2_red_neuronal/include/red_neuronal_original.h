// Generado por scripts/entrenar_ann.py (centroide,centro_sumas, 10 ocultas). No editar a mano.
#pragma once
#include <math.h>

const int ANN_OCULTAS = 10;  // neuronas de la capa oculta
const float ANN_ESC_ERROR = 20.0f;  // divide el error: 20 cm pasa a ser 1
const float ANN_ESC_DERIVADA = 50.0f;  // divide la velocidad: 50 cm/s pasa a ser 1
const float ANN_ESC_SALIDA = 45.0f;  // multiplica la salida: la corrección va de -45 a +45
// Filas: bias, error, derivada. Columnas: neuronas ocultas.
const float ANN_PESOS_OCULTA[3][ANN_OCULTAS] = {  // pesos de cada entrada hacia cada neurona oculta (30 números)
  {-0.06740070f, -0.66767796f, 0.46417629f, -0.75257931f, 0.04159107f, 0.69281426f, -0.06477908f, -0.34670190f, 1.32456847f, 0.20762134f},
  {0.37802524f, -3.02310088f, -1.21241333f, 0.87242689f, 0.01838637f, 0.02074295f, 0.78246870f, 0.39559944f, 0.15255129f, -0.45061031f},
  {-0.21154985f, 3.17027629f, 0.90725628f, 1.93694835f, -0.73767597f, 3.80774923f, 0.66457667f, 0.96660714f, -6.18441604f, -1.06038323f}
};
// Una por neurona oculta y la ultima es el bias.
const float ANN_PESOS_SALIDA[ANN_OCULTAS + 1] = {-0.19286136f, 0.91644680f, 0.86049575f, 1.26502202f, -0.06266013f, -1.09068209f, -0.03838289f, 0.36049075f, 1.32934421f, -0.26360884f, 0.64371302f};  // pesos de las ocultas hacia la salida (10 + bias)

// Correccion de PWM para error (cm) y derivada del error (cm/s).
inline float redNeuronal(float error, float derivada) {  // PROPAGACIÓN HACIA ADELANTE
  const float entrada[3] = {  // las 3 entradas de la red
    1.0f,  // bias: entrada fija en 1 que permite desplazar la salida
    fmaxf(-1.0f, fminf(1.0f, error / ANN_ESC_ERROR)),  // error escalado y recortado a [-1, 1]
    fmaxf(-1.0f, fminf(1.0f, derivada / ANN_ESC_DERIVADA)),  // velocidad escalada y recortada a [-1, 1]
  };
  float salida = ANN_PESOS_SALIDA[ANN_OCULTAS];  // empieza con el bias de la salida
  for (int i = 0; i < ANN_OCULTAS; i++) {  // recorre las 10 neuronas ocultas
    float suma = 0;  // entrada total de esta neurona
    for (int j = 0; j < 3; j++) suma += entrada[j] * ANN_PESOS_OCULTA[j][i];  // suma entrada x peso
    salida += tanhf(suma) * ANN_PESOS_SALIDA[i];  // activa con tanh y la suma con su peso
  }
  return tanhf(salida) * ANN_ESC_SALIDA;  // tanh final (de -1 a 1) llevada a PWM
}
