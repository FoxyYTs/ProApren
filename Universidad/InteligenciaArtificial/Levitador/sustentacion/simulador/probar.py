#!/usr/bin/env python3
"""
Prueba en el PC, sin el ESP32, el main.cpp de una carpeta en 20 levitadores simulados.
Sirve para practicar: cambien una línea, predigan qué pasa y compárenlo con la base.

Uso (desde la carpeta simulador; necesita g++):
    python3 probar.py 1_centro_de_sumas
    python3 probar.py 2_red_neuronal
    python3 probar.py 3_q_learning                  # tabla preentrenada (m7)
    python3 probar.py 3_q_learning --entrenar 60    # aprende desde cero (m5)
    python3 probar.py 4_mixto                       # entrena 60 episodios y prueba

Es una simulación: sirve para ver la tendencia, no el valor exacto del levitador real.
"""
import argparse
import os
import subprocess
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
# error promedio, error de 60 a 120 s y sobrepico del código original
BASE = {"1_centro_de_sumas": (2.06, 1.06, 14.0), "2_red_neuronal": (1.12, 0.23, 11.7), "3_q_learning": (1.27, 0.86, 8.1),
        "3_q_learning m5": (6.31, 5.16, 15.7), "4_mixto": (0.98, 0.22, 9.3)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("carpeta", choices=sorted(k for k in BASE if " " not in k))
    p.add_argument("--entrenar", type=int, default=0, help="episodios de entrenamiento (Q-learning y mixto)")
    a = p.parse_args()
    if a.carpeta == "4_mixto" and not a.entrenar:
        a.entrenar = 60
    m5 = a.carpeta == "3_q_learning" and a.entrenar
    comandos = "x;" + ("m5;" if m5 else "") + (f"e{a.entrenar};" if a.entrenar and a.carpeta[0] in "34" else "") + "t120"
    proyecto = os.path.join(AQUI, "..", a.carpeta)
    filas = []
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "levitador")
        subprocess.run(["g++", "-O2", "-std=c++17", "-w", "-I", AQUI, "-I", os.path.join(proyecto, "include"),
                        f'-DFUENTE="{os.path.abspath(os.path.join(proyecto, "src", "main.cpp"))}"',
                        "-include", "Arduino.h", os.path.join(AQUI, "simulador.cpp"), "-o", exe], check=True)
        for semilla in range(1, 21):
            texto = subprocess.run([exe, str(semilla), comandos], capture_output=True, text=True, check=True).stdout
            prueba = texto[texto.rindex("INICIO_PRUEBA"):].splitlines()[2:]
            f = [[float(x) for x in linea.split(",")] for linea in prueba if linea.count(",") == 4]
            fin = [x for x in f if x[0] >= 60]
            filas.append((sum(abs(x[1]) for x in f) / len(f), sum(abs(x[1]) for x in fin) / len(fin),
                          max(x[1] for x in f), sum(x[3] for x in fin) / len(fin)))
    media = [sum(c) / len(c) for c in zip(*filas)]
    base = BASE[a.carpeta + (" m5" if m5 else "")]
    print(f"{'':26}{'ahora':>8}{'original':>10}")
    for nombre, x, b in zip(("Error promedio (cm)", "Error de 60 a 120 s (cm)", "Sobrepico (cm)"), media, base):
        print(f"{nombre:26}{x:8.2f}{b:10.2f}")
    print(f"{'Altura final media (cm)':26}{media[3]:8.2f}")


if __name__ == "__main__":
    main()
