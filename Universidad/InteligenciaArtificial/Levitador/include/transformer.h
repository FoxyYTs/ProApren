// Generado por scripts/entrenar_transformer.py. No editar a mano.
// Transformer de una cabeza sobre los ultimos 3 pasos [error, de/dt, correccion_anterior].
#pragma once
#include <math.h>

const float TR_MEDIA[3] = {0.24234936f, 0.11642714f, 0.34801324f};
const float TR_DESV[3] = {3.21426903f, 3.54582759f, 7.38716040f};
const float TR_Y_MEDIA = 0.31318975f, TR_Y_DESV = 7.30495212f;
const float TR_WQ[3][3] = {{-0.18346362f, -1.27929807f, 0.46686483f}, {-1.30748978f, 0.28134097f, 0.44661150f}, {0.68270064f, 1.16424525f, 1.53833218f}};
const float TR_WK[3][3] = {{0.19598524f, -1.57115167f, 0.07482219f}, {-0.74808266f, 0.93102153f, 1.82419396f}, {1.86884213f, 1.08636602f, 1.11037764f}};
const float TR_WV[3][3] = {{0.65094652f, 0.05500827f, 0.53128184f}, {0.11649475f, 0.73613386f, -0.04879300f}, {0.12906637f, -0.29569111f, -0.48453795f}};
const float TR_P[3][3] = {{-3.90338389f, -2.04517152f, 2.02298430f}, {-0.92108840f, -0.51842724f, 2.77656999f}, {1.85104112f, 1.16501136f, 0.51377689f}};
const float TR_WO[3] = {-0.19695075f, -0.49131094f, -0.36927703f};
const float TR_B = 0.56455557f;

// hist[0] = paso mas viejo, hist[2] = paso actual. Devuelve la correccion de PWM.
inline float transformerCorreccion(const float hist[3][3]) {
  float x[3][3], q[3][3], k[3][3], v[3][3];
  for (int t = 0; t < 3; t++)
    for (int j = 0; j < 3; j++) x[t][j] = (hist[t][j] - TR_MEDIA[j]) / TR_DESV[j] + TR_P[t][j];
  for (int t = 0; t < 3; t++)
    for (int j = 0; j < 3; j++) {
      q[t][j] = k[t][j] = v[t][j] = 0;
      for (int i = 0; i < 3; i++) {
        q[t][j] += x[t][i] * TR_WQ[i][j];
        k[t][j] += x[t][i] * TR_WK[i][j];
        v[t][j] += x[t][i] * TR_WV[i][j];
      }
    }
  // solo hace falta la fila de atencion del ultimo paso
  float s[3], smax = -1e30f, suma = 0;
  for (int t = 0; t < 3; t++) {
    s[t] = (q[2][0] * k[t][0] + q[2][1] * k[t][1] + q[2][2] * k[t][2]) / sqrtf(3.0f);
    smax = fmaxf(smax, s[t]);
  }
  for (int t = 0; t < 3; t++) { s[t] = expf(s[t] - smax); suma += s[t]; }
  float salida = TR_B;
  for (int j = 0; j < 3; j++) {
    float z = 0;
    for (int t = 0; t < 3; t++) z += s[t] / suma * v[t][j];
    salida += z * TR_WO[j];
  }
  return fmaxf(-45.0f, fminf(45.0f, salida * TR_Y_DESV + TR_Y_MEDIA));
}
