// Ejemplo del profesor (led_toggle) adaptado al ESP32-CAM AI Thinker
#include <Arduino.h>
#include <micro_ros_platformio.h>
#include <rcl/rcl.h>
#include <rclc/rclc.h>
#include <rclc/executor.h>
#include <std_msgs/msg/char.h>
#include "secrets.h"

#define RCCHECK(fn) { rcl_ret_t rc = fn; if (rc != RCL_RET_OK) { \
    Serial.printf("Fallo en linea %d: %d\n", __LINE__, (int)rc); while (1) delay(100); } }

// El ESP32-CAM no tiene LED en GPIO13: el rojo del reverso es GPIO33, activo en bajo
#define LED_PIN 33
#define FLASH_PIN 4         // LED flash blanco, activo en alto
#define ON_MS 1000
unsigned long off_at = 0;  // 0 = LEDs apagados

rcl_node_t node;
rcl_subscription_t sub_led;
rcl_publisher_t pub_response;
rclc_support_t support;
rclc_executor_t executor;
std_msgs__msg__Char msg;

void encender(bool flash, bool rojo) {
  digitalWrite(FLASH_PIN, flash ? HIGH : LOW);
  digitalWrite(LED_PIN, rojo ? LOW : HIGH);
  off_at = millis() + ON_MS;  // se apagan en loop() para no bloquear el executor
}

// 'b' = baño (flash), 'd' = dormitorio (rojo), 's' = sala (los dos)
void led_toggle_CBK(const void *msg_in) {
  const std_msgs__msg__Char *m = (const std_msgs__msg__Char *)msg_in;
  switch (m->data) {
    case 'b': encender(true, false); break;
    case 'd': encender(false, true); break;
    case 's': encender(true, true); break;
    default: return;
  }
  std_msgs__msg__Char resp;
  resp.data = m->data;
  rcl_publish(&pub_response, &resp, NULL);
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, HIGH);  // apagado
  pinMode(FLASH_PIN, OUTPUT);
  digitalWrite(FLASH_PIN, LOW);

  // Conecta WiFi y configura el transporte UDP hacia el agente
  set_microros_wifi_transports(WIFI_SSID, WIFI_PASS, AGENT_IP, AGENT_PORT);
  Serial.printf("WiFi OK, IP %s. Esperando agente...\n", WiFi.localIP().toString().c_str());
  while (rmw_uros_ping_agent(1000, 1) != RMW_RET_OK) {
    digitalWrite(LED_PIN, !digitalRead(LED_PIN));  // parpadeo = sin agente
  }
  digitalWrite(LED_PIN, HIGH);
  Serial.println("Agente detectado");

  rcl_allocator_t allocator = rcl_get_default_allocator();
  RCCHECK(rclc_support_init(&support, 0, NULL, &allocator));
  RCCHECK(rclc_node_init_default(&node, "led_toggle_node", "", &support));
  RCCHECK(rclc_subscription_init_default(&sub_led, &node,
      ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Char), "led_toggle"));
  RCCHECK(rclc_publisher_init_default(&pub_response, &node,
      ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Char), "arduino_response"));
  RCCHECK(rclc_executor_init(&executor, &support.context, 1, &allocator));
  RCCHECK(rclc_executor_add_subscription(&executor, &sub_led, &msg, &led_toggle_CBK, ON_NEW_DATA));
  Serial.println("Setup completo");
}

void loop() {
  rclc_executor_spin_some(&executor, RCL_MS_TO_NS(100));
  if (off_at && (long)(millis() - off_at) >= 0) {
    digitalWrite(FLASH_PIN, LOW);
    digitalWrite(LED_PIN, HIGH);
    off_at = 0;
  }
  delay(10);
}
