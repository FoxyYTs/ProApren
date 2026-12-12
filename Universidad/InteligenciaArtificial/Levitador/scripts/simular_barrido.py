#!/usr/bin/env python3
"""
Generates a simulated Height by Power table (fan power % -> ball height in
cm, 0 = bottom of the tube), matching what the CURRENT firmware (src/main.cpp) actually does: set
a fixed PWM power, wait, and read the HC-SR04 — nothing else. There is no
feedback loop, no controller, no neural network of any kind in that
firmware; it only observes where the ball ends up at each power level.

Physical model used (approximate — not a real measurement), consistent
with a straight, uniform-diameter tube and no active control:
  - Below --liftoff the fan can't lift the ball at all: it stays resting
    at the bottom (flat curve).
  - At and above --liftoff the ball jumps straight to the top of the tube
    and stays pinned there, no matter how much further the power is
    raised. This is the expected "bang-bang" behavior of an open-loop
    pneumatic levitator in a uniform tube: air speed doesn't drop with
    height, so once thrust overcomes the ball's weight it overcomes it
    everywhere in the tube — there is no intermediate height where thrust
    and weight balance, so the ball can't hover, only rest at the bottom
    or sit pinned at the top.
  - At very high power there's a chance the ball nearly leaves the tube
    and the sensor loses it (an "NA" reading), just like can happen with
    a real HC-SR04.

Usage:
    python3 scripts/simular_barrido.py
    python3 scripts/simular_barrido.py --liftoff 70 --seed 7 --out simulated.csv

All parameters are TUNABLE: once the real sweep comes out with a
different liftoff power, rerun with --liftoff/--min-dist/--noise
adjusted to match what was observed.

Note: the output CSV intentionally keeps the column names
"potencia_pct,altura_cm", matching the format produced by the real
hardware sweep (scripts/leer_barrido.py), so both files can be analyzed
interchangeably.
"""

import argparse
import csv
import random

from graficar_barrido import graficar_barrido


def simulate_reading(power, rng, args):
    if power < args.liftoff:
        # Not enough thrust yet: the ball doesn't move from the bottom of the tube
        height = rng.gauss(0, args.noise)
    elif args.rampa:
        # Ramp: past liftoff the ball rises gradually with power, slow at first
        frac = (power - args.liftoff) / (100 - args.liftoff)
        height = (args.tube_length - args.min_dist) * frac ** args.ramp_curve + rng.gauss(0, args.ramp_noise)
    else:
        # Bang-bang: past liftoff, the ball jumps straight to the top and stays there
        height = args.tube_length - args.min_dist + rng.gauss(0, args.noise)

    height = max(0.0, min(args.tube_length, height))  # physical tube limits

    if power >= args.high_power_threshold and rng.random() < args.dropout_prob:
        return None  # "NA": ball out of the sensor's field of view

    return height


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tube-length", type=float, default=34.5, help="Usable tube length in cm")
    parser.add_argument("--min-dist", type=float, default=3.0, help="Minimum distance to the sensor when the ball is all the way up (cm)")
    parser.add_argument("--liftoff", type=float, default=67.0, help="Power (%%) at and above which the ball jumps to the top (below it, the ball doesn't rise)")
    parser.add_argument("--noise", type=float, default=0.15, help="Normal sensor noise after averaging 5 readings (std dev, cm)")
    parser.add_argument("--high-power-threshold", type=float, default=90.0, help="Power (%%) above which a reading can be lost")
    parser.add_argument("--dropout-prob", type=float, default=0.12, help="Probability of an NA reading above --high-power-threshold")
    parser.add_argument("--step", type=int, default=1, help="Power step (%%), same as POTENCIA_PASO in the firmware")
    parser.add_argument("--seed", type=int, default=None, help="Random seed (for reproducible results)")
    parser.add_argument("--out", default="barrido_simulado.csv", help="Output CSV file")
    parser.add_argument("--plot-out", default="barrido_simulado.png", help="Output image (PNG) for the chart")
    parser.add_argument("--pdf-out", default=None, help="Output PDF for the chart (default: same name as --plot-out with a .pdf extension)")
    parser.add_argument("--rampa", action="store_true", help="Past liftoff, rise gradually with power instead of jumping to the top (bang-bang)")
    parser.add_argument("--ramp-curve", type=float, default=1.3, help="Ramp exponent (>1 = slow start, like a fan that needs extra thrust right after liftoff)")
    parser.add_argument("--ramp-noise", type=float, default=0.5, help="Sensor noise while the ball is floating on the ramp (std dev, cm)")
    parser.add_argument("--distancia", action="store_true", help="Report sensor-to-ball distance (tube_length - height) instead of height, in the CSV and the chart")
    parser.add_argument("--no-plot", action="store_true", help="Don't generate the chart, only the table/CSV")
    parser.add_argument("--show", action="store_true", help="Also open a window with the chart, besides saving the PNG")
    args = parser.parse_args()

    rng = random.Random(args.seed)

    print("=== Height by Power ===")
    print(f"tube_length={args.tube_length} min_dist={args.min_dist} "
          f"liftoff={args.liftoff} noise={args.noise} seed={args.seed}")
    print()

    rows = []
    for pct in range(0, 101, args.step):
        d = simulate_reading(pct, rng, args)
        if d is not None and args.distancia:
            d = args.tube_length - d
        rows.append((pct, "NA" if d is None else f"{d:.2f}"))

    columna = "distancia_cm" if args.distancia else "altura_cm"

    with open(args.out, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["potencia_pct", columna])  # altura_cm matches the real sweep's format
        writer.writerows(rows)

    print(f"{'Power %':>10} | {'Distance cm' if args.distancia else 'Height cm':>13}")
    for pct, dist in rows:
        print(f"{pct:>10} | {dist:>13}")

    print(f"\n{len(rows)} rows saved to {args.out}")

    if not args.no_plot:
        graficar_barrido(rows, args.tube_length, args.plot_out,
                          "Height by Power", show=args.show, pdf_out=args.pdf_out,
                          modo="distancia" if args.distancia else "altura")


if __name__ == "__main__":
    main()
