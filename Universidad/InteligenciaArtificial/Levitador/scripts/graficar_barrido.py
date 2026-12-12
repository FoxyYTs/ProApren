"""
Shared power (%) vs. height or distance (cm) chart for a levitator sweep,
used by both leer_barrido.py (real data) and simular_barrido.py (simulated data).
"""

import math
import os

import matplotlib
import matplotlib.pyplot as plt


def graficar_barrido(rows, tube_length_cm, plot_out, title, show=False, pdf_out=None, modo="altura"):
    """
    rows: list of (power_pct:int, value_cm:str) tuples — value can be
          "NA" for invalid/lost readings.
    modo: "altura"    -> value is ball height above the tube bottom (0 = bottom)
          "distancia" -> value is sensor-to-ball distance (0 = at the sensor),
                         Y axis inverted so the top of the chart is the top of the tube
    """
    distancia = modo == "distancia"
    powers = [pct for pct, _ in rows]
    distances = [math.nan if dist == "NA" else float(dist) for _, dist in rows]
    dropout_x = [pct for pct, dist in rows if dist == "NA"]

    fig, ax = plt.subplots(figsize=(9, 5.5))

    ax.plot(powers, distances, marker="o", markersize=3, linewidth=1.5,
            color="#2b7de9", label="Sensor-to-ball distance" if distancia else "Sphere height")

    if dropout_x:
        # a lost reading means the ball is near the sensor, i.e. the top of the tube
        na_y = tube_length_cm * (0.02 if distancia else 0.98)
        ax.scatter(dropout_x, [na_y] * len(dropout_x), marker="x", s=60,
                   color="#e94b3c", label="No reading (NA)", zorder=3)

    ax.set_xlabel("Fan power (%)")
    ax.set_ylabel("Sensor-to-ball distance (cm)" if distancia else "Sphere height (cm)")
    ax.set_title(title)
    ax.set_xlim(-2, 102)
    ax.set_ylim(-1, tube_length_cm + 1)
    if distancia:
        ax.invert_yaxis()  # top of chart = ball near the top of the tube (near the sensor)
    ax.grid(True, alpha=0.3)
    # put the legend in the corner the curve never reaches
    ax.legend(loc="upper left")

    fig.tight_layout()
    fig.savefig(plot_out, dpi=150)
    print(f"Chart saved to {plot_out}")

    if pdf_out is None:
        pdf_out = os.path.splitext(plot_out)[0] + ".pdf"
    fig.savefig(pdf_out)
    print(f"Chart saved to {pdf_out}")

    if show:
        plt.show()
