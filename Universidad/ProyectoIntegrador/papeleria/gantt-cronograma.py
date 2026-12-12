"""Genera gantt-cronograma.png: plan de cronograma-clickup.csv + estado de los issues.

Al actualizar el corte, cambiar HOY y ESTADO con lo que diga el tablero Kanban.
"""
import csv
from datetime import date, timedelta
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

AQUI = Path(__file__).parent
HOY = date(2026, 12, 6)
FONDO = dict(facecolor="white", edgecolor="none", pad=1.5)
COLOR = {"Análisis": "#2a75d3", "Diseño": "#eb6834", "Implementación": "#1aae7c",
         "Verificación": "#eea200", "Cierre": "#e87aa6"}

# id: (estado, nota, cierre real, inicio real anticipado)
ESTADO = {
    "A1": ("Hecho", "", None, None), "A2": ("Hecho", "", None, None),
    "A3": ("Hecho", "", None, None), "D1": ("Hecho", "", None, None),
    "D2": ("Hecho", "", None, None), "D3": ("Hecho", "", None, None),
    "D4": ("Hecho", "cerrado el 1 nov", date(2026, 11, 1), None),
    "D5": ("Hecho", "informes diseñados con I6, 18 nov", date(2026, 11, 18), None),
    "I1": ("Hecho", "", None, None),
    "I1b": ("Hecho", "cerrado el 23 sep", date(2026, 9, 23), None),
    "I1c": ("Hecho", "cerrado el 1 nov", date(2026, 11, 1), None),
    "I2": ("Hecho", "cerrado el 1 nov", date(2026, 11, 1), date(2026, 9, 23)),
    "I3": ("Hecho", "cerrado el 23 sep (adelantado)", date(2026, 9, 23), None),
    "I4": ("Hecho", "cerrado el 1 nov; FCM pasa a #43", date(2026, 11, 1), None),
    "I5": ("Hecho", "v0.5.0, 17 nov", date(2026, 11, 17), date(2026, 10, 4)),
    "I5b": ("Hecho", "cerrado el 19 nov", date(2026, 11, 19), None),
    "I6": ("Hecho", "v0.6.0, 18 nov", date(2026, 11, 18), None),
    "V1": ("Hecho", "resultados actualizados el 6 dic", None, None),
    "V2": ("Hecho", "452 pruebas", None, None),
    "V3": ("Hecho", "repetida el 6 dic", None, date(2026, 10, 31)),
    "C1": ("En curso", "", None, None), "C2": ("En curso", "", None, None),
    "C3": ("En curso", "", None, None),
}


def leer_plan():
    with open(AQUI / "cronograma-clickup.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    tareas, hitos = [], []
    for fila in filas:
        inicio, fin = date.fromisoformat(fila["Start Date"]), date.fromisoformat(fila["Due Date"])
        nombre = fila["Task Name"]
        if nombre.startswith("HITO"):
            hitos.append((nombre.removeprefix("HITO - "), fin))
            continue
        ident, _, titulo = nombre.partition(" - ")
        tareas.append((ident, titulo.removeprefix(
            f"Incremento {ident[1]} - ") if ident[0] == "I" else titulo, inicio, fin, fila["Tags"]))
    # El CSV es anterior a I5b (#27), que comparte periodo con I5.
    posicion = next(i for i, t in enumerate(tareas) if t[0] == "I5") + 1
    tareas.insert(posicion, ("I5b", "Fotos de reportes ciudadanos (captura, compresión, retención)",
                             date(2026, 10, 27), date(2026, 11, 20), "Implementación"))
    return tareas, hitos


def dibujar():
    tareas, hitos = leer_plan()
    fig, ax = plt.subplots(figsize=(19, 12.5))
    y, etiquetas, fase_actual = 0, [], None
    for ident, titulo, inicio, fin, fase in tareas:
        if fase != fase_actual:
            y += 1
            ax.text(date(2026, 8, 3), y, fase.upper(), color=COLOR[fase], weight="bold",
                    va="center", fontsize=13)
            fase_actual = fase
            y += 1
        estado, nota, cierre, inicio_real = ESTADO[ident]
        color = COLOR[fase]
        hecho = estado == "Hecho"
        ax.barh(y, (fin - inicio).days + 1, left=mdates.date2num(inicio), height=0.55,
                color=color, alpha=1 if hecho else 0.2 if estado == "Pendiente" else 0.55,
                edgecolor=color, linewidth=1.5,
                hatch={"En curso": "///", "Vencido": "xx"}.get(estado))
        if cierre:
            ax.plot(cierre, y, marker="v", color="black", markersize=10)
        if inicio_real:
            ax.plot([inicio_real, inicio], [y, y], ":", color=color, linewidth=3)
            ax.plot(inicio_real, y, "o", color=color, markersize=8)
        texto = estado + (f" — {nota}" if nota else "")
        ax.text(max(fin, cierre or fin) + timedelta(days=2), y, texto, va="center", fontsize=11,
                color="#444", bbox=FONDO, zorder=3)
        etiquetas.append((y, f"{ident}  {titulo.removesuffix(' (continuas por incremento)')}"))
        y += 1

    y += 1
    ax.text(date(2026, 8, 3), y, "HITOS DE EVALUACIÓN", weight="bold", va="center", fontsize=13)
    y += 1
    for nombre, fecha in hitos:
        ax.plot(fecha, y, marker="D", color="black", markersize=11)
        ax.text(fecha + timedelta(days=2), y, f"{nombre} ({fecha.day} "
                f"{'oct' if fecha.month == 10 else 'nov' if fecha.month == 11 else 'dic'})",
                va="center", fontsize=11, bbox=FONDO, zorder=3)
        y += 0.8

    ax.axvline(HOY, color="black", linestyle="--", linewidth=2.5)
    ax.text(HOY + timedelta(days=1), 0.3, "HOY · 6 dic 2026", weight="bold", fontsize=12,
            bbox=dict(facecolor="#fff3c4", edgecolor="black", boxstyle="round"))
    ax.set_yticks([e[0] for e in etiquetas], [e[1] for e in etiquetas], fontsize=11)
    ax.set_ylim(y + 0.5, -0.5)
    ax.set_xlim(date(2026, 8, 3), date(2027, 1, 4))
    meses = {1: "ene", 8: "ago", 9: "sep", 10: "oct", 11: "nov", 12: "dic"}
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(lambda v, _: (lambda d: f"{d.day} {meses[d.month]}")(mdates.num2date(v)))
    ax.tick_params(axis="x", labeltop=True, labelsize=10.5)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#ddd")
    ax.set_axisbelow(True)
    for lado in ("top", "right", "left", "bottom"):
        ax.spines[lado].set_visible(False)
    ax.set_title("Vigía — Cronograma (modelo incremental) · estado real al 6 de diciembre de 2026",
                 fontsize=18, weight="bold", pad=30)
    leyenda = [Patch(color=c, label=f) for f, c in COLOR.items()] + [
        Patch(facecolor="#888", label="Hecho"),
        Patch(facecolor="#bbb", hatch="///", label="En curso"),
        Patch(facecolor="white", edgecolor="#555", hatch="xx", label="Vencido"),
        Patch(facecolor="#e6e6e6", edgecolor="#555", label="Pendiente")]
    ax.legend(handles=leyenda, loc="upper center", bbox_to_anchor=(0.3, -0.05), ncol=9, frameon=False,
              fontsize=12)
    fig.text(0.01, 0.01, "Fuente: plan base del proyecto (fechas planeadas) e issues y tablero Kanban de "
             "github.com/FoxyYTs/Vigia (estado, hora de Colombia). Barra = periodo planeado. "
             "▼ = cierre real del issue o, en D5, I5 e I6, versión que lo entregó. ● ··· = inicio real anticipado.", fontsize=10.5, color="#444")
    fig.tight_layout(rect=(0.015, 0.03, 1, 1))
    fig.savefig(AQUI / "gantt-cronograma.png", dpi=200)


if __name__ == "__main__":
    dibujar()
