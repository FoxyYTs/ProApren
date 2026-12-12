# docker-ros

ROS2 (rolling) con Docker, tal como en `docker.pdf` (pág. 36).

## Descargar la imagen

```bash
docker pull osrf/ros:rolling-desktop
```

## Correr la imagen en modo interactivo

```bash
docker run -it osrf/ros:rolling-desktop
```

Dentro del contenedor, tu mejor amigo es el comando `ros2`:

```bash
ros2 --help

ros2 pkg list
# (verás una lista de paquetes)

ros2 pkg executables
# (verás una lista de <paquete> <ejecutable>)
```

Ejemplo mínimo con 2 nodos en C++ (1 suscriptor `listener`, 1 publicador
`talker`) del paquete `demo_nodes_cpp`, en este mismo contenedor:

```bash
ros2 run demo_nodes_cpp listener &
ros2 run demo_nodes_cpp talker
```

## Correr dos nodos en dos contenedores Docker separados

Abre una terminal. Corre la imagen en modo interactivo y lanza un
publicador de topic (ejecutable `talker` del paquete `demo_nodes_cpp`)
con `ros2 run`:

```bash
docker run -it --rm osrf/ros:rolling-desktop ros2 run demo_nodes_cpp talker
```

Abre una segunda terminal. Corre la imagen en modo interactivo y lanza un
suscriptor de topic (ejecutable `listener`) con `ros2 run`:

```bash
docker run -it --rm osrf/ros:rolling-desktop ros2 run demo_nodes_cpp listener
```
