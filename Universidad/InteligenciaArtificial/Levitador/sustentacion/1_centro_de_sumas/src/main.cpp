// ============================================================================
// LEVITADOR NEUMÁTICO — LÓGICA DIFUSA CON CENTRO DE SUMAS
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
// ============================================================================
#include <Arduino.h>            // funciones básicas del ESP32: pinMode, millis, analogWrite, Serial...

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

// LÓGICA DIFUSA (Mamdani) con defuzzificación por CENTRO DE SUMAS.
// 1) Fuzzificar: qué tanto pertenecen el error y la velocidad a cada conjunto.
// 2) Reglas: cada par (error, velocidad) activa un conjunto de salida. AND = mínimo.
// 3) Defuzzificar: se SUMAN los conjuntos recortados y se saca su centro de gravedad.

struct Trapecio { float a, b, c, d; };                   // conjunto: sube de a hasta b, vale 1 entre b y c, baja de c hasta d

const Trapecio E_DEBAJO = {-40, -40, -8, -2};            // error: "debajo" total hasta -8 cm y deja de serlo en -2 cm
const Trapecio E_EN_PUNTO = {-4, 0, 0, 4};               // error: "en el punto", triángulo con centro en 0 y ancho de ±4 cm
const Trapecio E_ENCIMA = {2, 8, 40, 40};                // error: "encima" desde +2 cm y total desde +8 cm
const Trapecio D_BAJANDO = {-400, -400, -25, -5};        // velocidad: "bajando" desde -5 cm/s y total desde -25 cm/s
const Trapecio D_QUIETA = {-10, 0, 0, 10};               // velocidad: "quieta", triángulo de ±10 cm/s
const Trapecio D_SUBIENDO = {5, 25, 400, 400};           // velocidad: "subiendo" desde +5 cm/s y total desde +25 cm/s
const Trapecio S_MUY_BAJO = {-45, -35, -35, -25};        // salida: quitar mucha potencia (centro en -35 de PWM)
const Trapecio S_BAJO = {-22, -14, -14, -6};             // salida: quitar un poco (centro en -14)
const Trapecio S_MEDIO = {-6, 0, 0, 6};                  // salida: dejar el equilibrio como está (centro en 0)
const Trapecio S_ALTO = {6, 14, 14, 22};                 // salida: dar un poco más (centro en +14)
const Trapecio S_MUY_ALTO = {25, 35, 35, 45};            // salida: dar mucha potencia (centro en +35)

const Trapecio *CONJ_ERROR[3] = {&E_DEBAJO, &E_EN_PUNTO, &E_ENCIMA};       // filas de la tabla de reglas
const Trapecio *CONJ_DERIVADA[3] = {&D_BAJANDO, &D_QUIETA, &D_SUBIENDO};   // columnas de la tabla de reglas
const Trapecio *TABLA_REGLAS[3][3] = {                   // LAS 9 REGLAS. Columnas: bajando, quieta, subiendo
  {&S_MUY_ALTO, &S_MUY_ALTO, &S_MEDIO},                  // debajo: si baja o está quieta, mucha potencia; si ya sube, no tocar
  {&S_ALTO, &S_MEDIO, &S_BAJO},                          // en el punto: frena el movimiento que traiga
  {&S_MEDIO, &S_BAJO, &S_MUY_BAJO},                      // encima: si ya baja, no tocar; quieta, menos; si sube, mucho menos
};                                                       // fin de las reglas

const float SALIDA_MIN = -45.0f;                         // corrección más baja que se evalúa
const float SALIDA_MAX = 45.0f;                          // corrección más alta que se evalúa
const float SALIDA_PASO = 0.5f;                          // cada cuánto se evalúa la salida (181 puntos)

float pertenencia(const Trapecio &t, float x) {          // qué tanto pertenece x al conjunto: de 0 a 1
  if (x < t.a || x > t.d) return 0.0f;                   // fuera del conjunto: 0
  if (x >= t.b && x <= t.c) return 1.0f;                 // en la parte plana: 1
  if (x < t.b) return (x - t.a) / (t.b - t.a);           // en la rampa de subida
  return (t.d - x) / (t.d - t.c);                        // en la rampa de bajada
}

float calcularCorreccion(float error, float derivada) {  // recibe cm y cm/s, devuelve la corrección de PWM
  float fuerza[3][3];                                    // qué tanto se activa cada una de las 9 reglas
  for (int i = 0; i < 3; i++) {                          // recorre los conjuntos del error
    float muE = pertenencia(*CONJ_ERROR[i], error);      // pertenencia del error a ese conjunto
    for (int j = 0; j < 3; j++) {                        // recorre los conjuntos de la velocidad
      fuerza[i][j] = min(muE, pertenencia(*CONJ_DERIVADA[j], derivada)); // AND difuso: la menor de las dos
    }
  }

  float num = 0, den = 0;                                // numerador y denominador del centro de gravedad
  for (float x = SALIDA_MIN; x <= SALIDA_MAX + 1e-3f; x += SALIDA_PASO) { // recorre las salidas posibles, de -45 a 45
    float suma = 0;                                      // altura total de los conjuntos en este punto x
    for (int i = 0; i < 3; i++) {                        // recorre las reglas (filas)
      for (int j = 0; j < 3; j++) {                      // recorre las reglas (columnas)
        if (fuerza[i][j] <= 0) continue;                 // regla apagada: no aporta
        float mu = min(fuerza[i][j], pertenencia(*TABLA_REGLAS[i][j], x)); // recorta el conjunto de salida a la fuerza de la regla
        suma += mu;                                      // CENTRO DE SUMAS: suma los conjuntos (el centroide usaría el máximo)
      }
    }
    num += x * suma;                                     // posición por altura
    den += suma;                                         // altura total acumulada
  }
  return den > 0 ? num / den : 0.0f;                     // centro de gravedad; si ninguna regla se activó, 0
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
  Serial.printf("INICIO_PRUEBA metodo=%s setpoint=%.1f\n", "centro_sumas", setpointCM); // marca de inicio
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

void setup() {                                           // se ejecuta una vez al encender
  Serial.begin(115200);                                  // abre la comunicación con el PC
  pinMode(MOTOR_PIN, OUTPUT);                            // el pin del ventilador es salida
  aplicarPWM(0);                                         // empieza apagado
  pinMode(TRIGGER_PIN, OUTPUT);                          // el disparo del sensor es salida
  pinMode(ECHO_PIN, INPUT);                              // el eco del sensor es entrada
  digitalWrite(TRIGGER_PIN, LOW);                        // disparo en reposo
  controlActivo = calibrarFondo();                       // calibra; si sale bien, empieza a controlar solo
  Serial.println("Listo: LÓGICA DIFUSA CON CENTRO DE SUMAS"); // aviso de que terminó de arrancar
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
