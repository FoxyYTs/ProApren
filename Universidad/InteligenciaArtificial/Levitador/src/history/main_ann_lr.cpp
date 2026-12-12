#include <Arduino.h>
#include "red_neuronal.h"
#include "regresion_lineal.h"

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
//
// Prueba de respuesta ('t<seg>'): apaga el ventilador, deja caer la pelota,
// arranca el control desde el fondo y emite entre INICIO_PRUEBA y
// FIN_PRUEBA una fila CSV por ciclo: t_s,error_cm,derror_cms,altura_cm,pwm
// (la captura y la grafica las hace scripts/leer_error.py).
//
// Comandos por serial:
//   'm0' / 'm1' / 'm2' / 'm3' / 'm4' -> metodo de control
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

enum Metodo { CENTROIDE = 0, MEDIA_MAXIMOS = 1, CENTRO_SUMAS = 2, RED_NEURONAL = 3, REGRESION_LINEAL = 4 };
const char *NOMBRE_METODO[] = {"centroide", "media_maximos", "centro_sumas", "red_neuronal", "regresion_lineal"};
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

void reiniciarEstadoControl() {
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

void setup() {
  Serial.begin(115200);

  pinMode(MOTOR_PIN, OUTPUT);
  aplicarPWM(0);

  pinMode(TRIGGER_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  digitalWrite(TRIGGER_PIN, LOW);

  bool calibrado = calibrarFondo();

  Serial.println();
  Serial.println("=== Levitador neumatico — control difuso, red neuronal y regresion lineal ===");
  Serial.println("Comandos: m0 centroide, m1 media de maximos, m2 centro de sumas, m3 red neuronal, m4 regresion lineal,");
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
      metodo = (Metodo)constrain(entrada.substring(1).toInt(), 0, 4);
      Serial.printf("METODO %s\n", NOMBRE_METODO[metodo]);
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
