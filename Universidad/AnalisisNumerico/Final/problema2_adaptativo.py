"""
Problema 2 — Análisis del paso adaptativo por bisección
Parcial I - Métodos Numéricos (S1 2026)

Estrategia: comenzar con Δt = 5e-4 s. Si el paso NO es estable
(Δt > Δt_max_local = 2·R(q)·C²), dividir a la mitad y reintentar.
Cuando q_nueva ≤ 0 → descarga completa (no es un fallo, es el fin).

Pregunta clave: ¿qué le pasa al Error de Truncamiento Local (ETL)?

  ETL_Euler = (Δt²/2)·|q''(t)|  ∝  Δt²

  Cada halving:   Δt → Δt/2
                  ETL → ETL/4        (se divide entre 4)
                  Pasos → ×2         (se duplican)
                  Error global → /2  (se divide entre 2)
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

# ─── Datos ───────────────────────────────────────────────────────────────────

C  = 2.5e-4
C2 = C**2
q0 = 6e-3

q_tabla = np.array([0.0, 1e-3, 2e-3, 3e-3, 4e-3, 5e-3, 6e-3])
R_tabla = np.array([0.05, 0.18, 0.32, 0.45, 0.67, 0.97, 1.17])

def R_interp(q):
    return float(np.interp(np.clip(q, q_tabla[0], q_tabla[-1]), q_tabla, R_tabla))

def phi(q):
    if q <= 0:
        return 0.0
    return -q / (R_interp(q) * C2)

def dt_max_local(q):
    """Δt máximo para estabilidad de Euler: 2/|λ| = 2·R(q)·C²."""
    return 2.0 * R_interp(max(q, 1e-15)) * C2

def etl_estimado(q, dt):
    """ETL ≈ (Δt²/2)·|φ'(q)·φ(q)| con φ' por diferencia finita."""
    if q <= 0:
        return 0.0
    eps   = max(q * 1e-6, 1e-12)
    phi_q = phi(q)
    dphi  = (phi(q + eps) - phi_q) / eps
    return abs(dt**2 / 2.0 * dphi * phi_q)

# ─── Análisis del primer paso: halvings y ETL ────────────────────────────────

DT0 = 5e-4

print("=" * 72)
print("ANÁLISIS DEL PASO ADAPTATIVO POR BISECCIÓN (Euler hacia adelante)")
print("=" * 72)
print(f"\nq₀ = {q0:.3e} C,  Δt₀ = {DT0:.3e} s")
print(f"Criterio de fallo: Δt > Δt_max_local(q) = 2·R(q)·C²")
print(f"Δt_max_local(q₀) = 2·{R_interp(q0):.4f}·{C2:.2e} = {dt_max_local(q0):.4e} s\n")

print("─" * 72)
print(f"  {'n':>4}  {'Δt [s]':>13}  {'Δt [μs]':>9}  {'q_nueva [C]':>13}  "
      f"{'ETL':>13}  {'ETL/ETL₀':>10}  {'1/4ⁿ':>12}  Resultado")
print("─" * 72)

halvings_data = []
dt    = DT0
etl_0 = None

for n in range(60):
    q_nueva = q0 + phi(q0) * dt
    etl     = etl_estimado(q0, dt)
    if etl_0 is None:
        etl_0 = etl

    # Criterio de estabilidad
    fallo = dt > dt_max_local(q0)

    ratio   = etl / etl_0 if etl_0 > 0 else 0
    teorico = 1.0 / (4**n)
    resultado = "FALLA ✗" if fallo else "OK    ✓"

    halvings_data.append({"n": n, "dt": dt, "q_nueva": q_nueva,
                           "etl": etl, "ratio": ratio, "teorico": teorico, "fallo": fallo})

    print(f"  {n:>4}  {dt:>13.6e}  {dt*1e6:>9.4f}  {q_nueva:>13.6e}  "
          f"{etl:>13.6e}  {ratio:>10.6f}  {teorico:>12.10f}  {resultado}")

    if not fallo:
        print("─" * 72)
        n_final = n
        break
    dt /= 2.0

print(f"\n  Halvings necesarios: n = {n_final}")
print(f"  Δt final aceptado  = {dt:.4e} s  ({dt/dt_max_local(q0)*100:.1f}% de Δt_max)")
print(f"  Reducción ETL total: 1/4^{n_final} = {1/4**n_final:.4e}  (factor {4**n_final:,})")
print(f"  Reducción error global: 1/2^{n_final} = {1/2**n_final:.4e}  (factor {2**n_final:,})")

# ─── Simulación completa con bisección ────────────────────────────────────────

print("\n" + "=" * 72)
print("SIMULACIÓN COMPLETA CON BISECCIÓN ADAPTATIVA")
print("=" * 72)

def euler_adaptativo(q0, dt0, max_pasos=10_000):
    """
    Euler con bisección adaptativa.
    - Fallo: Δt > Δt_max_local(q)  → halving
    - Éxito: Δt ≤ Δt_max_local(q)  → aceptar paso
    - Si q_nueva ≤ 0 con el paso aceptado → descarga completa, terminar
    """
    qs, ts, dts, etls, halvs = [q0], [0.0], [], [], []
    q, t = q0, 0.0

    for _ in range(max_pasos):
        if q <= 0:
            break

        dt = dt0
        n_halvings = 0

        # Halving hasta que Δt sea estable
        while dt > dt_max_local(q) and dt > 1e-20:
            dt /= 2.0
            n_halvings += 1

        q_nueva = q + phi(q) * dt
        etl     = etl_estimado(q, dt)

        q = max(q_nueva, 0.0)   # clampear al llegar a 0
        t += dt
        qs.append(q);   ts.append(t)
        dts.append(dt); etls.append(etl); halvs.append(n_halvings)

        if q <= 0:
            break

    return (np.array(ts), np.array(qs),
            np.array(dts), np.array(etls), np.array(halvs))

ts_adap, qs_adap, dts_adap, etls_adap, halvs_adap = euler_adaptativo(q0, DT0)

# Euler paso fijo estable para comparar
dt_fijo = 5e-9
qs_fijo, ts_fijo = [q0], [0.0]
q_f, t_f = q0, 0.0
for _ in range(10_000_000):
    q_f = q_f + phi(q_f) * dt_fijo
    t_f += dt_fijo
    qs_fijo.append(q_f);  ts_fijo.append(t_f)
    if q_f <= 0:
        break
ts_fijo = np.array(ts_fijo);  qs_fijo = np.array(qs_fijo)

print(f"\n  {'Métrica':<35} {'Adaptativo':>18}  {'Fijo (Δt=5e-9)':>18}")
print("  " + "-" * 73)
print(f"  {'Pasos totales':<35} {len(ts_adap)-1:>18}  {len(ts_fijo)-1:>18}")
print(f"  {'Tiempo descarga T [ns]':<35} {ts_adap[-1]*1e9:>18.4f}  {ts_fijo[-1]*1e9:>18.4f}")
print(f"  {'Halvings promedio/paso':<35} {halvs_adap.mean():>18.2f}  {'0':>18}")
print(f"  {'Halvings máximo/paso':<35} {halvs_adap.max():>18}  {'0':>18}")
print(f"  {'Δt mínimo [ns]':<35} {dts_adap.min()*1e9:>18.4f}  {dt_fijo*1e9:>18.4f}")
print(f"  {'Δt máximo [ns]':<35} {dts_adap.max()*1e9:>18.4f}  {dt_fijo*1e9:>18.4f}")
print(f"  {'ETL máximo':<35} {etls_adap.max():>18.4e}  {'—':>18}")
print(f"  {'ETL mínimo (≠0)':<35} {etls_adap[etls_adap>0].min():>18.4e}  {'—':>18}")
print(f"  {'ETL medio':<35} {etls_adap.mean():>18.4e}  {'—':>18}")
print(f"  {'|ΔT| vs fijo [ns]':<35} {abs(ts_adap[-1]-ts_fijo[-1])*1e9:>18.4f}  {'—':>18}")

# ─── GRÁFICAS ────────────────────────────────────────────────────────────────

fig = plt.figure(figsize=(15, 13))
gs  = gridspec.GridSpec(3, 2, figure=fig, hspace=0.50, wspace=0.35)

# ── Panel A: ETL vs halvings (primer paso) ────────────────────────────────────
axA = fig.add_subplot(gs[0, 0])

ns   = [d["n"]   for d in halvings_data]
etls = [d["etl"] for d in halvings_data]
teos = [d["teorico"] * etl_0 for d in halvings_data]

axA.semilogy(ns, etls, "o-",  color="crimson",  lw=2, markersize=7, label="ETL real")
axA.semilogy(ns, teos, "--",  color="gray",      lw=1.5,             label=r"Teórico ETL₀/4ⁿ")
axA.axvline(n_final, color="green", lw=1.5, ls=":", label=f"1er paso estable (n={n_final})")
axA.scatter([n_final], [etls[n_final]], color="green", zorder=5, s=100)

# Pendiente teórica
mid = len(ns)//2
axA.annotate("Pendiente = −4\npor halving\n(ETL ÷ 4 cada vez)",
             xy=(ns[mid], etls[mid]),
             xytext=(ns[mid]-3, etls[mid]*30),
             arrowprops=dict(arrowstyle="->", color="dimgray"),
             fontsize=8, color="dimgray",
             bbox=dict(boxstyle="round", fc="white", ec="gray", alpha=0.8))

axA.set_xlabel("Número de halvings $n$", fontsize=11)
axA.set_ylabel("ETL  (escala log)", fontsize=11)
axA.set_title(r"A)  ETL vs halvings — primer paso (q₀)"
              "\n" r"Cada halving: ETL $\to$ ETL / 4", fontsize=10)
axA.legend(fontsize=9)
axA.grid(True, alpha=0.3, which="both")

# ── Panel B: Δt vs halvings (primer paso) ────────────────────────────────────
axB = fig.add_subplot(gs[0, 1])

dts_plot = [d["dt"]*1e6 for d in halvings_data]
axB.semilogy(ns, dts_plot, "s-", color="steelblue", lw=2, markersize=7, label="Δt usado [μs]")
axB.axhline(dt_max_local(q0)*1e6, color="orange", lw=2, ls="--",
            label=f"Δt$_{{max}}$ = {dt_max_local(q0)*1e6:.4f} μs")
axB.axvline(n_final, color="green", lw=1.5, ls=":")

# Anotaciones de reducción
for i in [0, 5, n_final]:
    axB.annotate(f"n={i}\n{dts_plot[i]:.2e} μs",
                 xy=(ns[i], dts_plot[i]),
                 xytext=(ns[i]+0.5, dts_plot[i]*1.8),
                 fontsize=7, color="steelblue")

axB.set_xlabel("Número de halvings $n$", fontsize=11)
axB.set_ylabel("Δt [μs]  (escala log)", fontsize=11)
axB.set_title(r"B)  Δt vs halvings — primer paso"
              "\n" r"Cada halving: $\Delta t \to \Delta t/2$", fontsize=10)
axB.legend(fontsize=9)
axB.grid(True, alpha=0.3, which="both")

# ── Panel C: q(t) — adaptativo vs fijo ───────────────────────────────────────
axC = fig.add_subplot(gs[1, :])

axC.plot(ts_fijo*1e9, qs_fijo*1e3, color="gray",    lw=1.5, ls="--",
         label=f"Euler fijo Δt={dt_fijo:.0e} s  ({len(ts_fijo)-1} pasos)")
axC.plot(ts_adap*1e9, qs_adap*1e3, color="crimson", lw=2.5, ls="-",
         marker="o", markersize=6,
         markevery=max(1, len(ts_adap)//15),
         label=f"Euler adaptativo (bisección,  {len(ts_adap)-1} pasos,  "
               f"Δt₀={DT0:.0e} s)")
axC.axhline(0, color="black", lw=0.8, ls=":")
axC.set_xlabel("Tiempo [ns]", fontsize=11)
axC.set_ylabel("Carga q [mC]", fontsize=11)
axC.set_title("C)  Descarga q(t): adaptativo vs paso fijo", fontsize=11)
axC.legend(fontsize=9)
axC.grid(True, alpha=0.3)

# ── Panel D: Δt usado por paso (simulación completa) ─────────────────────────
axD = fig.add_subplot(gs[2, 0])

pasos = np.arange(1, len(dts_adap)+1)
axD.step(pasos, dts_adap*1e9, color="darkorange", lw=1.5, where="mid")
axD.fill_between(pasos, dts_adap*1e9, alpha=0.2, color="darkorange", step="mid")

# Marcar Δt_max en cada paso
dt_maxs = np.array([dt_max_local(q)*1e9 for q in qs_adap[:-1]])
axD.plot(pasos, dt_maxs, color="green", lw=1.2, ls="--", label=r"Δt$_{max}$(q) local")

axD.set_xlabel("Número de paso", fontsize=11)
axD.set_ylabel("Δt usado [ns]", fontsize=11)
axD.set_title("D)  Δt por paso (simulación adaptativa completa)\n"
              r"Δt se ajusta según Δt$_{max}$ local = 2·R(q)·C²", fontsize=10)
axD.legend(fontsize=9)
axD.grid(True, alpha=0.3)

# ── Panel E: ETL por paso (simulación completa) ───────────────────────────────
axE = fig.add_subplot(gs[2, 1])

etls_pos = np.where(etls_adap > 0, etls_adap, np.nan)
axE.semilogy(pasos, etls_pos, color="purple", lw=2)
axE.fill_between(pasos, etls_pos, 1e-30, alpha=0.15, color="purple")

# Línea de referencia proporcional a Δt²
ref = dts_adap**2 / dts_adap[0]**2 * etls_adap[0]
axE.semilogy(pasos, ref, "--", color="gray", lw=1.2, label=r"Referencia $\propto \Delta t^2$")

axE.set_xlabel("Número de paso", fontsize=11)
axE.set_ylabel("ETL  (escala log)", fontsize=11)
axE.set_title("E)  ETL por paso\n"
              r"ETL $\propto \Delta t^2$ — sigue al cuadrado de D", fontsize=10)
axE.legend(fontsize=9)
axE.grid(True, alpha=0.3, which="both")
axE.text(0.60, 0.85,
         f"ETL máx = {etls_adap.max():.2e}\n"
         f"ETL mín = {etls_adap[etls_adap>0].min():.2e}\n"
         f"Ratio max/min = {etls_adap.max()/etls_adap[etls_adap>0].min():.1e}",
         transform=axE.transAxes, fontsize=8, color="purple",
         bbox=dict(boxstyle="round", fc="white", ec="purple", alpha=0.8))

fig.suptitle(
    "Bisección adaptativa del paso — Euler hacia adelante\n"
    r"Δt₀ = 5×10⁻⁴ s  |  Criterio: Δt ≤ 2·R(q)·C²  |  "
    r"Cada halving: ETL ÷ 4,  error global ÷ 2",
    fontsize=12, fontweight="bold"
)

plt.savefig("grafica_adaptativo.png", dpi=150, bbox_inches="tight")
print("\nGráfica guardada en: grafica_adaptativo.png")
plt.show()
