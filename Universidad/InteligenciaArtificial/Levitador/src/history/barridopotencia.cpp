#include <Arduino.h>

// ============================================================
// Levitador neumatico — barrido de potencia vs. altura
// ------------------------------------------------------------
// Ventilador 12V via transistor 2N2222 (base R1=220Ω) en GPIO25 (PWM)
// Sensor ultrasonico HC-SR04: TRIGGER=GPIO4, ECHO=GPIO2
//
// Circuito:
//   ESP32 GPIO25 -> R1 220Ω -> base Q1 (2N2222)
//   Ventilador(+) -> +12V (fuente externa)
//   Ventilador(-) -> colector Q1 + diodo flyback 1N4007 en antiparalelo
//   Emisor Q1 -> GND comun (ESP32 + fuente 12V + HC-SR04)
//
// Recorre la potencia del ventilador de 0 a 100 % (de a 1 %), espera a que
// la pelota se estabilice en cada nivel y mide su ALTURA sobre el fondo del
// tubo (0 = fondo). Imprime la tabla en CSV entre INICIO_BARRIDO y
// FIN_BARRIDO para que scripts/leer_barrido.py la capture y la grafique.
//
// Zona ciega: cuando la pelota se pega arriba contra el sensor (< ~3 cm),
// el HC-SR04 no la ve y devuelve un eco de MAS ALLA del fondo. Esa lectura
// se interpreta como "pelota en el tope".
//
// El control difuso (Act_LogicaDifusa) quedo en src/history/logicadifusa.cpp.
//
// Comandos por serial:
//   'r' + Enter   -> corre el barrido de potencia (~6 min)
//   'c' + Enter   -> recalibra el fondo (apaga el ventilador y mide)
//   'p70' + Enter -> potencia fija al 70 % e imprime lecturas en vivo
//   'x' + Enter   -> apaga el ventilador
// ============================================================

#define MOTOR_PIN 25
#define ECHO_PIN 2
#define TRIGGER_PIN 4

const float TUBE_LENGTH_CM = 31.0f; // recorrido util medido de la pelota (fondo -> tope)

const int POTENCIA_MIN = 0;
const int POTENCIA_MAX = 100;
const int POTENCIA_PASO = 1; // recorre TODOS los valores de 0 a 100
const unsigned long TIEMPO_ESTABILIZACION_MS = 3000; // espera por nivel antes de medir
const int MUESTRAS_PROMEDIO = 5;
const unsigned long INTERVALO_MUESTRA_MS = 100;

// ---- Calibracion del fondo (altura 0) ----
const unsigned long TIEMPO_CAIDA_MS = 3000; // espera a que el ventilador pare y la pelota caiga
const int MUESTRAS_CALIBRACION = 20;
float distanciaFondoCM = 35.0f;             // se sobreescribe en calibrarFondo()
const float MARGEN_FONDO_CM = 3.0f;         // mas alla de fondo + margen = zona ciega (tope)

int potenciaPct = 0;
bool modoManual = false;

void aplicarPotencia(int pct) {
  pct = constrain(pct, 0, 100);
  potenciaPct = pct;
  int duty = map(pct, 0, 100, 0, 255);
  analogWrite(MOTOR_PIN, duty);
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

// Promedia varias alturas validas; si ninguna es valida devuelve -1.
// Se promedia la altura (no la distancia cruda) para que las lecturas de
// zona ciega cuenten como tope y no como un eco lejano.
float leerAlturaPromedio(int muestras, unsigned long intervaloMs) {
  float suma = 0;
  int validas = 0;

  for (int i = 0; i < muestras; i++) {
    float h = alturaDesdeDistancia(leerDistanciaCM());
    if (h >= 0) {
      suma += h;
      validas++;
    }
    delay(intervaloMs);
  }

  return validas > 0 ? suma / validas : -1;
}

// Apaga el ventilador, deja caer la pelota al fondo y toma esa distancia
// como referencia de altura 0.
bool calibrarFondo() {
  aplicarPotencia(0);
  Serial.println("Calibrando fondo: ventilador apagado, esperando que la pelota caiga...");
  delay(TIEMPO_CAIDA_MS);

  float suma = 0, minimo = 1e6, maximo = -1;
  int validas = 0;
  for (int i = 0; i < MUESTRAS_CALIBRACION; i++) {
    float d = leerDistanciaCM();
    if (d >= 0) {
      suma += d;
      validas++;
      minimo = min(minimo, d);
      maximo = max(maximo, d);
    }
    delay(INTERVALO_MUESTRA_MS);
  }

  if (validas == 0) {
    Serial.println("CALIBRACION_FALLIDA: sin eco del sensor");
    return false;
  }

  distanciaFondoCM = suma / validas;
  Serial.printf("CALIBRACION distancia_fondo=%.2f cm min=%.2f max=%.2f validas=%d/%d\n",
                distanciaFondoCM, minimo, maximo, validas, MUESTRAS_CALIBRACION);
  return true;
}

void realizarBarrido() {
  modoManual = false;
  Serial.println("INICIO_BARRIDO");
  Serial.println("potencia_pct,altura_cm");

  for (int pct = POTENCIA_MIN; pct <= POTENCIA_MAX; pct += POTENCIA_PASO) {
    aplicarPotencia(pct);
    delay(TIEMPO_ESTABILIZACION_MS); // dar tiempo a que la pelota se estabilice

    float altura = leerAlturaPromedio(MUESTRAS_PROMEDIO, INTERVALO_MUESTRA_MS);

    if (altura < 0) {
      Serial.printf("%d,NA\n", pct);
    } else {
      Serial.printf("%d,%.2f\n", pct, altura);
    }
  }

  aplicarPotencia(0); // apagar al terminar
  Serial.println("FIN_BARRIDO");
}

void setup() {
  Serial.begin(115200);

  pinMode(MOTOR_PIN, OUTPUT);
  aplicarPotencia(0);

  pinMode(TRIGGER_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  digitalWrite(TRIGGER_PIN, LOW);

  calibrarFondo();

  Serial.println();
  Serial.println("=== Levitador neumatico — barrido de potencia ===");
  Serial.println("Comandos: r barrido, c recalibrar fondo, p<pct> potencia fija, x apagar.");
}

void loop() {
  if (Serial.available() > 0) {
    String entrada = Serial.readStringUntil('\n');
    entrada.trim();
    if (entrada == "r") {
      realizarBarrido();
      return;
    }
    if (entrada == "c") {
      modoManual = false;
      calibrarFondo();
      return;
    }
    if (entrada.startsWith("p")) {
      modoManual = true;
      aplicarPotencia(entrada.substring(1).toInt());
      Serial.printf("MANUAL %d %%\n", potenciaPct);
      return;
    }
    if (entrada == "x") {
      modoManual = false;
      aplicarPotencia(0);
      Serial.println("VENTILADOR_APAGADO");
      return;
    }
  }

  if (modoManual) {
    float distancia = leerDistanciaCM();
    Serial.printf("Potencia: %d %%\tAltura: %.2f cm\tDistancia cruda: %.2f cm\n",
                  potenciaPct, alturaDesdeDistancia(distancia), distancia);
    delay(200);
  }
}
