#!/usr/bin/env python3
"""
Corre en el ESP32 una prueba de respuesta del control difuso por cada metodo
de defuzzificacion (centroide, media de maximos, centro de sumas), captura
error y derivada del error contra el tiempo, guarda todo en un CSV y grafica
Error vs. Tiempo con las tres curvas y la referencia (error = 0).

Uso:
    python3 scripts/leer_error.py
    python3 scripts/leer_error.py --setpoint 15 --seconds 30
    python3 scripts/leer_error.py --from-csv error_tiempo.csv   # solo regrafica
    python3 scripts/leer_error.py --order 3 --out Datos/error_ann.csv --plot-out Datos/error_ann.png   # red neuronal
    python3 scripts/leer_error.py --order 4 --out Datos/error_lr.csv --plot-out Datos/error_lr.png     # regresion lineal
    python3 scripts/leer_error.py --order 5 --warmup 0 --out Datos/error_ql.csv --plot-out Datos/error_ql.png  # Q-learning (entrenar antes con e<n>)
    python3 scripts/leer_error.py --order 6 --warmup 0 --out Datos/error_mixto.csv --plot-out Datos/error_mixto.png  # mixto (m6 y luego e<n>)

Cada prueba arranca con la pelota en reposo en el fondo (ver pruebaRespuesta()
en src/main.cpp). Con 120 s por metodo y 30 s de calentamiento tarda ~7 minutos en total.
"""

import argparse
import csv
import math
import os
import sys
import time

import matplotlib.pyplot as plt

METODOS = [
    (0, "centroide", "Centroid", "#2b7de9"),
    (1, "media_maximos", "Mean of maximum", "#e94b3c"),
    (2, "centro_sumas", "Center of sums", "#2ca05a"),
    (3, "red_neuronal", "ANN", "#8e44ad"),
    (4, "regresion_lineal", "LR", "#e08e0b"),
    (5, "q_learning", "Q-learning", "#17a2b8"),
    (6, "mixto", "Hybrid Transformer + RL", "#e67e22"),
    (7, "q_preentrenado", "Q-learning (pretrained)", "#0b6e7d"),
]
CAMPOS = ["t_s", "error_cm", "derror_cms", "altura_cm", "pwm"]


def enviar(ser, comando):
    ser.write((comando + "\n").encode())
    time.sleep(0.3)


def capturar_prueba(ser, timeout_s):
    filas = []
    capturando = False
    inicio = time.time()

    while time.time() - inicio < timeout_s:
        linea = ser.readline().decode(errors="ignore").strip()
        if not linea:
            continue

        if linea.startswith("INICIO_PRUEBA"):
            print(linea)
            capturando = True
            filas = []
            continue

        if linea == "FIN_PRUEBA":
            return filas

        if capturando and "," in linea and not linea.startswith("t_s"):
            partes = linea.split(",")
            if len(partes) != len(CAMPOS):
                print(f"Linea descartada: {linea!r}", file=sys.stderr)
                continue
            try:
                filas.append([float(p) for p in partes])
            except ValueError:
                print(f"Linea descartada: {linea!r}", file=sys.stderr)

    print("Se agoto el tiempo de espera sin ver FIN_PRUEBA.", file=sys.stderr)
    return filas


def resumen(filas, setpoint):
    """Metricas simples por metodo para comparar en el informe."""
    errores = [f[1] for f in filas]
    t = [f[0] for f in filas]
    rmse = math.sqrt(sum(e * e for e in errores) / len(errores))
    # error medio absoluto en la segunda mitad de la prueba (regimen permanente)
    mitad = t[-1] / 2
    finales = [abs(e) for ti, e in zip(t, errores) if ti >= mitad]
    # primer instante en que la pelota entra a +-2 cm del setpoint
    llegada = next((ti for ti, e in zip(t, errores) if abs(e) <= 2.0), math.nan)
    return rmse, sum(finales) / len(finales), llegada


def graficar_error(datos, setpoint, plot_out, pdf_out=None, show=False):
    """datos: {metodo_id: [[t_s, error_cm, derror_cms, altura_cm, pwm], ...]}"""
    fig, ax = plt.subplots(figsize=(9, 5.5))

    for mid, _, etiqueta, color in METODOS:
        filas = datos.get(mid)
        if not filas:
            continue
        ax.plot([f[0] for f in filas], [f[1] for f in filas], linewidth=1.3,
                color=color, label=etiqueta)

    ax.axhline(0, color="black", linestyle="--", linewidth=1.2,
               label=f"Reference (setpoint = {setpoint:g} cm)")

    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Error (cm)")
    ax.set_title("Error vs Time")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right")

    fig.tight_layout()
    fig.savefig(plot_out, dpi=150)
    print(f"Chart saved to {plot_out}")
    if pdf_out is None:
        pdf_out = os.path.splitext(plot_out)[0] + ".pdf"
    fig.savefig(pdf_out)
    print(f"Chart saved to {pdf_out}")
    if show:
        plt.show()


def guardar_csv(datos, ruta):
    with open(ruta, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metodo"] + CAMPOS)
        for mid, nombre, _, _ in METODOS:
            for fila in datos.get(mid, []):
                w.writerow([nombre] + [f"{fila[0]:.3f}", f"{fila[1]:.2f}", f"{fila[2]:.2f}",
                                       f"{fila[3]:.2f}", int(fila[4])])
    print(f"Datos guardados en {ruta}")


def leer_csv(ruta):
    por_nombre = {nombre: mid for mid, nombre, _, _ in METODOS}
    datos = {}
    with open(ruta) as f:
        for r in csv.DictReader(f):
            datos.setdefault(por_nombre[r["metodo"]], []).append([float(r[c]) for c in CAMPOS])
    return datos


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", default="/dev/ttyACM0", help="Puerto serial del ESP32")
    parser.add_argument("--baud", type=int, default=115200, help="Baudrate")
    parser.add_argument("--setpoint", type=float, default=15.0, help="Altura objetivo en cm")
    parser.add_argument("--seconds", type=int, default=120, help="Duracion de cada prueba en segundos")
    parser.add_argument("--out", default="error_tiempo.csv", help="Archivo CSV de salida")
    parser.add_argument("--plot-out", default="error_tiempo.png", help="Archivo de imagen (PNG) del grafico")
    parser.add_argument("--pdf-out", default=None, help="Archivo PDF del grafico (por defecto: mismo nombre que --plot-out)")
    parser.add_argument("--warmup", type=int, default=30,
                        help="Segundos de una prueba de calentamiento que no se guarda (0 = sin calentamiento); "
                             "la primera prueba tras el reinicio despega tarde")
    parser.add_argument("--order", default="2,1,0",
                        help="Orden de las pruebas por id de metodo (0 centroide, 1 media de maximos, 2 centro de sumas, 3 red neuronal, 4 regresion lineal, 5 Q-learning, 6 mixto, 7 Q-learning preentrenado)")
    parser.add_argument("--from-csv", default=None, help="No usar el ESP32: regraficar desde este CSV")
    parser.add_argument("--show", action="store_true", help="Abrir una ventana con el grafico")
    args = parser.parse_args()

    if args.from_csv:
        datos = leer_csv(args.from_csv)
    else:
        import serial

        datos = {}
        print(f"Conectando a {args.port} @ {args.baud}...")
        with serial.Serial(args.port, args.baud, timeout=2) as ser:
            # reset limpio por RTS con DTR en alto (GPIO0 = 1): segun como
            # quede el adaptador, solo abrir el puerto puede dejar al ESP32
            # en modo bootloader y no responde a ningun comando
            ser.dtr = False
            ser.rts = True
            time.sleep(0.2)
            ser.rts = False
            time.sleep(7)  # arranque + calibracion del fondo (~5 s)
            ser.reset_input_buffer()
            enviar(ser, f"s{args.setpoint:g}")
            if args.warmup > 0:
                print(f"Calentamiento ({args.warmup} s, no se guarda)...")
                enviar(ser, "m0")
                ser.reset_input_buffer()
                enviar(ser, f"t{args.warmup}")
                capturar_prueba(ser, args.warmup + 30)
            nombres = {mid: nombre for mid, nombre, _, _ in METODOS}
            for mid in [int(x) for x in args.order.split(",")]:
                nombre = nombres[mid]
                enviar(ser, f"m{mid}")
                ser.reset_input_buffer()
                enviar(ser, f"t{args.seconds}")
                filas = capturar_prueba(ser, args.seconds + 30)
                if not filas:
                    print(f"Sin datos para {nombre}.", file=sys.stderr)
                    sys.exit(1)
                datos[mid] = filas
                print(f"  {nombre}: {len(filas)} muestras")
        guardar_csv(datos, args.out)

    print(f"\n{'Metodo':<16} | {'RMSE cm':>8} | {'|e| 2a mitad':>12} | {'llega a ±2 cm':>13}")
    for mid, nombre, _, _ in METODOS:
        if mid in datos:
            rmse, final, llegada = resumen(datos[mid], args.setpoint)
            print(f"{nombre:<16} | {rmse:>8.2f} | {final:>12.2f} | {llegada:>11.2f} s")

    graficar_error(datos, args.setpoint, args.plot_out, args.pdf_out, args.show)


if __name__ == "__main__":
    main()
