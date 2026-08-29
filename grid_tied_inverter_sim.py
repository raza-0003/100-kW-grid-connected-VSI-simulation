"""
grid_tied_inverter_sim.py
=================================================================
CLOSED-LOOP time-domain simulation of a 3-phase grid-tied inverter
with an LCL filter.

Control architecture (industry-standard vector control):
  * SRF-PLL            -> locks onto the grid angle theta for sync
  * abc/alpha-beta/dq  -> Clarke + Park transforms
  * dq current control -> two PI loops (id = active, iq = reactive)
                          with grid-voltage feed-forward + cross-decoupling
  * averaged inverter  -> the PWM stage is modelled by its cycle-average
                          output voltage (valid below f_sw/2)

Physical plant = full 6-state LCL filter integrated in the stationary
alpha-beta frame (i1, vC, i2 on each axis) with a series damping resistor.

The run demonstrates:
  1. PLL locking onto the grid despite a 0.6 rad initial phase error
  2. A step to 10 kW active power  (id reference)
  3. A step to  3 kVAr reactive power (iq reference) -> decoupled control
  4. Grid current staying sinusoidal and in-phase (unity PF before the Q step)

Requires: numpy, matplotlib   (no scipy needed)
=================================================================
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")          # remove for interactive plt.show() in VS Code
import matplotlib.pyplot as plt

# =================================================================
# Plant + grid parameters  (match lcl_filter_design.py)
# =================================================================
L1, R1 = 3.8e-3, 0.10          # inverter-side inductor  [H, ohm]
Cf, Rd = 9.9e-6, 2.98          # filter cap + damping    [F, ohm]
L2, R2 = 1.0e-3, 0.05          # grid-side inductor      [H, ohm]

f_grid = 50.0
w_grid = 2 * np.pi * f_grid
V_ph_pk = np.sqrt(2) * 400.0 / np.sqrt(3)      # phase peak = 326.6 V
Vdc = 750.0                                    # DC link (comfortable SVPWM headroom)
Lt = L1 + L2                                   # effective inductance for control

# =================================================================
# Controller gains
# =================================================================
# Current loop uses INVERTER-SIDE current (i1) feedback. Controlling i1 (rather
# than the grid current i2) is the standard robust choice for an LCL filter: the
# i1/Vinv plant is inherently well damped, so the loop stays stable without extra
# active damping. PI zero cancels the L1/R1 plant pole -> crossover ~600 Hz.
wc_i = 2 * np.pi * 600.0
Kp_i = L1 * wc_i                               # ~14
Ki_i = R1 * wc_i                               # PI zero at R1/L1

# SRF-PLL: 2nd-order loop, wn ~ 2*pi*25 Hz, zeta = 0.707
wn_pll, zeta_pll = 2 * np.pi * 25.0, 0.707
Kp_pll = 2 * zeta_pll * wn_pll
Ki_pll = wn_pll ** 2

# =================================================================
# Simulation setup
# =================================================================
dt = 5e-6                       # 200 kHz solver step (stable for the LCL)
T_end = 0.26
N = int(T_end / dt)
phi0 = 0.6                      # initial grid phase offset the PLL must catch

# reference schedule — power targets ramped over 5 ms to avoid a proportional
# "kick" that would momentarily saturate the modulator on a hard step.
def _ramp(t, t0, target, tr=0.005):
    if t < t0:
        return 0.0
    if t < t0 + tr:
        return target * (t - t0) / tr
    return target

def references(t):
    P_ref = _ramp(t, 0.06, 10_000.0)           # 10 kW active, step at 60 ms
    Q_ref = _ramp(t, 0.15, 3_000.0)            # 3 kVAr reactive, step at 150 ms
    id_ref = P_ref / (1.5 * V_ph_pk)           # d-axis = active current
    iq_ref = -Q_ref / (1.5 * V_ph_pk)          # q-axis = reactive current
    return id_ref, iq_ref, P_ref, Q_ref

# plant states (alpha, beta)
i1a = i1b = vca = vcb = i2a = i2b = 0.0
# controller memories
th_pll = 0.0
integ_pll = 0.0
integ_d = integ_q = 0.0

# logs (decimated for plotting)
dec = 4
log = {k: [] for k in ("t", "va", "vb", "vc", "ia", "ib", "ic",
                        "id", "iq", "idr", "iqr", "P", "Q", "fpll", "ang_err")}

inv_sqrt3 = 1.0 / np.sqrt(3)
n_sat = 0                       # diagnostic: how often the modulator saturates

for k in range(N):
    t = k * dt

    # ---- grid voltage (alpha-beta), with initial phase offset ----
    thg = w_grid * t + phi0
    vga = V_ph_pk * np.cos(thg)
    vgb = V_ph_pk * np.sin(thg)

    # ---- SRF-PLL : estimate grid angle ----
    c, s = np.cos(th_pll), np.sin(th_pll)
    vd_pll = vga * c + vgb * s
    vq_pll = -vga * s + vgb * c
    err_pll = vq_pll / V_ph_pk                 # normalised (~ sin of angle error)
    integ_pll += err_pll * dt
    w_pll = w_grid + Kp_pll * err_pll + Ki_pll * integ_pll
    th_pll += w_pll * dt
    if th_pll > 2 * np.pi:
        th_pll -= 2 * np.pi

    # ---- measure both currents in dq (Park with PLL angle) ----
    i1d = i1a * c + i1b * s          # inverter-side (the controlled variable)
    i1q = -i1a * s + i1b * c
    i2d = i2a * c + i2b * s          # grid-side (for the delivered-power readout)
    i2q = -i2a * s + i2b * c

    # ---- current references (grid targets + capacitor-current feed-forward) ----
    id_ref, iq_ref, P_ref, Q_ref = references(t)
    iq_ref += w_grid * Cf * V_ph_pk     # supply the filter cap's own reactive current
                                        # so the GRID still receives the Q target

    # ---- dq PI current controllers on i1 + decoupling + grid feed-forward ----
    e_d = id_ref - i1d
    e_q = iq_ref - i1q
    integ_d += e_d * dt
    integ_q += e_q * dt
    Vd = vd_pll + Kp_i * e_d + Ki_i * integ_d - w_grid * L1 * i1q
    Vq = vq_pll + Kp_i * e_q + Ki_i * integ_q + w_grid * L1 * i1d

    # ---- inverse Park -> inverter voltage command (alpha-beta) ----
    Vinva = Vd * c - Vq * s
    Vinvb = Vd * s + Vq * c
    # SVPWM linear limit  |V| <= Vdc/sqrt(3)  (averaged inverter)
    vmax = Vdc * inv_sqrt3
    vmag = np.hypot(Vinva, Vinvb)
    if vmag > vmax:
        Vinva *= vmax / vmag
        Vinvb *= vmax / vmag
        integ_d -= e_d * dt                    # conditional-integration anti-windup
        integ_q -= e_q * dt
        n_sat += 1

    # ---- LCL plant dynamics (forward Euler, alpha & beta) ----
    # capacitor-branch voltage includes the series damping resistor Rd
    vc_br_a = vca + Rd * (i1a - i2a)
    vc_br_b = vcb + Rd * (i1b - i2b)
    di1a = (Vinva - vc_br_a - R1 * i1a) / L1
    di1b = (Vinvb - vc_br_b - R1 * i1b) / L1
    dvca = (i1a - i2a) / Cf
    dvcb = (i1b - i2b) / Cf
    di2a = (vc_br_a - vga - R2 * i2a) / L2
    di2b = (vc_br_b - vgb - R2 * i2b) / L2
    i1a += di1a * dt; i1b += di1b * dt
    vca += dvca * dt; vcb += dvcb * dt
    i2a += di2a * dt; i2b += di2b * dt

    # ---- power delivered to the grid ----
    P = 1.5 * (vd_pll * i2d + vq_pll * i2q)
    Q = 1.5 * (vq_pll * i2d - vd_pll * i2q)

    # ---- log (decimated) ----
    if k % dec == 0:
        vc_ = -0.5 * vga - (np.sqrt(3) / 2) * vgb
        vc2 = -0.5 * vga + (np.sqrt(3) / 2) * vgb
        ic_ = -0.5 * i2a - (np.sqrt(3) / 2) * i2b
        ic2 = -0.5 * i2a + (np.sqrt(3) / 2) * i2b
        log["t"].append(t * 1e3)               # ms
        log["va"].append(vga);  log["vb"].append(vc2); log["vc"].append(vc_)
        log["ia"].append(i2a);  log["ib"].append(ic2); log["ic"].append(ic_)
        log["id"].append(i1d);  log["iq"].append(i1q)
        log["idr"].append(id_ref); log["iqr"].append(iq_ref)
        log["P"].append(P / 1000); log["Q"].append(Q / 1000)
        log["fpll"].append(w_pll / (2 * np.pi))
        log["ang_err"].append(np.degrees(np.arcsin(np.clip(err_pll, -1, 1))))

d = {k: np.asarray(v) for k, v in log.items()}

# =================================================================
# Report
# =================================================================
tail = d["t"] > 230                            # last ~30 ms (settled)
print("=== Grid-Tied Inverter — closed-loop results ===")
print(f"  PLL locked frequency : {np.mean(d['fpll'][tail]):.3f} Hz  (target 50)")
print(f"  Settled active power : {np.mean(d['P'][tail]):.2f} kW  (ref 10.0)")
print(f"  Settled reactive pwr : {np.mean(d['Q'][tail]):.2f} kVAr (ref 3.0)")
print(f"  id  final vs ref     : {np.mean(d['id'][tail]):.2f} / "
      f"{d['idr'][-1]:.2f} A")
print(f"  iq  final vs ref     : {np.mean(d['iq'][tail]):.2f} / "
      f"{d['iqr'][-1]:.2f} A")
print(f"  modulator saturated  : {100*n_sat/N:.1f}% of run "
      f"(should be ~0% at steady state)")
print("================================================")

# =================================================================
# Dashboard
# =================================================================
fig, ax = plt.subplots(3, 2, figsize=(14, 11))
fig.suptitle("3-Phase Grid-Tied Inverter with LCL Filter — Vector Control",
             fontsize=15, fontweight="bold")

ax[0, 0].plot(d["t"], d["va"], lw=0.7); ax[0, 0].plot(d["t"], d["vb"], lw=0.7)
ax[0, 0].plot(d["t"], d["vc"], lw=0.7)
ax[0, 0].set_title("Grid voltage (3-phase)"); ax[0, 0].set_ylabel("V [V]")

ax[0, 1].plot(d["t"], d["ia"], lw=0.7); ax[0, 1].plot(d["t"], d["ib"], lw=0.7)
ax[0, 1].plot(d["t"], d["ic"], lw=0.7)
ax[0, 1].axvline(60, color="k", ls=":", lw=0.8)
ax[0, 1].axvline(150, color="k", ls=":", lw=0.8)
ax[0, 1].set_title("Injected grid current (steps at 60 & 150 ms)")
ax[0, 1].set_ylabel("I [A]")

ax[1, 0].plot(d["t"], d["idr"], "k--", lw=1.2, label="id ref")
ax[1, 0].plot(d["t"], d["id"], color="tab:blue", lw=1.0, label="id (active)")
ax[1, 0].set_title("d-axis current — active power control")
ax[1, 0].set_ylabel("id [A]"); ax[1, 0].legend(loc="lower right", fontsize=8)

ax[1, 1].plot(d["t"], d["iqr"], "k--", lw=1.2, label="iq ref")
ax[1, 1].plot(d["t"], d["iq"], color="tab:red", lw=1.0, label="iq (reactive)")
ax[1, 1].set_title("q-axis current — reactive power control")
ax[1, 1].set_ylabel("iq [A]"); ax[1, 1].legend(loc="lower left", fontsize=8)

ax[2, 0].plot(d["t"], d["P"], color="tab:green", lw=1.2, label="P [kW]")
ax[2, 0].plot(d["t"], d["Q"], color="tab:purple", lw=1.2, label="Q [kVAr]")
ax[2, 0].axhline(10, color="tab:green", ls=":", lw=0.8)
ax[2, 0].axhline(3, color="tab:purple", ls=":", lw=0.8)
ax[2, 0].set_title("Active & reactive power delivered to grid")
ax[2, 0].set_ylabel("P / Q"); ax[2, 0].legend(loc="center right", fontsize=8)

ax[2, 1].plot(d["t"], d["fpll"], color="tab:orange", lw=1.0)
ax[2, 1].axhline(50, color="k", ls=":", lw=0.8)
ax[2, 1].set_ylim(45, 60)
ax[2, 1].set_title("SRF-PLL frequency locking to 50 Hz")
ax[2, 1].set_ylabel("f_PLL [Hz]")

for a in ax.ravel():
    a.set_xlabel("Time [ms]"); a.grid(alpha=0.3)

fig.tight_layout(rect=[0, 0, 1, 0.97])
fig.savefig("grid_tied_inverter_results.png", dpi=130)
print("Saved -> grid_tied_inverter_results.png")
# plt.show()      # <- uncomment for interactive use in VS Code
