#!/usr/bin/env python3
"""
Captura por serial el barrido de potencia del levitador (0-100%) que corre
el ESP32 (ver src/main.cpp) y arma una tabla potencia (%) -> altura (cm, 0 = fondo del tubo),
guardandola en un CSV.

Uso:
    python3 scripts/leer_barrido.py
    python3 scripts/leer_barrido.py --port /dev/ttyACM0 --out barrido.csv

El script abre el puerto (lo que reinicia el ESP32), espera a que termine
la calibracion del fondo, manda 'r' para lanzar el barrido y captura todo
lo que aparece entre las lineas "INICIO_BARRIDO" y "FIN_BARRIDO".
El barrido completo (0-100 %) tarda unos 6 minutos.
"""

import argparse
import csv
import sys
import time

import serial

from graficar_barrido import graficar_barrido

TUBE_LENGTH_CM = 31.0  # debe coincidir con TUBE_LENGTH_CM en src/main.cpp


def capturar_barrido(ser, timeout_s):
    filas = []
    capturando = False
    inicio = time.time()

    while time.time() - inicio < timeout_s:
        linea_raw = ser.readline()
        if not linea_raw:
            continue  # timeout de lectura de pyserial, seguir esperando

        linea = linea_raw.decode(errors="ignore").strip()
        if not linea:
            continue

        print(linea)  # eco en vivo para ver el progreso del barrido

        if linea == "INICIO_BARRIDO":
            capturando = True
            filas = []
            continue

        if linea == "FIN_BARRIDO":
            return filas

        if capturando and linea != "potencia_pct,altura_cm" and "," in linea:
            partes = linea.split(",")
            if len(partes) == 2:
                try:
                    pct = int(partes[0])
                except ValueError:
                    continue
                filas.append((pct, partes[1]))

    print("Se agoto el tiempo de espera sin ver FIN_BARRIDO.", file=sys.stderr)
    return filas


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", default="/dev/ttyACM0", help="Puerto serial del ESP32")
    parser.add_argument("--baud", type=int, default=115200, help="Baudrate")
    parser.add_argument("--out", default="barrido_potencia_distancia.csv", help="Archivo CSV de salida")
    parser.add_argument("--timeout", type=float, default=600.0, help="Segundos maximos de espera total")
    parser.add_argument("--tube-length", type=float, default=TUBE_LENGTH_CM, help="Longitud util del tubo en cm (para el grafico)")
    parser.add_argument("--plot-out", default="barrido_potencia_distancia.png", help="Archivo de imagen (PNG) del grafico")
    parser.add_argument("--pdf-out", default=None, help="Archivo PDF del grafico (por defecto: mismo nombre que --plot-out con extension .pdf)")
    parser.add_argument("--no-plot", action="store_true", help="No generar el grafico, solo la tabla/CSV")
    parser.add_argument("--show", action="store_true", help="Ademas de guardar el PNG, abrir una ventana con el grafico")
    args = parser.parse_args()

    print(f"Conectando a {args.port} @ {args.baud}...")
    with serial.Serial(args.port, args.baud, timeout=2) as ser:
        time.sleep(7)  # reset + calibracion del fondo (~5 s)
        ser.reset_input_buffer()
        ser.write(b"r\n")
        filas = capturar_barrido(ser, args.timeout)

    if not filas:
        print("No se capturaron datos.", file=sys.stderr)
        sys.exit(1)

    with open(args.out, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["potencia_pct", "altura_cm"])
        writer.writerows(filas)

    print(f"\n{len(filas)} filas guardadas en {args.out}")
    print(f"{'Potencia %':>10} | {'Altura cm':>13}")
    for pct, dist in filas:
        print(f"{pct:>10} | {dist:>13}")

    if not args.no_plot:
        graficar_barrido(filas, args.tube_length, args.plot_out,
                          "Height by Power (real data)", show=args.show, pdf_out=args.pdf_out)


if __name__ == "__main__":
    main()
