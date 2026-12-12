// ============================================================================
// LEVITADOR NEUMÁTICO — MIXTO (TRANSFORMER + Q-LEARNING)
// José Andrés Daza Gallego y Valentina Sánchez Loaiza — ING10071
//
// Idea general (se repite cada 60 ms):
//   medir altura -> error y velocidad -> ALGORITMO -> corrección -> PWM del ventilador
//   PWM = equilibrio (lo ajusta la integral) + corrección (la da el algoritmo)
//
// PARTE 1 y PARTE 3 son iguales en los cuatro programas. Lo propio de este
// algoritmo está en la PARTE 2.
//
// Comandos por el monitor serial (115200):
//   s15 = setpoint 15 cm | t120 = prueba de 120 s | g = control continuo
//   x = detener | c = recalibrar el fondo
//   e20 = entrenar 20 episodios | q = ver la tabla de ajustes | r = borrarla
// ============================================================================
#include <Arduino.h>            // funciones básicas del ESP32: pinMode, millis, analogWrite, Serial...
#include <Preferences.h>        // guarda datos en la memoria flash
#include "transformer.h"        // pesos del transformer y función transformerCorreccion()

// ############################ PARTE 1: CONFIGURACIÓN COMÚN ############################

#define MOTOR_PIN 25            // pin que manda el PWM a la base del transistor del ventilador
#define ECHO_PIN 2              // pin que recibe el eco del sensor HC-SR04
#define TRIGGER_PIN 4           // pin que dispara el ultrasonido

const float TUBE_LENGTH_CM = 31.0f;            // recorrido útil de la pelota: la altura nunca pasa de este valor
const unsigned long TIEMPO_CAIDA_MS = 3000;    // ms con el ventilador apagado para que la pelota llegue al fondo
const int MUESTRAS_CALIBRACION = 20;           // lecturas que se promedian para saber dónde está el fondo
const unsigned long INTERVALO_MUESTRA_MS = 100; // espera entre esas lecturas
float distanciaFondoCM = 35.0f;                // distancia sensor-fondo; se reemplaza al calibrar
const float MARGEN_FONDO_CM = 3.0f;            // una lectura más lejana que fondo + 3 cm es falsa: pelota pegada al sensor

const unsigned long INTERVALO_CONTROL_MS = 60; // cada cuánto se controla; el sensor necesita unos 60 ms entre disparos
const float ALFA_DERIVADA = 0.5f;              // filtro de la velocidad: 1 = sin filtro, cerca de 0 = muy suave pero atrasada
const unsigned long INTERVALO_LOG_MS = 500;    // cada cuánto se imprime el estado en control continuo
float setpointCM = 15.0f;                      // altura deseada en cm
const int PWM_EQUILIBRIO_INICIAL = 152;        // PWM con el que, más o menos, la pelota flota
const float KI_EQUILIBRIO = 0.4f;              // ganancia integral: qué tan rápido se corrige el equilibrio
const float EQUILIBRIO_MIN = 130.0f;           // límite inferior del equilibrio (evita que la integral se dispare)
const float EQUILIBRIO_MAX = 185.0f;           // límite superior del equilibrio

float historialAltura[3] = {0, 0, 0};          // últimas 3 alturas, para la mediana
int historialN = 0;                            // cuántas alturas se han guardado
float errorPrevio = 0;                         // error del ciclo anterior, para calcular la velocidad
bool hayErrorPrevio = false;                   // false en el primer ciclo: todavía no se puede derivar
float derivadaFiltrada = 0;                    // velocidad de la pelota ya suavizada (cm/s)
float equilibrioAjustado = PWM_EQUILIBRIO_INICIAL; // equilibrio actual; lo mueve la integral
unsigned long ultimoControlMs = 0;             // instante del último ciclo de control
unsigned long ultimoErrorMs = 0;               // instante de la última medición válida
unsigned long ultimoLogMs = 0;                 // instante de la última impresión
bool controlActivo = false;                    // true = el lazo está controlando

// ############################ PARTE 2: ALGORITMO ############################

// MIXTO = TRANSFORMER + Q-LEARNING.
// El transformer (include/transformer.h) aprendió en el PC a copiar al difuso mirando los
// últimos 3 pasos, y da la corrección principal. La tabla Q aprende en el levitador un
// ajuste pequeño (hasta ±6) que se suma encima.

const float Q_BORDES_ERROR[] = {-8, -4, -2, -0.75f, 0.75f, 2, 4, 8}; // cm que separan las 9 franjas de error (finas cerca de 0)
const float Q_BORDES_DERIVADA[] = {-25, -8, 8, 25};      // cm/s que separan las 5 franjas de velocidad
const int Q_N_ERROR = sizeof(Q_BORDES_ERROR) / sizeof(float) + 1;       // 8 bordes = 9 franjas
const int Q_N_DERIVADA = sizeof(Q_BORDES_DERIVADA) / sizeof(float) + 1; // 4 bordes = 5 franjas
const int Q_N_ESTADOS = Q_N_ERROR * Q_N_DERIVADA;        // 9 x 5 = 45 estados
const float QM_ACCIONES[] = {-6, -3, -1.5f, 0, 1.5f, 3, 6}; // los 7 ajustes que puede sumar a la salida del transformer
const int Q_N_ACCIONES = sizeof(QM_ACCIONES) / sizeof(float); // 7
const float Q_ALFA = 0.3f;                               // tasa de aprendizaje: cuánto pesa lo nuevo frente a lo aprendido
const float Q_GAMMA = 0.95f;                             // descuento: cuánto importa el futuro (0 = solo el siguiente paso)
const float Q_EPSILON_INICIAL = 0.3f;                    // al empezar, 30 % de las acciones son al azar
const float Q_EPSILON_MIN = 0.02f;                       // nunca explora menos del 2 %
const float Q_EPSILON_DECAE = 0.97f;                     // después de cada episodio, explora un 3 % menos
const float Q_ALTURA_FONDO = 1.0f;                       // por debajo de 1 cm: pelota apoyada, no se aprende
const float Q_ALTURA_TOPE = 29.5f;                       // por encima de 29,5 cm: pelota pegada arriba, no se aprende
const int EPISODIO_S = 20;                               // segundos de cada episodio de entrenamiento

float Q[Q_N_ESTADOS][Q_N_ACCIONES];                      // tabla de ajustes: empieza en ceros o con la guardada
float qEpsilon = Q_EPSILON_INICIAL;                      // exploración actual
int qEstadoPrevio = -1;                                  // estado del ciclo anterior (-1 = no hay)
int qAccionPrevia = 0;                                   // acción del ciclo anterior
bool qExplorar = false;                                  // solo es true mientras entrena
float qRetorno = 0;                                      // suma de recompensas del episodio
float trHist[3][3];                                      // últimos 3 pasos [error, velocidad, base anterior]; [2] = actual
bool trVacio = true;                                     // true = todavía no hay historia
float trBasePrev = 0;                                    // última salida del transformer
Preferences prefs;                                       // memoria flash: la tabla sobrevive al apagado

int franja(float x, const float *bordes, int n) {        // en qué franja cae x
  int i = 0;                                             // empieza en la primera
  while (i < n && x >= bordes[i]) i++;                   // avanza mientras x pase cada borde
  return i;                                              // número de la franja
}

int estadoQ(float error, float derivada) {               // convierte error y velocidad en un número de 0 a 44
  return franja(error, Q_BORDES_ERROR, Q_N_ERROR - 1) * Q_N_DERIVADA // fila según el error...
       + franja(derivada, Q_BORDES_DERIVADA, Q_N_DERIVADA - 1);      // ...más columna según la velocidad
}

int mejorAccion(const float (*T)[Q_N_ACCIONES], int s) { // acción con mayor valor en el estado s
  int mejor = 0;                                         // supone que es la primera
  for (int a = 1; a < Q_N_ACCIONES; a++)                 // compara con las demás
    if (T[s][a] > T[s][mejor]) mejor = a;                // si otra vale más, se queda con esa
  return mejor;                                          // posición de la mejor acción
}

int pasoTabla(float error, float derivada) {             // APRENDE del paso anterior y ELIGE la siguiente acción
  int s = estadoQ(error, derivada);                      // estado actual
  if (qEstadoPrevio >= 0) {                              // si hubo un paso anterior, se aprende de él
    float r = -fabsf(error) - 0.02f * fabsf(derivada);   // RECOMPENSA: castiga estar lejos y, un poco, moverse rápido
    float &q = Q[qEstadoPrevio][qAccionPrevia];          // casilla de lo que se hizo en el paso anterior
    q += Q_ALFA * (r + Q_GAMMA * Q[s][mejorAccion(Q, s)] - q); // ECUACIÓN DE Q-LEARNING: acerca q a (r + gamma * mejor futuro)
    qRetorno += r;                                       // acumula la recompensa del episodio
  }
  int a = qExplorar && random(1000) < qEpsilon * 1000    // EPSILON-GREEDY: ¿está entrenando y toca explorar?
      ? random(Q_N_ACCIONES)                             // sí: acción al azar
      : mejorAccion(Q, s);                               // no: la mejor según la tabla
  qEstadoPrevio = s;                                     // recuerda el estado para el próximo paso
  qAccionPrevia = a;                                     // recuerda la acción
  return a;                                              // acción elegida
}

float calcularCorreccion(float error, float derivada) {  // recibe cm y cm/s, devuelve la corrección de PWM
  float fila[3] = {error, derivada, trBasePrev};         // paso actual: error, velocidad y lo último que dijo el transformer
  for (int t = 0; t < 3; t++)                            // recorre los 3 pasos de la historia
    for (int j = 0; j < 3; j++)                          // y sus 3 datos
      trHist[t][j] = trVacio || t == 2 ? fila[j] : trHist[t + 1][j]; // corre todo un lugar y mete el actual al final; al inicio lo repite 3 veces
  trVacio = false;                                       // ya hay historia
  float base = transformerCorreccion(trHist);            // TRANSFORMER: corrección principal
  trBasePrev = base;                                     // guarda solo la del transformer, sin el ajuste de la tabla
  float altura = error + setpointCM;                     // recupera la altura de la pelota
  if (altura < Q_ALTURA_FONDO || altura > Q_ALTURA_TOPE) { // pegada al fondo o al tope
    qEstadoPrevio = -1;                                  // no se aprende de este paso
    return base;                                         // actúa solo el transformer
  }
  return base + QM_ACCIONES[pasoTabla(error, derivada)]; // MIXTO: transformer + ajuste aprendido por la tabla
}


// ############################ PARTE 3: MEDICIÓN, LAZO Y COMANDOS (COMÚN) ############################

void aplicarPWM(int duty) {                              // envía la potencia al ventilador
  analogWrite(MOTOR_PIN, constrain(duty, 0, 255));       // recorta a 0-255 (8 bits) y lo escribe en el pin
}

float leerDistanciaCM() {                                // mide la distancia sensor-pelota
  digitalWrite(TRIGGER_PIN, LOW);                        // asegura que el disparo empiece en 0
  delayMicroseconds(2);                                  // pausa corta para que la señal se estabilice
  digitalWrite(TRIGGER_PIN, HIGH);                       // empieza el pulso de disparo
  delayMicroseconds(10);                                 // el HC-SR04 pide un pulso de 10 us
  digitalWrite(TRIGGER_PIN, LOW);                        // termina el pulso: el sensor emite el ultrasonido
  unsigned long duracion = pulseIn(ECHO_PIN, HIGH, 6000); // us que tarda en ir y volver; espera máximo 6000 us (~1 m)
  if (duracion == 0) return -1;                          // 0 = no hubo eco: se avisa con -1
  return duracion * 0.0343f / 2.0f;                      // velocidad del sonido 0,0343 cm/us; entre 2 porque va y vuelve
}

float alturaDesdeDistancia(float distancia) {            // pasa de distancia al sensor a altura sobre el fondo
  if (distancia < 0) return -1;                          // sin eco: no hay altura
  if (distancia > distanciaFondoCM + MARGEN_FONDO_CM) return TUBE_LENGTH_CM; // lectura imposible: pelota pegada arriba
  return constrain(distanciaFondoCM - distancia, 0.0f, TUBE_LENGTH_CM); // altura = fondo - distancia, entre 0 y 31 cm
}

bool calibrarFondo() {                                   // mide dónde queda el fondo (altura 0)
  aplicarPWM(0);                                         // apaga el ventilador
  Serial.println("Calibrando fondo: ventilador apagado, esperando que la pelota caiga..."); // aviso
  delay(TIEMPO_CAIDA_MS);                                // espera a que la pelota caiga
  float suma = 0;                                        // suma de las distancias válidas
  int validas = 0;                                       // cuántas lecturas tuvieron eco
  for (int i = 0; i < MUESTRAS_CALIBRACION; i++) {       // repite 20 veces
    float d = leerDistanciaCM();                         // una lectura
    if (d >= 0) {                                        // solo cuenta si hubo eco
      suma += d;                                         // acumula la distancia
      validas++;                                         // cuenta la lectura
    }
    delay(INTERVALO_MUESTRA_MS);                         // espera antes de la siguiente
  }
  if (validas == 0) {                                    // ninguna lectura sirvió
    Serial.println("CALIBRACION_FALLIDA: sin eco del sensor"); // avisa del problema
    return false;                                        // sin fondo no se puede controlar
  }
  distanciaFondoCM = suma / validas;                     // el fondo es el promedio de las lecturas válidas
  Serial.printf("CALIBRACION distancia_fondo=%.2f cm validas=%d/%d\n", distanciaFondoCM, validas, MUESTRAS_CALIBRACION); // resultado
  return true;                                           // calibración correcta
}

float mediana3(float a, float b, float c) {              // valor del medio entre tres
  return max(min(a, b), min(max(a, b), c));              // descarta una lectura suelta muy alta o muy baja
}

void reiniciarEstadoControl() {                          // deja el lazo como recién encendido
  qEstadoPrevio = -1;                                    // no une el último paso de antes con el primero de ahora
  trVacio = true;                                        // el transformer olvida los pasos anteriores
  trBasePrev = 0;                                        // sin salida anterior
  historialN = 0;                                        // olvida las alturas anteriores
  hayErrorPrevio = false;                                // el próximo ciclo no calcula velocidad
  derivadaFiltrada = 0;                                  // velocidad en 0
  equilibrioAjustado = PWM_EQUILIBRIO_INICIAL;           // la integral vuelve a 152
}

struct Muestra { float altura, error, derivada; int pwm; float correccion; }; // datos de un ciclo, para imprimirlos

bool pasoControl(Muestra &out) {                         // UN CICLO DE CONTROL (cada 60 ms)
  unsigned long ahora = millis();                        // hora actual en ms
  ultimoControlMs = ahora;                               // marca cuándo se hizo este ciclo
  float lectura = alturaDesdeDistancia(leerDistanciaCM()); // mide la altura de la pelota
  if (lectura < 0) return false;                         // sin eco: no cambia el PWM y espera al otro ciclo

  historialAltura[historialN % 3] = lectura;             // guarda la altura; % 3 reutiliza las 3 posiciones en círculo
  historialN++;                                          // una altura más guardada
  float altura = historialN >= 3                         // ¿ya hay 3 alturas?
      ? mediana3(historialAltura[0], historialAltura[1], historialAltura[2]) // sí: usa la mediana
      : lectura;                                         // no: usa la lectura directa

  float error = altura - setpointCM;                     // negativo = pelota por debajo; positivo = por encima

  if (hayErrorPrevio) {                                  // desde el segundo ciclo
    float dt = (ahora - ultimoErrorMs) / 1000.0f;        // segundos desde la última medición
    float derivada = (error - errorPrevio) / dt;         // velocidad de la pelota: positiva = sube
    derivadaFiltrada = ALFA_DERIVADA * derivada + (1 - ALFA_DERIVADA) * derivadaFiltrada; // mezcla lo nuevo con lo anterior
    equilibrioAjustado = constrain(equilibrioAjustado - KI_EQUILIBRIO * error * dt, // INTEGRAL: si está abajo (error < 0), sube
                                   EQUILIBRIO_MIN, EQUILIBRIO_MAX); // y no la deja salir de 130-185
  }
  errorPrevio = error;                                   // guarda el error para el próximo ciclo
  hayErrorPrevio = true;                                 // ya se puede derivar
  ultimoErrorMs = ahora;                                 // guarda la hora de esta medición

  float correccion = calcularCorreccion(error, derivadaFiltrada); // AQUÍ ACTÚA EL ALGORITMO DE LA PARTE 2
  int pwm = constrain((int)(equilibrioAjustado + correccion), 0, 255); // potencia final = equilibrio + corrección
  aplicarPWM(pwm);                                       // la manda al ventilador

  out = {altura, error, derivadaFiltrada, pwm, correccion}; // entrega los datos del ciclo
  return true;                                           // ciclo correcto
}

void pruebaRespuesta(int segundos) {                     // prueba desde el fondo, imprime una fila CSV por ciclo
  controlActivo = false;                                 // pausa el control continuo
  aplicarPWM(0);                                         // apaga el ventilador
  delay(TIEMPO_CAIDA_MS);                                // la pelota cae al fondo
  reiniciarEstadoControl();                              // empieza sin memoria de antes
  Serial.printf("INICIO_PRUEBA metodo=%s setpoint=%.1f\n", "mixto", setpointCM); // marca de inicio
  Serial.println("t_s,error_cm,derror_cms,altura_cm,pwm"); // encabezado del CSV
  unsigned long inicio = millis();                       // hora de inicio
  ultimoControlMs = inicio - INTERVALO_CONTROL_MS;       // para que el primer ciclo sea inmediato
  while (millis() - inicio < (unsigned long)segundos * 1000UL) { // hasta cumplir el tiempo
    if (millis() - ultimoControlMs < INTERVALO_CONTROL_MS) continue; // aún no pasan 60 ms: sigue esperando
    Muestra m;                                           // datos de este ciclo
    if (pasoControl(m)) {                                // controla; si hubo medición...
      Serial.printf("%.3f,%.2f,%.2f,%.2f,%d\n", (millis() - inicio) / 1000.0f, m.error, m.derivada, m.altura, m.pwm); // ...imprime la fila
    }
  }
  aplicarPWM(0);                                         // apaga al terminar
  Serial.println("FIN_PRUEBA");                          // marca de fin
}

void guardarQ() {                                        // guarda el aprendizaje en la flash
  prefs.putBytes("qm", Q, sizeof(Q));                     // la tabla completa
  prefs.putFloat("epsm", qEpsilon);                       // y la exploración actual
}

void cargarQ() {                                         // recupera la tabla al encender
  if (prefs.getBytesLength("qm") == sizeof(Q)) {          // ¿hay una guardada y del mismo tamaño?
    prefs.getBytes("qm", Q, sizeof(Q));                   // la carga
    qEpsilon = prefs.getFloat("epsm", Q_EPSILON_INICIAL); // y su exploración
  }
}

void imprimirQ() {                                       // imprime la tabla de ajustes
  for (int s = 0; s < Q_N_ESTADOS; s++) {                // una línea por estado
    Serial.printf("%d", s);                              // número del estado
    for (int a = 0; a < Q_N_ACCIONES; a++) Serial.printf(",%.2f", Q[s][a]); // valor de cada acción
    Serial.printf(",mejor=%+.1f\n", QM_ACCIONES[mejorAccion(Q, s)]); // ajuste ganador
  }
}

void entrenarQ(int episodios) {                          // entrena la tabla de ajustes en el levitador
  controlActivo = false;                                 // pausa el control continuo
  qExplorar = true;                                      // permite acciones al azar
  Serial.println("EPISODIO,n,epsilon,error_medio_cm,retorno"); // encabezado de la curva de aprendizaje
  for (int ep = 1; ep <= episodios; ep++) {              // repite n episodios
    aplicarPWM(0);                                       // apaga
    delay(TIEMPO_CAIDA_MS);                              // la pelota cae al fondo
    reiniciarEstadoControl();                            // empieza limpio (la tabla NO se borra)
    qRetorno = 0;                                        // recompensa del episodio en 0
    float sumaError = 0;                                 // para el error medio
    int pasos = 0;                                       // ciclos con medición
    unsigned long inicio = millis();                     // hora de inicio
    ultimoControlMs = inicio - INTERVALO_CONTROL_MS;     // primer ciclo inmediato
    while (millis() - inicio < EPISODIO_S * 1000UL) {    // durante 20 s
      if (millis() - ultimoControlMs < INTERVALO_CONTROL_MS) continue; // espera los 60 ms
      Muestra m;                                         // datos del ciclo
      if (pasoControl(m)) {                              // controla y aprende
        sumaError += fabsf(m.error);                     // acumula el error sin signo
        pasos++;                                         // cuenta el ciclo
      }
    }
    Serial.printf("EPISODIO,%d,%.3f,%.2f,%.1f\n", ep, qEpsilon, pasos ? sumaError / pasos : -1.0f, qRetorno); // resultado
    qEpsilon = max(Q_EPSILON_MIN, qEpsilon * Q_EPSILON_DECAE); // explora un poco menos la próxima vez
    guardarQ();                                          // guarda lo aprendido
  }
  aplicarPWM(0);                                         // apaga al terminar
  qExplorar = false;                                     // deja de explorar
  Serial.println("FIN_ENTRENAMIENTO");                   // marca de fin
}

void setup() {                                           // se ejecuta una vez al encender
  Serial.begin(115200);                                  // abre la comunicación con el PC
  pinMode(MOTOR_PIN, OUTPUT);                            // el pin del ventilador es salida
  aplicarPWM(0);                                         // empieza apagado
  pinMode(TRIGGER_PIN, OUTPUT);                          // el disparo del sensor es salida
  pinMode(ECHO_PIN, INPUT);                              // el eco del sensor es entrada
  digitalWrite(TRIGGER_PIN, LOW);                        // disparo en reposo
  prefs.begin("levitador");                              // abre el espacio de memoria flash
  cargarQ();                                             // recupera la tabla guardada
  controlActivo = calibrarFondo();                       // calibra; si sale bien, empieza a controlar solo
  Serial.println("Listo: MIXTO (TRANSFORMER + Q-LEARNING)"); // aviso de que terminó de arrancar
}

bool leerLinea(String &linea) {                          // arma un comando letra por letra, sin frenar el control
  static String buffer;                                  // letras recibidas; static = se conserva entre llamadas
  while (Serial.available() > 0) {                       // mientras haya letras por leer
    char c = Serial.read();                              // lee una
    if (c != '\n' && c != '\r') {                        // si no es Enter
      buffer += c;                                       // la agrega al comando
    } else if (buffer.length() > 0) {                    // si es Enter y había algo escrito
      linea = buffer;                                    // entrega el comando completo
      buffer = "";                                       // limpia para el siguiente
      return true;                                       // hay comando
    }
  }
  return false;                                          // todavía no hay comando completo
}

void loop() {                                            // se repite para siempre
  String entrada;                                        // comando recibido
  if (leerLinea(entrada)) {                              // ¿llegó un comando?
    entrada.trim();                                      // quita espacios sobrantes
    if (entrada.startsWith("e")) {                       // e<n>: entrena n episodios
      entrenarQ(constrain(entrada.substring(1).toInt(), 1, 200)); // entre 1 y 200
      return;                                            // comando atendido
    }
    if (entrada == "q") {                                // q: ver la tabla
      imprimirQ();                                       // la imprime
      return;                                            // comando atendido
    }
    if (entrada == "r") {                                // r: borrar lo aprendido
      memset(Q, 0, sizeof(Q));                           // tabla en ceros
      qEpsilon = Q_EPSILON_INICIAL;                      // vuelve a explorar 30 %
      guardarQ();                                        // y lo guarda así
      Serial.println("TABLA_Q borrada (mixto)");         // confirma
      return;                                            // comando atendido
    }
    if (entrada.startsWith("s")) {                       // s<cm>: cambia la altura deseada
      setpointCM = constrain(entrada.substring(1).toFloat(), 0.0f, TUBE_LENGTH_CM); // lee el número y lo limita a 0-31
      Serial.printf("SETPOINT %.1f cm\n", setpointCM);   // confirma
      return;                                            // comando atendido
    }
    if (entrada.startsWith("t")) {                       // t<seg>: prueba de respuesta
      pruebaRespuesta(constrain(entrada.substring(1).toInt(), 1, 300)); // entre 1 y 300 s
      return;                                            // comando atendido
    }
    if (entrada == "g") {                                // g: control continuo
      reiniciarEstadoControl();                          // empieza limpio
      controlActivo = true;                              // activa el lazo
      Serial.println("CONTROL_ACTIVO");                  // confirma
      return;                                            // comando atendido
    }
    if (entrada == "x") {                                // x: detener
      controlActivo = false;                             // apaga el lazo
      aplicarPWM(0);                                     // apaga el ventilador
      Serial.println("CONTROL_DETENIDO");                // confirma
      return;                                            // comando atendido
    }
    if (entrada == "c") {                                // c: recalibrar
      controlActivo = false;                             // pausa el control
      calibrarFondo();                                   // vuelve a medir el fondo
      return;                                            // comando atendido
    }
  }

  if (controlActivo && millis() - ultimoControlMs >= INTERVALO_CONTROL_MS) { // control continuo: ¿ya pasaron 60 ms?
    Muestra m;                                           // datos de este ciclo
    if (pasoControl(m) && millis() - ultimoLogMs >= INTERVALO_LOG_MS) { // controla, y cada 0,5 s imprime
      ultimoLogMs = millis();                            // marca la hora de esta impresión
      Serial.printf("Altura=%5.1f cm  SP=%4.1f  Error=%+5.1f  dE/dt=%+6.1f  Salida=%+5.1f  Eq=%5.1f  PWM=%3d\n", // formato
                    m.altura, setpointCM, m.error, m.derivada, m.correccion, equilibrioAjustado, m.pwm); // valores
    }
  }
}
