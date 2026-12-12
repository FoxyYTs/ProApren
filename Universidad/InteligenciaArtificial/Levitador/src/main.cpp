#include <Arduino.h>
#include <Preferences.h>
#include "red_neuronal.h"
#include "regresion_lineal.h"
#include "transformer.h"
#include "tabla_q.h"

// ============================================================
// Levitador neumatico — control difuso (3 defuzzificaciones) y red neuronal
// ------------------------------------------------------------
// Ventilador 12V via transistor 2N2222 (base R1=220Ω) en GPIO25 (PWM)
// Sensor ultrasonico HC-SR04: TRIGGER=GPIO4, ECHO=GPIO2
//
// Mismo controlador que src/history/logicadifusa.cpp (2 entradas, 9 reglas,
// accion integral sobre el PWM de equilibrio), pero con la inferencia
// Mamdani escrita a mano: eFLL solo defuzzifica por centroide.
//
// Entradas: error e = altura - setpoint (cm, positivo = pelota por encima)
//           derivada del error de/dt (cm/s); con setpoint fijo es la
//           velocidad de la pelota
// Salida:   correccion de PWM alrededor del equilibrio
//
// Metodos de defuzzificacion (comando 'm'):
//   0 = centroide           (centro de gravedad del conjunto agregado, max)
//   1 = media de maximos    (promedio de los puntos de pertenencia maxima)
//   2 = centro de sumas     (como el centroide, pero sumando los conjuntos
//                            recortados en vez de tomar el maximo)
//   3 = red neuronal        (imita al difuso, reemplaza solo la inferencia:
//                            misma medida, accion integral y prueba;
//                            pesos en include/red_neuronal.h, generados por
//                            scripts/entrenar_ann.py)
//   4 = regresion lineal    (igual que la red, include/regresion_lineal.h
//                            generado por scripts/entrenar_lr.py)
//   5 = Q-learning          (aprendizaje por refuerzo con tabla Q: aprende
//                            en el propio levitador, sin datos previos;
//                            ver la seccion Q-learning)
//   7 = Q-learning preentrenado (tabla fija de include/tabla_q.h, generada por
//                            scripts/preentrenar_q.py; aqui no aprende)
//
// Prueba de respuesta ('t<seg>'): apaga el ventilador, deja caer la pelota,
// arranca el control desde el fondo y emite entre INICIO_PRUEBA y
// FIN_PRUEBA una fila CSV por ciclo: t_s,error_cm,derror_cms,altura_cm,pwm
// (la captura y la grafica las hace scripts/leer_error.py).
//
// Comandos por serial:
//   'm0' ... 'm7' -> metodo de control (m6 = mixto: transformer + ajuste Q)
//   'e20'  -> entrena 20 episodios la tabla del metodo activo (m6 -> mixto, si no Q-learning)
//   'q'    -> imprime la tabla Q del metodo activo (CSV)
//   'r'    -> borra la tabla Q del metodo activo (vuelve a aprender desde cero)
//   's15'  -> setpoint a 15 cm
//   't30'  -> prueba de respuesta de 30 s desde el fondo
//   'g'    -> reanuda el control continuo (arranca solo tras calibrar)
//   'x'    -> detiene el control y apaga el ventilador
//   'c'    -> recalibra el fondo
// ============================================================

#define MOTOR_PIN 25
#define ECHO_PIN 2
#define TRIGGER_PIN 4

const float TUBE_LENGTH_CM = 31.0f; // recorrido util medido de la pelota (fondo -> tope)

// ---- Calibracion del fondo (altura 0) ----
const unsigned long TIEMPO_CAIDA_MS = 3000; // espera a que el ventilador pare y la pelota caiga
const int MUESTRAS_CALIBRACION = 20;
const unsigned long INTERVALO_MUESTRA_MS = 100;
float distanciaFondoCM = 35.0f;             // se sobreescribe en calibrarFondo()
const float MARGEN_FONDO_CM = 3.0f;         // mas alla de fondo + margen = zona ciega (tope)

// ---- Lazo de control ----
const unsigned long INTERVALO_CONTROL_MS = 60; // el HC-SR04 necesita ~60 ms entre disparos
const float ALFA_DERIVADA = 0.5f;              // filtro exponencial de de/dt
const unsigned long INTERVALO_LOG_MS = 500;    // log legible del control continuo
float setpointCM = 15.0f;
const int PWM_EQUILIBRIO_INICIAL = 152;
// Accion integral: el equilibrio real cambia entre corridas, asi que se ajusta solo
const float KI_EQUILIBRIO = 0.4f;        // PWM por (cm * s) de error
const float EQUILIBRIO_MIN = 130.0f;
const float EQUILIBRIO_MAX = 185.0f;

enum Metodo { CENTROIDE = 0, MEDIA_MAXIMOS = 1, CENTRO_SUMAS = 2, RED_NEURONAL = 3, REGRESION_LINEAL = 4, Q_LEARNING = 5, MIXTO = 6, Q_PREENTRENADO = 7 };
const char *NOMBRE_METODO[] = {"centroide", "media_maximos", "centro_sumas", "red_neuronal", "regresion_lineal", "q_learning", "mixto", "q_preentrenado"};
Metodo metodo = RED_NEURONAL;

// ---- Conjuntos difusos (trapecios a, b, c, d) ----
struct Trapecio { float a, b, c, d; };

// Error (cm)
const Trapecio E_DEBAJO = {-40, -40, -8, -2};
const Trapecio E_EN_PUNTO = {-4, 0, 0, 4};
const Trapecio E_ENCIMA = {2, 8, 40, 40};
// Derivada del error (cm/s)
const Trapecio D_BAJANDO = {-400, -400, -25, -5};
const Trapecio D_QUIETA = {-10, 0, 0, 10};
const Trapecio D_SUBIENDO = {5, 25, 400, 400};
// Correccion de PWM
const Trapecio S_MUY_BAJO = {-45, -35, -35, -25};
const Trapecio S_BAJO = {-22, -14, -14, -6};
const Trapecio S_MEDIO = {-6, 0, 0, 6};
const Trapecio S_ALTO = {6, 14, 14, 22};
const Trapecio S_MUY_ALTO = {25, 35, 35, 45};

const Trapecio *CONJ_ERROR[3] = {&E_DEBAJO, &E_EN_PUNTO, &E_ENCIMA};
const Trapecio *CONJ_DERIVADA[3] = {&D_BAJANDO, &D_QUIETA, &D_SUBIENDO};
// Reglas: tabla error x derivada
//                 bajando    quieta   subiendo
//   debajo        muyAlto    muyAlto  medio
//   enPunto       alto       medio    bajo
//   encima        medio      bajo     muyBajo
const Trapecio *TABLA_REGLAS[3][3] = {
  {&S_MUY_ALTO, &S_MUY_ALTO, &S_MEDIO}, // quieta abajo necesita empuje extra para despegar
  {&S_ALTO, &S_MEDIO, &S_BAJO},
  {&S_MEDIO, &S_BAJO, &S_MUY_BAJO},
};

const float SALIDA_MIN = -45.0f;
const float SALIDA_MAX = 45.0f;
const float SALIDA_PASO = 0.5f; // discretizacion del universo de salida

// ---- Q-learning ----
// Estado: franja del error x franja de de/dt (las mismas entradas del difuso).
// Accion: correccion de PWM sobre el equilibrio (mismo rango que la salida difusa).
// Recompensa: -|e| - 0.02*|de/dt| -> premia estar en el setpoint y quieta.
// Q empieza en 0 y toda recompensa es negativa: las acciones no probadas
// parecen mejores, asi que el agente las va probando solo (inicio optimista).
const float Q_BORDES_ERROR[] = {-8, -4, -2, -0.75f, 0.75f, 2, 4, 8};
const float Q_BORDES_DERIVADA[] = {-25, -8, 8, 25};
const int Q_N_ERROR = sizeof(Q_BORDES_ERROR) / sizeof(float) + 1;        // 9
const int Q_N_DERIVADA = sizeof(Q_BORDES_DERIVADA) / sizeof(float) + 1;  // 5
const int Q_N_ESTADOS = Q_N_ERROR * Q_N_DERIVADA;
const float Q_ACCIONES[] = {-35, -20, -8, 0, 8, 20, 35};
const int Q_N_ACCIONES = sizeof(Q_ACCIONES) / sizeof(float);
const float Q_ALFA = 0.3f;   // tasa de aprendizaje
const float Q_GAMMA = 0.95f; // a 60 ms por paso mira ~1 s hacia adelante
const float Q_EPSILON_INICIAL = 0.3f, Q_EPSILON_MIN = 0.02f, Q_EPSILON_DECAE = 0.97f; // por episodio
// Pelota apoyada en el fondo o pegada al tope: toda accion da la misma
// recompensa hasta que se despega, asi que ahi no se aprende (borraria la
// tabla); empuje maximo/minimo fijo. Sin esto no aprende (ver simular_qlearning.py).
const float Q_ALTURA_FONDO = 1.0f, Q_ALTURA_TOPE = 29.5f;
const int EPISODIO_S = 20;

float Q[Q_N_ESTADOS][Q_N_ACCIONES]; // 0 al arrancar; cargarQ() trae la guardada
float qEpsilon = Q_EPSILON_INICIAL;
// Mixto (m6): el transformer (include/transformer.h, imita al difuso) da la base y
// otra tabla Q, con los mismos estados/recompensa/alfa/gamma, aprende un ajuste pequeno.
const float QM_ACCIONES[] = {-6, -3, -1.5f, 0, 1.5f, 3, 6};
float QM[Q_N_ESTADOS][Q_N_ACCIONES];
float qmEpsilon = Q_EPSILON_INICIAL;
float trHist[3][3];      // ultimos 3 pasos [e, de/dt, base anterior]; [2] = actual
bool trVacio = true;
float trBasePrev = 0;    // se realimenta la salida del transformer, no la total (sin ruido de exploracion)
int qEstadoPrevio = -1, qAccionPrevia = 0;
bool qExplorar = false;   // epsilon-greedy solo al entrenar; en pruebas y control, voraz
float qRetorno = 0;       // recompensa acumulada del episodio
Preferences prefs;        // la tabla vive en NVS: leer_error.py reinicia el ESP32

// Estado del lazo
float historialAltura[3] = {0, 0, 0};
int historialN = 0;
float errorPrevio = 0;
bool hayErrorPrevio = false;
float derivadaFiltrada = 0;
float equilibrioAjustado = PWM_EQUILIBRIO_INICIAL;
unsigned long ultimoControlMs = 0;
unsigned long ultimoErrorMs = 0;
unsigned long ultimoLogMs = 0;
bool controlActivo = false;

void aplicarPWM(int duty) {
  analogWrite(MOTOR_PIN, constrain(duty, 0, 255));
}

float leerDistanciaCM() {
  digitalWrite(TRIGGER_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIGGER_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIGGER_PIN, LOW);

  unsigned long duracion = pulseIn(ECHO_PIN, HIGH, 6000); // ~1 m de alcance, sobra para el tubo
  if (duracion == 0) return -1; // sin eco

  return duracion * 0.0343f / 2.0f; // cm
}

// Altura de la pelota sobre el fondo (cm), en [0, TUBE_LENGTH_CM].
// Un eco de mas alla del fondo es la zona ciega: pelota pegada al tope.
// Devuelve -1 solo si no hubo eco.
float alturaDesdeDistancia(float distancia) {
  if (distancia < 0) return -1;
  if (distancia > distanciaFondoCM + MARGEN_FONDO_CM) return TUBE_LENGTH_CM;
  return constrain(distanciaFondoCM - distancia, 0.0f, TUBE_LENGTH_CM);
}

// Apaga el ventilador, deja caer la pelota al fondo y toma esa distancia
// como referencia de altura 0.
bool calibrarFondo() {
  aplicarPWM(0);
  Serial.println("Calibrando fondo: ventilador apagado, esperando que la pelota caiga...");
  delay(TIEMPO_CAIDA_MS);

  float suma = 0;
  int validas = 0;
  for (int i = 0; i < MUESTRAS_CALIBRACION; i++) {
    float d = leerDistanciaCM();
    if (d >= 0) {
      suma += d;
      validas++;
    }
    delay(INTERVALO_MUESTRA_MS);
  }

  if (validas == 0) {
    Serial.println("CALIBRACION_FALLIDA: sin eco del sensor");
    return false;
  }

  distanciaFondoCM = suma / validas;
  Serial.printf("CALIBRACION distancia_fondo=%.2f cm validas=%d/%d\n",
                distanciaFondoCM, validas, MUESTRAS_CALIBRACION);
  return true;
}

// ---- Motor difuso (Mamdani: AND = min, implicacion = min) ----

float pertenencia(const Trapecio &t, float x) {
  if (x < t.a || x > t.d) return 0.0f;
  if (x >= t.b && x <= t.c) return 1.0f;
  if (x < t.b) return (x - t.a) / (t.b - t.a);
  return (t.d - x) / (t.d - t.c);
}

// Devuelve la correccion de PWM defuzzificada con el metodo elegido.
float inferir(float error, float derivada, Metodo m) {
  // Fuerza de disparo de cada regla
  float fuerza[3][3];
  for (int i = 0; i < 3; i++) {
    float muE = pertenencia(*CONJ_ERROR[i], error);
    for (int j = 0; j < 3; j++) {
      fuerza[i][j] = min(muE, pertenencia(*CONJ_DERIVADA[j], derivada));
    }
  }

  float num = 0, den = 0;          // centroide / centro de sumas
  float maxMu = 0, sumaX = 0;      // media de maximos
  int nMax = 0;

  for (float x = SALIDA_MIN; x <= SALIDA_MAX + 1e-3f; x += SALIDA_PASO) {
    float agregado = 0; // maximo de los consecuentes recortados
    float suma = 0;     // suma de los consecuentes recortados
    for (int i = 0; i < 3; i++) {
      for (int j = 0; j < 3; j++) {
        if (fuerza[i][j] <= 0) continue;
        float mu = min(fuerza[i][j], pertenencia(*TABLA_REGLAS[i][j], x));
        agregado = max(agregado, mu);
        suma += mu;
      }
    }

    if (m == CENTROIDE) {
      num += x * agregado;
      den += agregado;
    } else if (m == CENTRO_SUMAS) {
      num += x * suma;
      den += suma;
    } else { // MEDIA_MAXIMOS
      if (agregado > maxMu + 1e-4f) {
        maxMu = agregado;
        sumaX = x;
        nMax = 1;
      } else if (agregado > 0 && fabsf(agregado - maxMu) <= 1e-4f) {
        sumaX += x;
        nMax++;
      }
    }
  }

  if (m == MEDIA_MAXIMOS) return nMax > 0 ? sumaX / nMax : 0.0f;
  return den > 0 ? num / den : 0.0f;
}

// Mediana de 3, para descartar lecturas sueltas del ultrasonido
float mediana3(float a, float b, float c) {
  return max(min(a, b), min(max(a, b), c));
}

int franja(float x, const float *bordes, int n) {
  int i = 0;
  while (i < n && x >= bordes[i]) i++;
  return i;
}

int estadoQ(float error, float derivada) {
  return franja(error, Q_BORDES_ERROR, Q_N_ERROR - 1) * Q_N_DERIVADA
       + franja(derivada, Q_BORDES_DERIVADA, Q_N_DERIVADA - 1);
}

int mejorAccion(const float (*T)[Q_N_ACCIONES], int s) {
  int mejor = 0;
  for (int a = 1; a < Q_N_ACCIONES; a++)
    if (T[s][a] > T[s][mejor]) mejor = a;
  return mejor;
}

// Actualiza la tabla T con la recompensa del paso y devuelve el indice de la accion elegida.
int pasoTabla(float (*T)[Q_N_ACCIONES], float epsilon, float error, float derivada) {
  int s = estadoQ(error, derivada);
  if (qEstadoPrevio >= 0) {
    float r = -fabsf(error) - 0.02f * fabsf(derivada);
    float &q = T[qEstadoPrevio][qAccionPrevia];
    q += Q_ALFA * (r + Q_GAMMA * T[s][mejorAccion(T, s)] - q);
    qRetorno += r;
  }
  int a = qExplorar && random(1000) < epsilon * 1000 ? random(Q_N_ACCIONES) : mejorAccion(T, s);
  qEstadoPrevio = s;
  qAccionPrevia = a;
  return a;
}

// Un paso de Q-learning: premia/castiga la accion anterior con el estado al
// que llevo, y elige la siguiente (epsilon-greedy si qExplorar).
float qLearning(float error, float derivada) {
  float altura = error + setpointCM;
  if (altura < Q_ALTURA_FONDO || altura > Q_ALTURA_TOPE) {
    qEstadoPrevio = -1;
    return altura < Q_ALTURA_FONDO ? Q_ACCIONES[Q_N_ACCIONES - 1] : Q_ACCIONES[0];
  }
  return Q_ACCIONES[pasoTabla(Q, qEpsilon, error, derivada)];
}

// Tabla preentrenada en simulacion, congelada: solo elige la mejor accion.
float qPreentrenado(float error, float derivada) {
  static_assert(sizeof(TABLA_Q_PREENTRENADA) == sizeof(Q), "tabla_q.h no coincide con los estados/acciones");
  float altura = error + setpointCM;
  if (altura < Q_ALTURA_FONDO) return Q_ACCIONES[Q_N_ACCIONES - 1];
  if (altura > Q_ALTURA_TOPE) return Q_ACCIONES[0];
  return Q_ACCIONES[mejorAccion(TABLA_Q_PREENTRENADA, estadoQ(error, derivada))];
}

// Mixto: base del transformer sobre los ultimos 3 pasos + ajuste aprendido por QM.
float mixto(float error, float derivada) {
  float fila[3] = {error, derivada, trBasePrev};
  for (int t = 0; t < 3; t++)
    for (int j = 0; j < 3; j++)
      trHist[t][j] = trVacio || t == 2 ? fila[j] : trHist[t + 1][j]; // al inicio repite el primer paso
  trVacio = false;
  float base = transformerCorreccion(trHist);
  trBasePrev = base;
  float altura = error + setpointCM;
  if (altura < Q_ALTURA_FONDO || altura > Q_ALTURA_TOPE) { // extremos: solo el transformer, sin aprender
    qEstadoPrevio = -1;
    return base;
  }
  return base + QM_ACCIONES[pasoTabla(QM, qmEpsilon, error, derivada)];
}

void guardarQ() {
  prefs.putBytes("q", Q, sizeof(Q));
  prefs.putFloat("eps", qEpsilon);
  prefs.putBytes("qm", QM, sizeof(QM));
  prefs.putFloat("epsm", qmEpsilon);
}

void cargarQ() {
  if (prefs.getBytesLength("q") == sizeof(Q)) { // otro tamano = tabla de otra discretizacion
    prefs.getBytes("q", Q, sizeof(Q));
    qEpsilon = prefs.getFloat("eps", Q_EPSILON_INICIAL);
    Serial.printf("TABLA_Q cargada de la flash (epsilon=%.3f)\n", qEpsilon);
  } else {
    Serial.println("TABLA_Q nueva (en ceros)");
  }
  if (prefs.getBytesLength("qm") == sizeof(QM)) {
    prefs.getBytes("qm", QM, sizeof(QM));
    qmEpsilon = prefs.getFloat("epsm", Q_EPSILON_INICIAL);
    Serial.printf("TABLA_Q_MIXTO cargada de la flash (epsilon=%.3f)\n", qmEpsilon);
  } else {
    Serial.println("TABLA_Q_MIXTO nueva (en ceros)");
  }
}

void imprimirQ(float (*T)[Q_N_ACCIONES], const float *acciones) {
  Serial.print("estado,franja_error,franja_derivada");
  for (int a = 0; a < Q_N_ACCIONES; a++) Serial.printf(",a%+.1f", acciones[a]);
  Serial.println(",mejor");
  for (int s = 0; s < Q_N_ESTADOS; s++) {
    Serial.printf("%d,%d,%d", s, s / Q_N_DERIVADA, s % Q_N_DERIVADA);
    for (int a = 0; a < Q_N_ACCIONES; a++) Serial.printf(",%.2f", T[s][a]);
    Serial.printf(",%+.1f\n", acciones[mejorAccion(T, s)]);
  }
}

void reiniciarEstadoControl() {
  qEstadoPrevio = -1; // no enlazar el ultimo paso del episodio anterior con este
  trVacio = true;
  trBasePrev = 0;
  historialN = 0;
  hayErrorPrevio = false;
  derivadaFiltrada = 0;
  equilibrioAjustado = PWM_EQUILIBRIO_INICIAL;
}

struct Muestra { float altura, error, derivada; int pwm; float correccion; };

// Un paso del lazo: mide, calcula error y su derivada, infiere y aplica PWM.
// Devuelve false si no hubo eco (no toca el PWM).
bool pasoControl(Muestra &out) {
  unsigned long ahora = millis();
  ultimoControlMs = ahora; // respetar el intervalo aunque no haya eco
  float lectura = alturaDesdeDistancia(leerDistanciaCM());
  if (lectura < 0) return false;

  historialAltura[historialN % 3] = lectura;
  historialN++;
  float altura = historialN >= 3
      ? mediana3(historialAltura[0], historialAltura[1], historialAltura[2])
      : lectura;

  float error = altura - setpointCM;

  if (hayErrorPrevio) {
    float dt = (ahora - ultimoErrorMs) / 1000.0f;
    float derivada = (error - errorPrevio) / dt; // de/dt
    derivadaFiltrada = ALFA_DERIVADA * derivada + (1 - ALFA_DERIVADA) * derivadaFiltrada;
    equilibrioAjustado = constrain(equilibrioAjustado - KI_EQUILIBRIO * error * dt,
                                   EQUILIBRIO_MIN, EQUILIBRIO_MAX);
  }
  errorPrevio = error;
  hayErrorPrevio = true;
  ultimoErrorMs = ahora;

  float correccion = metodo == RED_NEURONAL ? redNeuronal(error, derivadaFiltrada)
                   : metodo == REGRESION_LINEAL ? regresionLineal(error, derivadaFiltrada)
                   : metodo == Q_LEARNING ? qLearning(error, derivadaFiltrada)
                   : metodo == MIXTO ? mixto(error, derivadaFiltrada)
                   : metodo == Q_PREENTRENADO ? qPreentrenado(error, derivadaFiltrada)
                   : inferir(error, derivadaFiltrada, metodo);
  int pwm = constrain((int)(equilibrioAjustado + correccion), 0, 255);
  aplicarPWM(pwm);

  out = {altura, error, derivadaFiltrada, pwm, correccion};
  return true;
}

// Prueba de respuesta: desde la pelota en reposo en el fondo, control
// durante 'segundos' con el metodo actual, emitiendo CSV.
void pruebaRespuesta(int segundos) {
  controlActivo = false;
  aplicarPWM(0);
  delay(TIEMPO_CAIDA_MS); // la pelota cae al fondo
  reiniciarEstadoControl();

  Serial.printf("INICIO_PRUEBA metodo=%s setpoint=%.1f\n", NOMBRE_METODO[metodo], setpointCM);
  Serial.println("t_s,error_cm,derror_cms,altura_cm,pwm");

  unsigned long inicio = millis();
  ultimoControlMs = inicio - INTERVALO_CONTROL_MS;
  while (millis() - inicio < (unsigned long)segundos * 1000UL) {
    if (millis() - ultimoControlMs < INTERVALO_CONTROL_MS) continue;
    Muestra m;
    if (pasoControl(m)) {
      Serial.printf("%.3f,%.2f,%.2f,%.2f,%d\n", (millis() - inicio) / 1000.0f,
                    m.error, m.derivada, m.altura, m.pwm);
    }
  }

  aplicarPWM(0);
  Serial.println("FIN_PRUEBA");
}

// Entrenamiento por episodios: cada uno suelta la pelota en el fondo y
// controla EPISODIO_S con exploracion; al final baja epsilon y guarda la tabla.
// Las lineas EPISODIO,... son la curva de aprendizaje (retorno debe subir).
void entrenarQ(int episodios) {
  controlActivo = false;
  if (metodo != MIXTO) metodo = Q_LEARNING;
  float &epsilon = metodo == MIXTO ? qmEpsilon : qEpsilon;
  Serial.printf("ENTRENANDO %s\n", NOMBRE_METODO[metodo]);
  qExplorar = true;
  Serial.println("EPISODIO,n,epsilon,error_medio_cm,retorno");
  for (int ep = 1; ep <= episodios; ep++) {
    aplicarPWM(0);
    delay(TIEMPO_CAIDA_MS);
    reiniciarEstadoControl();
    qRetorno = 0;
    float sumaError = 0;
    int pasos = 0;
    unsigned long inicio = millis();
    ultimoControlMs = inicio - INTERVALO_CONTROL_MS;
    while (millis() - inicio < EPISODIO_S * 1000UL) {
      if (millis() - ultimoControlMs < INTERVALO_CONTROL_MS) continue;
      Muestra m;
      if (pasoControl(m)) {
        sumaError += fabsf(m.error);
        pasos++;
      }
    }
    Serial.printf("EPISODIO,%d,%.3f,%.2f,%.1f\n", ep, epsilon,
                  pasos ? sumaError / pasos : -1.0f, qRetorno);
    epsilon = max(Q_EPSILON_MIN, epsilon * Q_EPSILON_DECAE);
    guardarQ();
  }
  aplicarPWM(0);
  qExplorar = false;
  Serial.println("FIN_ENTRENAMIENTO");
}

void setup() {
  Serial.begin(115200);

  pinMode(MOTOR_PIN, OUTPUT);
  aplicarPWM(0);

  pinMode(TRIGGER_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  digitalWrite(TRIGGER_PIN, LOW);

  prefs.begin("levitador");
  cargarQ();
  bool calibrado = calibrarFondo();

  Serial.println();
  Serial.println("=== Levitador neumatico — control difuso, red neuronal y regresion lineal ===");
  Serial.println("Comandos: m0 centroide, m1 media de maximos, m2 centro de sumas, m3 red neuronal, m4 regresion lineal,");
  Serial.println("          m5 Q-learning, m6 mixto (transformer + Q), m7 Q preentrenado, e<n> entrenar n episodios (m6 o m5),");
  Serial.println("          q ver tabla Q, r borrar tabla Q (del metodo activo),");
  Serial.println("          s<cm> setpoint, t<seg> prueba, g control, x detener, c recalibrar.");
  controlActivo = calibrado; // sin fondo valido la altura no sirve: no arrancar
}

// Lectura sin bloquear: el monitor manda cada tecla por separado y esperar la
// linea congelaria el lazo de control mientras se escribe.
bool leerLinea(String &linea) {
  static String buffer;
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') {
      buffer += c;
    } else if (buffer.length() > 0) {
      linea = buffer;
      buffer = "";
      return true;
    }
  }
  return false;
}

void loop() {
  String entrada;
  if (leerLinea(entrada)) {
    entrada.trim();
    if (entrada.startsWith("m")) {
      metodo = (Metodo)constrain(entrada.substring(1).toInt(), 0, 7);
      Serial.printf("METODO %s\n", NOMBRE_METODO[metodo]);
      return;
    }
    if (entrada.startsWith("e")) {
      entrenarQ(constrain(entrada.substring(1).toInt(), 1, 200));
      return;
    }
    if (entrada == "q") {
      if (metodo == MIXTO) imprimirQ(QM, QM_ACCIONES);
      else imprimirQ(Q, Q_ACCIONES);
      return;
    }
    if (entrada == "r") {
      if (metodo == MIXTO) { memset(QM, 0, sizeof(QM)); qmEpsilon = Q_EPSILON_INICIAL; }
      else { memset(Q, 0, sizeof(Q)); qEpsilon = Q_EPSILON_INICIAL; }
      guardarQ();
      Serial.printf("TABLA_Q borrada (%s)\n", metodo == MIXTO ? "mixto" : "q_learning");
      return;
    }
    if (entrada.startsWith("s")) {
      setpointCM = constrain(entrada.substring(1).toFloat(), 0.0f, TUBE_LENGTH_CM);
      Serial.printf("SETPOINT %.1f cm\n", setpointCM);
      return;
    }
    if (entrada.startsWith("t")) {
      pruebaRespuesta(constrain(entrada.substring(1).toInt(), 1, 300));
      return;
    }
    if (entrada == "g") {
      reiniciarEstadoControl();
      controlActivo = true;
      Serial.println("CONTROL_ACTIVO");
      return;
    }
    if (entrada == "x") {
      controlActivo = false;
      aplicarPWM(0);
      Serial.println("CONTROL_DETENIDO");
      return;
    }
    if (entrada == "c") {
      controlActivo = false;
      calibrarFondo();
      return;
    }
  }

  if (controlActivo && millis() - ultimoControlMs >= INTERVALO_CONTROL_MS) {
    Muestra m;
    if (pasoControl(m) && millis() - ultimoLogMs >= INTERVALO_LOG_MS) {
      ultimoLogMs = millis();
      Serial.printf("t=%6.1fs  %s  Altura=%5.1f cm  SP=%4.1f  Error=%+5.1f  dE/dt=%+6.1f  Salida=%+5.1f  Eq=%5.1f  PWM=%3d (%d %%)\n",
                    millis() / 1000.0f, NOMBRE_METODO[metodo], m.altura, setpointCM, m.error,
                    m.derivada, m.correccion, equilibrioAjustado, m.pwm, m.pwm * 100 / 255);
    }
  }
}
