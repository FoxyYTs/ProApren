#!/usr/bin/env python3
"""
Red neuronal: Perro vs Gato
Dataset: CIFAR-10 — gato (clase 3) y perro (clase 5)

Arquitectura:
  Entrada (1024) → Capa1 (64, ReLU) → Capa2 (16, ReLU) → Salida (2)
"""

import os
import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import datasets, transforms
from torch.utils.data import DataLoader, Dataset
import numpy as np

DEVICE  = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ARCHIVO = "modelo_guardado.pth"
CLASES  = ["Gato", "Perro"]


# ── Modelo ────────────────────────────────────────────────────────────────────

class Red(nn.Module):
    def __init__(self):
        super().__init__()
        # Imagen 32x32 en escala de grises → 1024 píxeles de entrada
        self.capa1  = nn.Linear(1024, 64)
        self.capa2  = nn.Linear(64, 16)
        self.salida = nn.Linear(16, 2)
        self.relu   = nn.ReLU()

    def forward(self, x):
        x = x.view(-1, 1024)
        x = self.relu(self.capa1(x))
        x = self.relu(self.capa2(x))
        return self.salida(x)

    def capas_lineales(self):
        return {"capa1": self.capa1, "capa2": self.capa2, "salida": self.salida}


# ── Dataset ───────────────────────────────────────────────────────────────────

class PerroGato(Dataset):
    """Filtra CIFAR-10 para quedarse solo con gatos (3→0) y perros (5→1)."""

    MAPA = {3: 0, 5: 1}

    def __init__(self, cifar):
        self.muestras = [
            (img, self.MAPA[label])
            for img, label in cifar
            if label in self.MAPA
        ]

    def __len__(self):
        return len(self.muestras)

    def __getitem__(self, idx):
        return self.muestras[idx]


def cargar_datos(batch_size=64):
    tf = transforms.Compose([
        transforms.Grayscale(),
        transforms.ToTensor(),
        transforms.Normalize((0.5,), (0.5,)),
    ])
    print("Descargando/cargando CIFAR-10 (solo la primera vez)…")
    train = PerroGato(datasets.CIFAR10("./datos", train=True,  download=True, transform=tf))
    test  = PerroGato(datasets.CIFAR10("./datos", train=False, download=True, transform=tf))
    return (
        DataLoader(train, batch_size=batch_size, shuffle=True),
        DataLoader(test,  batch_size=batch_size),
    )


# ── Entrenamiento / Evaluación ─────────────────────────────────────────────────

def entrenar_epoca(modelo, loader, optimizador, criterio):
    modelo.train()
    perdida_total = 0
    for imgs, etiquetas in loader:
        imgs, etiquetas = imgs.to(DEVICE), etiquetas.to(DEVICE)
        optimizador.zero_grad()
        perdida = criterio(modelo(imgs), etiquetas)
        perdida.backward()
        optimizador.step()
        perdida_total += perdida.item()
    return perdida_total / len(loader)


def evaluar(modelo, loader):
    modelo.eval()
    correctos = total = 0
    with torch.no_grad():
        for imgs, etiquetas in loader:
            imgs, etiquetas = imgs.to(DEVICE), etiquetas.to(DEVICE)
            preds = modelo(imgs).argmax(dim=1)
            correctos += (preds == etiquetas).sum().item()
            total += len(etiquetas)
    return correctos / total * 100


# ── Ajuste manual de pesos ─────────────────────────────────────────────────────

def mostrar_info_capas(modelo):
    print()
    for nombre, capa in modelo.capas_lineales().items():
        w, b = capa.weight.data, capa.bias.data
        print(f"  {nombre:8s} │ pesos: {tuple(w.shape)}  sesgos: {tuple(b.shape)}")


def ver_pesos(modelo):
    mostrar_info_capas(modelo)
    nombre = input("\n¿Qué capa quieres ver? ").strip()
    capas  = modelo.capas_lineales()
    if nombre not in capas:
        print("Capa no encontrada.")
        return
    capa = capas[nombre]
    print(f"\nPesos '{nombre}'  [filas=neurona salida, columnas=neurona entrada]")
    print(np.round(capa.weight.data.cpu().numpy(), 3))
    print(f"\nSesgos '{nombre}'")
    print(np.round(capa.bias.data.cpu().numpy(), 3))


def ajustar_peso(modelo):
    mostrar_info_capas(modelo)
    nombre = input("\nCapa: ").strip()
    capas  = modelo.capas_lineales()
    if nombre not in capas:
        print("Capa no encontrada.")
        return
    capa = capas[nombre]
    w    = capa.weight.data
    print(f"Dimensiones: {tuple(w.shape)}  → [neurona_salida, neurona_entrada]")
    try:
        fila  = int(input("Neurona salida  (fila):    "))
        col   = int(input("Neurona entrada (columna): "))
        actual = w[fila, col].item()
        print(f"Valor actual: {actual:.4f}")
        nuevo = float(input("Nuevo valor:   "))
        with torch.no_grad():
            capa.weight.data[fila, col] = nuevo
        print(f"  Peso [{fila},{col}] actualizado: {actual:.4f} → {nuevo:.4f}")
    except (ValueError, IndexError) as e:
        print(f"Error: {e}")


def ajustar_sesgo(modelo):
    mostrar_info_capas(modelo)
    nombre = input("\nCapa: ").strip()
    capas  = modelo.capas_lineales()
    if nombre not in capas:
        print("Capa no encontrada.")
        return
    capa = capas[nombre]
    b    = capa.bias.data
    print(f"Sesgos actuales: {np.round(b.cpu().numpy(), 3)}")
    try:
        idx    = int(input("Índice de la neurona: "))
        actual = b[idx].item()
        print(f"Valor actual: {actual:.4f}")
        nuevo  = float(input("Nuevo valor:   "))
        with torch.no_grad():
            capa.bias.data[idx] = nuevo
        print(f"  Sesgo [{idx}] actualizado: {actual:.4f} → {nuevo:.4f}")
    except (ValueError, IndexError) as e:
        print(f"Error: {e}")


def reiniciar_pesos(modelo):
    confirmacion = input("¿Seguro? Esto reinicia todos los pesos aleatoriamente. (s/n): ").strip()
    if confirmacion == "s":
        for capa in modelo.capas_lineales().values():
            nn.init.kaiming_uniform_(capa.weight)
            nn.init.zeros_(capa.bias)
        print("Pesos reiniciados.")


# ── Menú principal ─────────────────────────────────────────────────────────────

def menu():
    modelo      = Red().to(DEVICE)
    criterio    = nn.CrossEntropyLoss()
    optimizador = optim.Adam(modelo.parameters(), lr=0.001)
    train_loader = test_loader = None

    total_params = sum(p.numel() for p in modelo.parameters())
    print(f"\n{'='*40}")
    print(f"  Red Neuronal: Perro vs Gato")
    print(f"  Dispositivo : {DEVICE}")
    print(f"  Parámetros  : {total_params:,}")
    print(f"  Arquitectura: 1024 → 64 → 16 → 2")
    print(f"{'='*40}")

    while True:
        print("""
┌─────────────────────────────────────┐
│  1. Cargar dataset                  │
│  2. Entrenar (N épocas)             │
│  3. Evaluar precisión               │
│  4. Ver pesos de una capa           │
│  5. Ajustar un peso manualmente     │
│  6. Ajustar un sesgo manualmente    │
│  7. Reiniciar pesos al azar         │
│  8. Guardar modelo                  │
│  9. Cargar modelo guardado          │
│  0. Salir                           │
└─────────────────────────────────────┘""")
        opcion = input("Opción: ").strip()

        if opcion == "1":
            train_loader, test_loader = cargar_datos()
            print(f"Listo — entrenamiento: {len(train_loader.dataset):,}  |  test: {len(test_loader.dataset):,}")

        elif opcion == "2":
            if train_loader is None:
                print("Primero carga el dataset (opción 1).")
                continue
            try:
                n = int(input("¿Cuántas épocas? "))
            except ValueError:
                print("Número inválido.")
                continue
            for e in range(1, n + 1):
                perdida = entrenar_epoca(modelo, train_loader, optimizador, criterio)
                print(f"  Época {e:>3}/{n}  —  pérdida promedio: {perdida:.4f}")

        elif opcion == "3":
            if test_loader is None:
                print("Primero carga el dataset (opción 1).")
                continue
            acc = evaluar(modelo, test_loader)
            print(f"Precisión en test: {acc:.1f}%  ({CLASES[0]} o {CLASES[1]})")

        elif opcion == "4":
            ver_pesos(modelo)

        elif opcion == "5":
            ajustar_peso(modelo)

        elif opcion == "6":
            ajustar_sesgo(modelo)

        elif opcion == "7":
            reiniciar_pesos(modelo)

        elif opcion == "8":
            torch.save(modelo.state_dict(), ARCHIVO)
            print(f"Modelo guardado en '{ARCHIVO}'.")

        elif opcion == "9":
            if os.path.exists(ARCHIVO):
                modelo.load_state_dict(torch.load(ARCHIVO, map_location=DEVICE, weights_only=True))
                print("Modelo cargado correctamente.")
            else:
                print(f"No se encontró '{ARCHIVO}'.")

        elif opcion == "0":
            print("Saliendo.")
            break

        else:
            print("Opción no válida.")


if __name__ == "__main__":
    menu()
