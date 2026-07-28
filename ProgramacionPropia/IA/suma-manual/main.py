#!/usr/bin/env python3
"""
Red neuronal que aprende a sumar dos números.

Arquitectura : 2 → 4 (ReLU) → 1
Pérdida      : MSE  (error cuadrático medio)
Aprendizaje  : descenso de gradiente con backpropagation
"""

import numpy as np
import os

ARCHIVO = "pesos_guardados.npz"


# ── Red neuronal ───────────────────────────────────────────────────────────────

class Red:
    def __init__(self):
        # Inicialización de He: buenos valores iniciales para ReLU
        self.W1 = np.random.randn(2, 4) * np.sqrt(2 / 2)   # (2, 4)
        self.b1 = np.zeros(4)                                # (4,)
        self.W2 = np.random.randn(4, 1) * np.sqrt(2 / 4)   # (4, 1)
        self.b2 = np.zeros(1)                                # (1,)

    # ── Activación ────────────────────────────────────────────────────────────

    def _relu(self, x):
        return np.maximum(0, x)

    def _relu_grad(self, x):
        return (x > 0).astype(float)

    # ── Pasada hacia adelante (forward pass) ──────────────────────────────────

    def predecir(self, x):
        self._z1 = x @ self.W1 + self.b1      # suma ponderada capa oculta
        self._a1 = self._relu(self._z1)        # activación ReLU
        self._z2 = self._a1 @ self.W2 + self.b2  # suma ponderada salida
        return self._z2                        # sin activación (regresión)

    # ── Pasada hacia atrás (backpropagation) ──────────────────────────────────

    def _retropropagar(self, x, y_pred, y_true, lr):
        n = x.shape[0]

        # Gradiente de MSE respecto a la salida
        dz2 = 2 * (y_pred - y_true) / n        # (n, 1)

        # Gradientes capa de salida
        dW2 = self._a1.T @ dz2                 # (4, 1)
        db2 = dz2.sum(axis=0)                  # (1,)

        # Gradientes capa oculta
        da1 = dz2 @ self.W2.T                  # (n, 4)
        dz1 = da1 * self._relu_grad(self._z1)  # (n, 4)
        dW1 = x.T @ dz1                        # (2, 4)
        db1 = dz1.sum(axis=0)                  # (4,)

        # Actualizar pesos
        self.W1 -= lr * dW1
        self.b1 -= lr * db1
        self.W2 -= lr * dW2
        self.b2 -= lr * db2

    # ── Entrenamiento por época ────────────────────────────────────────────────

    def entrenar_epoca(self, pares, lr=0.001, batch_size=32):
        np.random.shuffle(pares)
        perdida_total = 0
        n_batches = 0
        for i in range(0, len(pares), batch_size):
            batch  = pares[i : i + batch_size]
            x      = batch[:, :2]
            y      = batch[:, 2:3]
            y_pred = self.predecir(x)
            perdida_total += np.mean((y_pred - y) ** 2)
            self._retropropagar(x, y_pred, y, lr)
            n_batches += 1
        return perdida_total / n_batches

    # ── Guardado / carga ───────────────────────────────────────────────────────

    def guardar(self, archivo):
        np.savez(archivo, W1=self.W1, b1=self.b1, W2=self.W2, b2=self.b2)

    def cargar(self, archivo):
        datos = np.load(archivo)
        self.W1 = datos["W1"]
        self.b1 = datos["b1"]
        self.W2 = datos["W2"]
        self.b2 = datos["b2"]


# ── Generador de datos ─────────────────────────────────────────────────────────

def generar_datos(n=5000, maximo=10.0):
    a    = np.random.uniform(0, maximo, n)
    b    = np.random.uniform(0, maximo, n)
    suma = a + b
    return np.stack([a, b, suma], axis=1)   # (n, 3)


# ── Visualización de pesos ─────────────────────────────────────────────────────

def mostrar_pesos(red):
    print("\n── W1  pesos de entrada → capa oculta  (2 × 4) ──")
    print("              neurona_0    neurona_1    neurona_2    neurona_3")
    etiquetas = ["  entrada_a", "  entrada_b"]
    for i, fila in enumerate(red.W1):
        print(etiquetas[i] + "  " + "    ".join(f"{v:+.4f}" for v in fila))

    print("\n── b1  sesgos capa oculta  (4,) ──")
    print("  " + "    ".join(f"n{i}: {v:+.4f}" for i, v in enumerate(red.b1)))

    print("\n── W2  pesos capa oculta → salida  (4 × 1) ──")
    for i, fila in enumerate(red.W2):
        print(f"  neurona_{i}  →  salida:  {fila[0]:+.4f}")

    print("\n── b2  sesgo salida  (1,) ──")
    print(f"  {red.b2[0]:+.4f}")


# ── Ajuste manual de pesos ─────────────────────────────────────────────────────

def ajustar_peso(red):
    print("\n  W1 (2×4)  │  W2 (4×1)  │  b1 (4)  │  b2 (1)")
    capa = input("¿Qué ajustar? (W1 / W2 / b1 / b2): ").strip()

    try:
        if capa == "W1":
            fila = int(input("  Fila    (0 = entrada_a,  1 = entrada_b): "))
            col  = int(input("  Columna (0-3, neurona oculta):           "))
            actual = red.W1[fila, col]
            print(f"  Valor actual: {actual:+.4f}")
            red.W1[fila, col] = float(input("  Nuevo valor: "))
            print(f"  W1[{fila},{col}]  {actual:+.4f}  →  {red.W1[fila, col]:+.4f}")

        elif capa == "W2":
            fila = int(input("  Fila (0-3, neurona oculta): "))
            actual = red.W2[fila, 0]
            print(f"  Valor actual: {actual:+.4f}")
            red.W2[fila, 0] = float(input("  Nuevo valor: "))
            print(f"  W2[{fila},0]  {actual:+.4f}  →  {red.W2[fila, 0]:+.4f}")

        elif capa == "b1":
            idx = int(input("  Índice (0-3): "))
            actual = red.b1[idx]
            print(f"  Valor actual: {actual:+.4f}")
            red.b1[idx] = float(input("  Nuevo valor: "))
            print(f"  b1[{idx}]  {actual:+.4f}  →  {red.b1[idx]:+.4f}")

        elif capa == "b2":
            actual = red.b2[0]
            print(f"  Valor actual: {actual:+.4f}")
            red.b2[0] = float(input("  Nuevo valor: "))
            print(f"  b2[0]  {actual:+.4f}  →  {red.b2[0]:+.4f}")

        else:
            print("  Capa no reconocida.")

    except (ValueError, IndexError) as e:
        print(f"  Error: {e}")


# ── Modo prueba ────────────────────────────────────────────────────────────────

def probar(red):
    print("Ingresa dos números separados por espacio ('q' para salir):")
    while True:
        entrada = input("  a  b : ").strip()
        if entrada.lower() == "q":
            break
        try:
            a, b  = map(float, entrada.split())
            x     = np.array([[a, b]])
            pred  = red.predecir(x)[0, 0]
            real  = a + b
            error = abs(pred - real)
            print(f"  Predicción: {pred:8.4f}   Real: {real:8.4f}   Error: {error:.4f}")
        except ValueError:
            print("  Ingresa exactamente dos números.")


# ── Menú principal ─────────────────────────────────────────────────────────────

def menu():
    red   = Red()
    datos = None
    lr    = 0.001

    n_params = red.W1.size + red.b1.size + red.W2.size + red.b2.size
    print("\n" + "=" * 44)
    print("  Red neuronal que aprende a sumar")
    print("  Arquitectura : 2 → 4 (ReLU) → 1")
    print(f"  Parámetros   : {n_params}  (W1:8  b1:4  W2:4  b2:1)")
    print("=" * 44)

    while True:
        print(f"""
┌────────────────────────────────────────┐
│  1. Generar datos de entrenamiento     │
│  2. Entrenar (N épocas)                │
│  3. Probar con números propios         │
│  4. Ver todos los pesos                │
│  5. Ajustar un peso manualmente        │
│  6. Cambiar tasa de aprendizaje        │
│  7. Reiniciar pesos al azar            │
│  8. Guardar pesos                      │
│  9. Cargar pesos guardados             │
│  0. Salir                              │
└────────────────────────────────────────┘
  Tasa de aprendizaje: {lr}""")

        opcion = input("Opción: ").strip()

        if opcion == "1":
            try:
                n = int(input("¿Cuántos ejemplos? (recomendado 5000): ") or "5000")
            except ValueError:
                n = 5000
            datos = generar_datos(n)
            print(f"  Generados {n} pares  (a, b ∈ [0, 10]  →  suma).")

        elif opcion == "2":
            if datos is None:
                print("  Primero genera los datos (opción 1).")
                continue
            try:
                n = int(input("¿Cuántas épocas? "))
            except ValueError:
                print("  Número inválido.")
                continue
            for e in range(1, n + 1):
                perdida = red.entrenar_epoca(datos, lr=lr)
                print(f"  Época {e:>4}/{n}  —  pérdida (MSE): {perdida:.6f}")

        elif opcion == "3":
            probar(red)

        elif opcion == "4":
            mostrar_pesos(red)

        elif opcion == "5":
            ajustar_peso(red)

        elif opcion == "6":
            try:
                lr = float(input(f"Nueva tasa de aprendizaje (actual {lr}): "))
                print(f"  Actualizada a {lr}")
            except ValueError:
                print("  Valor inválido.")

        elif opcion == "7":
            c = input("  ¿Seguro? Reinicia todos los pesos. (s/n): ").strip()
            if c == "s":
                red.__init__()
                print("  Pesos reiniciados.")

        elif opcion == "8":
            red.guardar(ARCHIVO)
            print(f"  Pesos guardados en '{ARCHIVO}'.")

        elif opcion == "9":
            if os.path.exists(ARCHIVO):
                red.cargar(ARCHIVO)
                print("  Pesos cargados.")
            else:
                print(f"  No se encontró '{ARCHIVO}'.")

        elif opcion == "0":
            print("Saliendo.")
            break

        else:
            print("  Opción no válida.")


if __name__ == "__main__":
    menu()
