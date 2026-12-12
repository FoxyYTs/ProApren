# esp32-ros — ESP32-CAM + micro-ROS + agente LLM

Actividad de Programación Distribuida y Paralela (ING01206). Material base del profesor: `~/sp32ros.pptx.pdf`, `~/Guia de instalacion II.pdf` y `~/PlatformIO/Projects/Test/texto.txt`.

Un agente LLM (Groq) recibe una frase libre ("me voy a acostar", "voy a ducharme"...), decide a qué lugar de la casa va la persona y lo publica en ROS 2. El ESP32-CAM lo representa con sus LEDs:

| Lugar | Carácter en `/led_toggle` | ESP32-CAM |
|---|---|---|
| Baño | `b` | Flash (GPIO4) 1 s |
| Dormitorio | `d` | LED rojo (GPIO33) 1 s |
| Sala | `s` | Los dos, 1 s |

```
input() → agente_casa (ROS 2, Docker ros:humble) → Groq → 'b'/'d'/'s' en /led_toggle
       → micro-ros-agent (Docker, UDP 8888) → ESP32-CAM (micro-ROS por WiFi) → LEDs
       ← /arduino_response (eco del carácter)
```

## Estructura

| Ruta | Qué es |
|---|---|
| `platformio.ini` | ESP32-CAM AI Thinker + `micro_ros_platformio` (humble, transporte wifi) |
| `src/main.cpp` | Nodo micro-ROS `led_toggle_node`: suscribe `/led_toggle`, publica `/arduino_response` |
| `include/secrets.h` | WiFi e IP del agente (**en .gitignore**, no subir) |
| `ros2_ws/src/agente_casa/` | Paquete ROS 2 (ament_python) con el nodo `agente` |
| `agente.sh` | Compila y ejecuta `agente_casa` dentro de `ros:humble` |

## Requisitos

- Docker con las imágenes `microros/micro-ros-agent:humble` y `ros:humble`
- PlatformIO (`~/.platformio/penv/bin/pio`)
- API key de Groq (console.groq.com → API Keys)
- ESP32 y PC en la **misma red 2.4 GHz** (se usó el hotspot del celular)

## Paso a paso

1. **Configurar** `include/secrets.h`: SSID, contraseña y la IP del PC donde corre el agente (`ip -br -4 a show wlo1`), escrita con comas: `AGENT_IP(10, 67, 6, 228)`.
2. **Abrir el firewall** (Omarchy trae ufw con política DROP):
   ```bash
   sudo ufw allow from 10.67.6.0/24 to any port 8888 proto udp
   ```
3. **Subir el firmware** (cerrar antes cualquier monitor serial abierto):
   ```bash
   ~/.platformio/penv/bin/pio run -t upload -t monitor
   ```
   Esperado: `WiFi OK, IP ... Esperando agente...` (LED rojo parpadeando).
4. **Agente micro-ROS** (terminal 2):
   ```bash
   docker run -it --rm --net=host microros/micro-ros-agent:humble udp4 --port 8888 -v6
   ```
   Esperado: `session established` en el agente y `Setup completo` en el monitor.
5. **Agente LLM** (terminal 3):
   ```bash
   GROQ_API_KEY=gsk_... ./agente.sh
   ```
   Escribir una frase y ver el LED correspondiente. Cambiar de modelo: `GROQ_MODEL=<modelo> GROQ_API_KEY=... ./agente.sh`.
6. Opcional, ver la respuesta del ESP32 o publicar a mano:
   ```bash
   docker run -it --rm --net=host ros:humble ros2 topic echo /arduino_response
   docker run -it --rm --net=host ros:humble ros2 topic pub -1 /led_toggle std_msgs/msg/Char "{data: 98}"   # 'b'
   ```

## Diferencias con el código del profesor

- LED en **GPIO33** (activo en bajo), no GPIO13: el ESP32-CAM no tiene LED en el 13.
- `set_microros_wifi_transports` recibe `AGENT_IP`; el ejemplo de Arduino pasaba `"192.168.1.100"` fijo e ignoraba `agent_ip`.
- Espera al agente con `rmw_uros_ping_agent` y `RCCHECK` (tomados del ejemplo `/cmd_vel` del profesor).
- Los LEDs se apagan en `loop()` con `millis()`, no con `delay()` en el callback, para no bloquear el executor.
- En Linux el agente corre con `--net=host`; la regla `New-NetFirewallRule` de Windows equivale aquí a `ufw allow`.

## Problemas encontrados

| Síntoma | Causa | Solución |
|---|---|---|
| El agente dice `running...` y nunca `session established` | ufw descarta el UDP 8888 entrante | `ufw allow` del paso 2 |
| Con el agente en otro PC no conecta, aunque el celular muestra el ESP32 conectado | La IP del agente está fija en `secrets.h` | Poner la IP de ese PC y volver a subir el firmware |
| `topic echo`: *does not appear to be published yet* | El ESP32 aún no se conectó al agente | Normal hasta `session established` |
| La subida falla, puerto ocupado | Monitor serial abierto | Cerrarlo antes de `upload` |

- El cable USB solo alimenta al ESP32; la comunicación siempre va por WiFi a `AGENT_IP`.
- Con `ros2 topic pub` desde **otro** PC hay que abrir también DDS (`ufw allow ... port 7400:7500 proto udp`). En Docker Desktop (Windows) `--net=host` no sirve para DDS entre máquinas.
- Si la placa se reinicia al prender el flash es alimentación (brownout), no código: condensador de 470 µF entre 5V y GND.

## Pruebas

- Firmware: `pio run` compila (RAM ~20 %, flash ~26 %).
- `ros2_ws/src/agente_casa/test/test_lugares.py`: valida que solo `bano`/`dormitorio`/`sala` produzcan carácter.
- Probado en placa (22-oct-2026): flash con 'r' y conexión vía hotspot. El flujo completo con Groq quedó listo pero pendiente de probar con API key.
