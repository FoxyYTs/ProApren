"""Compara la predicción de noviembre de 2026 (corrida 3) con los focos del mes: cifras y p2-modelo-noviembre.png."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

E = Path(__file__).resolve().parent.parent / "evidencias"
d = np.genfromtxt(E / "p2-modelo-noviembre.csv", delimiter=",", names=True, skip_header=2)
p, y = d["c3"], d["fuego"] > 0
assert len(d) == 9373 and y.sum() == 1418
top = np.argsort(-p, kind="stable")[:int(len(d) * .05)]
assert len(top) == 468 and y[top].sum() == 372
print(f"señaladas {len(top)}, con focos {y[top].sum()} ({y[top].mean():.1%}); concentran {d['n'][top].sum() / d['n'].sum():.1%} de los focos")
print(f"esperadas {p.sum():.0f}, ocurridas {y.sum()} ({y.mean():.1%} del país)")
for a, b in ((0, .1), (.1, .3), (.3, .5), (.5, .7), (.7, 1)):
    m = (p > a) & (p <= b)
    print(f"{a:.0%}-{b:.0%}: {m.sum()} zonas, {y[m].sum()} con focos ({y[m].mean():.1%}), media predicha {p[m].mean():.1%}")

plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 13, "text.color": "#1E1E1E"})
COL = ["#E4E7E5", "#F9C98B", "#EE8F3C", "#C9501A", "#7A1F0C"]
ETI = ["Menos de 10 %", "10 a 30 %", "30 a 50 %", "50 a 70 %", "Más de 70 %"]
lon, lat = (d["x"] + .5) * .1, (d["y"] + .5) * .1
print("celdas fuera del recuadro:", (lon < -79.5).sum())


def malla(v):
    x, yy = d["x"].astype(int), d["y"].astype(int)
    g = np.full((np.ptp(yy) + 1, np.ptp(x) + 1), np.nan)
    g[yy - yy.min(), x - x.min()] = v
    return g, [x.min() * .1, (x.max() + 1) * .1, yy.min() * .1, (yy.max() + 1) * .1]


fig, ejes = plt.subplots(1, 2, figsize=(9.6, 6), dpi=200)
for ax, v, col, eti, t in (
    (ejes[0], np.digitize(p, [.1, .3, .5, .7], right=True), COL, ETI, "Lo que predijo el modelo"),
    (ejes[1], y.astype(int), [COL[0], COL[4]], ["Sin focos", "Con focos"], "Lo que vio el satélite")):
    g, ext = malla(v)
    ax.imshow(g, origin="lower", extent=ext, cmap=matplotlib.colors.ListedColormap(col), vmin=-.5, vmax=len(col) - .5, interpolation="nearest")
    ax.set_title(t, fontweight="bold", fontsize=18)
    ax.set_xlim(-79.5, -66.5)
    ax.axis("off")
    ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(col, eti)], loc="lower left", frameon=False, fontsize=14.5, handlelength=1.2, labelspacing=.3, bbox_to_anchor=(-.04, -.02))
fig.subplots_adjust(0.01, 0.01, .99, .93, wspace=.03)
fig.savefig(E / "p2-modelo-noviembre.png", facecolor="white")
