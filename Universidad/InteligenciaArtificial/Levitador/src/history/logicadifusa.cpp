#include <Arduino.h>
#include <Fuzzy.h>

// ============================================================
// Levitador neumático — barrido de potencia + control difuso
// ------------------------------------------------------------
// Ventilador 12V vía transistor 2N2222 (base R1=220Ω) en GPIO25 (PWM)
// Sensor ultrasonico HC-SR04: TRIGGER=GPIO4, ECHO=GPIO2
//
// Circuito:
//   ESP32 GPIO25 -> R1 220Ω -> base Q1 (2N2222)
//   Ventilador(+) -> +12V (fuente externa)
//   Ventilador(-) -> colector Q1 + diodo flyback 1N4007 en antiparalelo
//   Emisor Q1 -> GND comun (ESP32 + fuente 12V + HC-SR04)
//
// Medida: ALTURA de la pelota sobre el fondo del tubo (0 = fondo, crece
// hacia el sensor). Se calcula como distanciaFondoCM - distancia_cruda,
// donde distanciaFondoCM es lo que lee el sensor con la pelota en reposo
// en el fondo (ventilador apagado). Asi se cancela cualquier offset fijo
// del montaje del sensor. Se calibra solo al arrancar.
//
// Zona ciega: cuando la pelota se pega arriba contra el sensor (< ~3 cm),
// el HC-SR04 no la ve y devuelve un eco de MAS ALLA del fondo (45-56 cm
// medidos). Esa lectura se interpreta como "pelota en el tope".
// Pendiente: alejar el sensor 2-3 cm del tope del tubo.
//
// Comandos por serial:
//   'c' + Enter -> recalibra el fondo (apaga el ventilador y mide)
//   's15' + Enter -> cambia la altura objetivo (setpoint) a 15 cm
//   'e150' + Enter -> cambia el PWM de equilibrio (0-255) del control
//   'x' + Enter -> detiene el control y apaga el ventilador
//   'g' + Enter -> reanuda el control difuso
//   'p70' + Enter -> modo manual: potencia fija al 70 % e imprime lecturas
//   'r' + Enter -> corre el barrido de potencia (tabla potencia -> altura,
//                  para scripts/leer_barrido.py)
//   Por defecto -> control difuso continuo (basado en el ejemplo del
//                  profesor para Act_LogicaDifusa, ver
//                  Universidad/Inteligencia-Artificial/Fuzzy-Arduino-Control-Ventilador.md
//                  en el vault de Obsidian)
//
// Datos del barrido real (sensor en la posicion actual):
//   0-63 %  -> la pelota no despega
//   ~60 %   -> sube muy despacio
//   64-67 % -> sube hasta el tope
//   >= 66 % -> pegada arriba (zona ciega)
// El rango util de potencia es muy estrecho, por eso la salida difusa es
// una CORRECCION alrededor de pwmEquilibrio, no un PWM absoluto.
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

// ---- Control difuso ----
// Entradas: error = altura - setpoint (cm, positivo = pelota por encima)
//           velocidad de la pelota (cm/s, positivo = subiendo)
// Salida:   correccion de PWM alrededor de pwmEquilibrio
const unsigned long INTERVALO_CONTROL_MS = 60; // el HC-SR04 necesita ~60 ms entre disparos
const float ALFA_VELOCIDAD = 0.5f;             // filtro exponencial de la velocidad
float setpointCM = 15.0f;  // altura objetivo, cambiable por serial con 's<cm>'
int pwmEquilibrio = 152;   // ~60 % (barrido real), cambiable por serial con 'e<pwm>'
// Accion integral: el equilibrio real cambia entre corridas (calentamiento
// del ventilador, voltaje, donde queda la pelota), asi que se ajusta solo.
const float KI_EQUILIBRIO = 0.4f;        // PWM por (cm * s) de error
const float EQUILIBRIO_MIN = 130.0f;
const float EQUILIBRIO_MAX = 185.0f;
float equilibrioAjustado = 152.0f;
bool controlActivo = true;
bool modoManual = false;

int potenciaPct = 0;
Fuzzy *fuzzy = new Fuzzy();

// Estado del lazo de control
float historialAltura[3] = {0, 0, 0};
int historialN = 0;
float alturaPrevia = -1;
float velocidadFiltrada = 0;
unsigned long ultimoControlMs = 0;
unsigned long ultimaAlturaMs = 0;

void aplicarPotencia(int pct) {
  pct = constrain(pct, 0, 100);
  potenciaPct = pct;
  int duty = map(pct, 0, 100, 0, 255);
  analogWrite(MOTOR_PIN, duty);
}

// Aplica un duty cycle PWM (0-255) directo, para la salida del control difuso
void aplicarPWM(int duty) {
  duty = constrain(duty, 0, 255);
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
    float h = alturaDesdeDistancia(leerDistleerDistanciaCManciaCM());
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

// Arma el sistema difuso tipo PD: 2 entradas (error, velocidad),
// 1 salida (correccion de PWM), 9 reglas.
void configurarFuzzy() {
  // ---- Entrada 1: error = altura - setpoint (cm) ----
  FuzzyInput *error = new FuzzyInput(1);
  FuzzySet *debajo = new FuzzySet(-40, -40, -8, -2); // pelota por debajo del setpoint
  FuzzySet *enPunto = new FuzzySet(-4, 0, 0, 4);     // pelota en el setpoint
  FuzzySet *encima = new FuzzySet(2, 8, 40, 40);     // pelota por encima del setpoint
  error->addFuzzySet(debajo);
  error->addFuzzySet(enPunto);
  error->addFuzzySet(encima);
  fuzzy->addFuzzyInput(error);

  // ---- Entrada 2: velocidad de la pelota (cm/s) ----
  FuzzyInput *velocidad = new FuzzyInput(2);
  FuzzySet *bajando = new FuzzySet(-400, -400, -25, -5);
  FuzzySet *quieta = new FuzzySet(-10, 0, 0, 10);
  FuzzySet *subiendo = new FuzzySet(5, 25, 400, 400);
  velocidad->addFuzzySet(bajando);
  velocidad->addFuzzySet(quieta);
  velocidad->addFuzzySet(subiendo);
  fuzzy->addFuzzyInput(velocidad);

  // ---- Salida: correccion de PWM sobre pwmEquilibrio ----
  FuzzyOutput *correccion = new FuzzyOutput(1);
  FuzzySet *muyBajo = new FuzzySet(-45, -35, -35, -25);
  FuzzySet *bajo = new FuzzySet(-22, -14, -14, -6);
  FuzzySet *medio = new FuzzySet(-6, 0, 0, 6);
  FuzzySet *alto = new FuzzySet(6, 14, 14, 22);
  FuzzySet *muyAlto = new FuzzySet(25, 35, 35, 45);
  correccion->addFuzzySet(muyBajo);
  correccion->addFuzzySet(bajo);
  correccion->addFuzzySet(medio);
  correccion->addFuzzySet(alto);
  correccion->addFuzzySet(muyAlto);
  fuzzy->addFuzzyOutput(correccion);

  // ---- Reglas: tabla error x velocidad ----
  //                 bajando    quieta   subiendo
  //   debajo        muyAlto    muyAlto  medio
  //   enPunto       alto       medio    bajo
  //   encima        medio      bajo     muyBajo
  FuzzySet *filas[3] = {debajo, enPunto, encima};
  FuzzySet *columnas[3] = {bajando, quieta, subiendo};
  FuzzySet *tabla[3][3] = {
    {muyAlto, muyAlto, medio}, // quieta abajo necesita empuje extra para despegar
    {alto, medio, bajo},
    {medio, bajo, muyBajo},
  };
  int id = 1;
  for (int i = 0; i < 3; i++) {
    for (int j = 0; j < 3; j++) {
      FuzzyRuleAntecedent *si = new FuzzyRuleAntecedent();
      si->joinWithAND(filas[i], columnas[j]);
      FuzzyRuleConsequent *entonces = new FuzzyRuleConsequent();
      entonces->addOutput(tabla[i][j]);
      fuzzy->addFuzzyRule(new FuzzyRule(id++, si, entonces));
    }
  }
}

// Mediana de 3, para descartar lecturas sueltas del ultrasonido
float mediana3(float a, float b, float c) {
  return max(min(a, b), min(max(a, b), c));
}

void reiniciarEstadoControl() {
  historialN = 0;
  alturaPrevia = -1;
  equilibrioAjustado = pwmEquilibrio;
  velocidadFiltrada = 0;
}

// Un paso del lazo de control difuso: mide, infiere, aplica PWM.
// Devuelve false si no hubo eco (no toca el PWM).
bool pasoControlDifuso() {
  unsigned long ahora = millis();
  ultimoControlMs = ahora; // respetar el intervalo aunque no haya eco
  float distancia = leerDistanciaCM();
  float lectura = alturaDesdeDistancia(distancia);
  if (lectura < 0) return false;

  historialAltura[historialN % 3] = lectura;
  historialN++;
  float altura = historialN >= 3
      ? mediana3(historialAltura[0], historialAltura[1], historialAltura[2])
      : lectura;

  float error = altura - setpointCM;

  if (alturaPrevia >= 0) {
    float dt = (ahora - ultimaAlturaMs) / 1000.0f;
    float velocidad = (altura - alturaPrevia) / dt;
    velocidadFiltrada = ALFA_VELOCIDAD * velocidad + (1 - ALFA_VELOCIDAD) * velocidadFiltrada;
    equilibrioAjustado = constrain(equilibrioAjustado - KI_EQUILIBRIO * error * dt,
                                   EQUILIBRIO_MIN, EQUILIBRIO_MAX);
  }
  alturaPrevia = altura;
  ultimaAlturaMs = ahora;

  fuzzy->setInput(1, error);
  fuzzy->setInput(2, velocidadFiltrada);
  fuzzy->fuzzify();
  float correccion = fuzzy->defuzzify(1);
  int pwm = constrain((int)(equilibrioAjustado + correccion), 0, 255);

  aplicarPWM(pwm);

  Serial.printf("t=%lu\tSP=%.1f\tAltura=%.2f\tError=%+.2f\tVel=%+.1f\tPWM=%d\tCruda=%.2f\tEq=%.1f\n",
                ahora, setpointCM, altura, error, velocidadFiltrada, pwm, distancia, equilibrioAjustado);
  return true;
}

void realizarBarrido() {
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
  controlActivo = false; // no reanudar el control solo; usar 'g'
  Serial.println("FIN_BARRIDO");
}

void setup() {
  Serial.begin(115200);

  pinMode(MOTOR_PIN, OUTPUT);
  aplicarPotencia(0);

  pinMode(TRIGGER_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  digitalWrite(TRIGGER_PIN, LOW);

  configurarFuzzy();
  calibrarFondo();

  Serial.println();
  Serial.println("=== Levitador neumatico — control difuso ===");
  Serial.println("Comandos: s<cm> setpoint, e<pwm> equilibrio, x detener, g reanudar,");
  Serial.println("          p<pct> potencia fija, c recalibrar fondo, r barrido.");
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
      calibrarFondo();
      reiniciarEstadoControl();
      return;
    }
    if (entrada.startsWith("p")) {
      controlActivo = false;
      modoManual = true;
      aplicarPotencia(entrada.substring(1).toInt());
      Serial.printf("MANUAL %d %%\n", potenciaPct);
      return;
    }
    if (entrada == "x") {
      modoManual = false;
      controlActivo = false;
      aplicarPotencia(0);
      Serial.println("CONTROL_DETENIDO");
      return;
    }
    if (entrada == "g") {
      modoManual = false;
      controlActivo = true;
      reiniciarEstadoControl();
      Serial.println("CONTROL_ACTIVO");
      return;
    }
    if (entrada.startsWith("s")) {
      setpointCM = constrain(entrada.substring(1).toFloat(), 0.0f, TUBE_LENGTH_CM);
      Serial.printf("SETPOINT %.1f cm\n", setpointCM);
      return;
    }
    if (entrada.startsWith("e")) {
      pwmEquilibrio = constrain(entrada.substring(1).toInt(), 0, 255);
      equilibrioAjustado = pwmEquilibrio;
      Serial.printf("PWM_EQUILIBRIO %d\n", pwmEquilibrio);
      return;
    }
  }

  if (modoManual) {
    float distancia = leerDistanciaCM();
    Serial.printf("Potencia: %d %%\tAltura: %.2f cm\tDistancia cruda: %.2f cm\n",
                  potenciaPct, alturaDesdeDistancia(distancia), distancia);
    delay(200);
    return;
  }
  if (!controlActivo) return;

  if (millis() - ultimoControlMs >= INTERVALO_CONTROL_MS) {
    pasoControlDifuso();
  }
}
