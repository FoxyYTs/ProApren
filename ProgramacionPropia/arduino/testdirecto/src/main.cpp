#include <SPI.h>
#include <RF24.h>

// Pines CE y CSN para el ESP32 (Bus HSPI)
#define CE_PIN 16
#define CSN_PIN 15

RF24 radio(CE_PIN, CSN_PIN);

// Banda de Bluetooth: 2402 MHz a 2480 MHz -> canales 2 a 80 del NRF (2400 + ch MHz).
// Escaneamos 79 canales empezando en el canal 2.
const uint8_t CANAL_INICIAL = 2;
const uint8_t NUM_CANALES = 79;
const int REPETICIONES = 100; // muestras por barrido (0-100 -> se imprime en hex 0-F)

uint8_t valores[NUM_CANALES];

void setup() {
  Serial.begin(115200);

  Serial.println("\nIniciando NRF24L01 (Modo Bluetooth Sweep / Escaner de espectro)...");

  // Inicializar SPI y Radio
  SPI.begin(14, 12, 13, 15); // SCK, MISO, MOSI, SS(CSN)
  if (!radio.begin()) {
    Serial.println("Fallo al iniciar el NRF24L01! Revisa el cableado y el condensador.");
    while (1);
  }

  // Configuracion para escaneo pasivo de RF
  radio.setAutoAck(false);   // sin ACK automatico
  radio.setDataRate(RF24_1MBPS);
  radio.setPALevel(RF24_PA_MIN);
  radio.stopListening();     // asegura estado conocido
  radio.startListening();
  radio.stopListening();

  // Cabecera: numeros de canal (dos digitos hex, leidos en vertical)
  Serial.print("Canales ");
  Serial.print(CANAL_INICIAL);
  Serial.print(" a ");
  Serial.println(CANAL_INICIAL + NUM_CANALES - 1);

  for (uint8_t i = 0; i < NUM_CANALES; i++) {
    Serial.print((CANAL_INICIAL + i) >> 4, HEX); // decena hex
  }
  Serial.println();
  for (uint8_t i = 0; i < NUM_CANALES; i++) {
    Serial.print((CANAL_INICIAL + i) & 0xF, HEX); // unidad hex
  }
  Serial.println("\n");
}

void loop() {
  // Reiniciar acumuladores
  memset(valores, 0, sizeof(valores));

  // Barrer cada canal 'REPETICIONES' veces
  int reps = REPETICIONES;
  while (reps--) {
    for (uint8_t i = 0; i < NUM_CANALES; i++) {
      radio.setChannel(CANAL_INICIAL + i);

      radio.startListening();
      delayMicroseconds(130); // tiempo minimo para asentar el RPD
      radio.stopListening();

      // testRPD(): true si detecto senal > -64 dBm en ese canal (NRF24L01+)
      if (radio.testRPD()) {
        valores[i]++;
      }
    }
  }

  // Imprimir una linea: cada columna = actividad del canal (0 = nada, F = maximo)
  for (uint8_t i = 0; i < NUM_CANALES; i++) {
    int nivel = valores[i];
    if (nivel > 0xF) nivel = 0xF;
    Serial.print(nivel, HEX);
  }
  Serial.println();
}
