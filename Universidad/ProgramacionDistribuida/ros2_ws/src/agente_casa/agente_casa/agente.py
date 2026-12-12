import json
import os
import urllib.error
import urllib.request

import rclpy
from rclpy.node import Node
from std_msgs.msg import Char

GROQ_URL = 'https://api.groq.com/openai/v1/chat/completions'
MODELO = os.environ.get('GROQ_MODEL', 'llama-3.3-70b-versatile')

# Lugar -> carácter que entiende el ESP32 (b = flash, d = LED rojo, s = los dos)
LUGARES = {'bano': 'b', 'dormitorio': 'd', 'sala': 's'}

PROMPT = (
    'Eres el asistente de una casa con tres lugares: bano, dormitorio y sala. '
    'El usuario te dice lo que va a hacer y tú decides a qué lugar va. '
    'bano: aseo e higiene (ducharse, cepillarse, lavarse, ir al inodoro, maquillarse). '
    'dormitorio: dormir, descansar en la cama, cambiarse de ropa, tomar una siesta. '
    'sala: ver televisión, recibir visitas, sentarse en el sofá, jugar videojuegos. '
    'Responde SOLO con una palabra: bano, dormitorio, sala o ninguno.'
)


def a_caracter(respuesta):
    """Convierte la respuesta del LLM en el carácter del ESP32, o None si no es un lugar válido."""
    palabra = respuesta.strip().lower().strip('.!"\' ').replace('ñ', 'n')
    return LUGARES.get(palabra)


def clasificar(texto, api_key):
    cuerpo = json.dumps({
        'model': MODELO,
        'temperature': 0,
        'max_tokens': 5,
        'messages': [
            {'role': 'system', 'content': PROMPT},
            {'role': 'user', 'content': texto},
        ],
    }).encode()
    peticion = urllib.request.Request(GROQ_URL, cuerpo, {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
        # Groq (Cloudflare) rechaza con 403 el User-Agent por defecto de urllib
        'User-Agent': 'agente-casa/0.1',
    })
    with urllib.request.urlopen(peticion, timeout=15) as r:
        return json.load(r)['choices'][0]['message']['content']


class AgenteCasa(Node):
    def __init__(self):
        super().__init__('agente_casa')
        self.publisher_ = self.create_publisher(Char, 'led_toggle', 10)

    def publicar(self, caracter):
        msg = Char()
        msg.data = ord(caracter)
        self.publisher_.publish(msg)


def main(args=None):
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        raise SystemExit('Falta la variable de entorno GROQ_API_KEY')

    rclpy.init(args=args)
    nodo = AgenteCasa()
    try:
        while rclpy.ok():
            texto = input('¿Qué vas a hacer? (o "exit" para salir): ').strip()
            if texto.lower() == 'exit':
                break
            if not texto:
                continue
            try:
                respuesta = clasificar(texto, api_key)
            except urllib.error.HTTPError as e:
                nodo.get_logger().error(f'Groq respondió {e.code}: {e.read().decode(errors="replace")}')
                continue
            except (urllib.error.URLError, TimeoutError) as e:
                nodo.get_logger().error(f'No se pudo contactar a Groq: {e}')
                continue
            caracter = a_caracter(respuesta)
            if caracter is None:
                nodo.get_logger().warn(f'No reconocí un lugar (LLM dijo: {respuesta!r})')
                continue
            nodo.publicar(caracter)
            nodo.get_logger().info(f'Vas a: {respuesta.strip()} -> publiqué {caracter!r} en /led_toggle')
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
