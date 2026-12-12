#!/usr/bin/env bash
# Compila el paquete y corre el agente LLM dentro de ros:humble.
# Uso: GROQ_API_KEY=gsk_... ./agente.sh
set -e
cd "$(dirname "$0")"
docker run -it --rm --net=host -e GROQ_API_KEY -e GROQ_MODEL -e HOME=/tmp \
  --user "$(id -u):$(id -g)" -v "$PWD/ros2_ws:/ws" -w /ws ros:humble \
  bash -c 'source /opt/ros/humble/setup.bash && colcon build --symlink-install >/dev/null && source install/setup.bash && ros2 run agente_casa agente'
