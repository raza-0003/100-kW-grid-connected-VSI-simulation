"""
lcl_filter_design.py
=====================
100 kW LCL FILTER DESIGN + FREQUENCY-RESPONSE BODE ANALYSIS
for a 3-phase grid-tied voltage-source inverter.

Why an LCL (not a single L)?
  * A plain L filter rolls off at only -20 dB/decade.
  * An LCL rolls off at -60 dB/decade beyond its resonance, killing
    switching-frequency ripple with far less total inductance.
  * Passive damping resistor Rd tames the LCL resonance peak.

This script:
  1. Uses the master 100 kW / 415 V / 800 V DC system ratings.
  2. Computes the resonance frequency and checks the safe band
     (10*f_grid  <  f_res  <  0.5*f_sw).
  3. Plots Bode transfer function i_grid(s) / v_inv(s) for:
       - LCL undamped   - LCL with Rd   - equivalent single-L filter
  4. Quantifies switching-ripple attenuation (LCL vs L).
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# =================================================================
# 1. Master 100 kW System Ratings
# =================================================================
P_rated = 100_000.0        # Rated active power [W]
V_ll    = 415.0            # Grid line-to-line RMS [V]
f_grid  = 50.0             # Grid frequency [Hz]
f_sw    = 10_000.0         # Switching frequency [Hz]
Vdc     = 800.0            # DC-link voltage [V]

w_grid  = 2 * np.pi * f_grid
V_ph    = V_ll / np.sqrt(3)                 # Phase RMS = 239.6 V
I_rated = P_rated / (np.sqrt(3) * V_ll)     # Rated line current RMS = 139.1 A

# Per-unit base values
Z_base = V_ll**2 / P_rated                  # 1.722 ohm
C_base = 1.0 / (w_grid * Z_base)            # 1848 uF
L_base = Z_base / w_grid                    # 5.48 mH

# =================================================================
# 2. 100 kW LCL Filter Components
# =================================================================
L1 = 2.0e-3                                 # Converter-side inductor [H]
L2 = 1.0e-3                                 # Grid-side inductor [H]
Cf = 20.0e-6                                # Filter capacitor [F]
Rd = 1.0                                    # Passive damping resistor [ohm]

R1, R2 = 0.05, 0.03                         # Parasitic ESRs [ohm]

# Resonance frequency
w_res = np.sqrt((L1 + L2) / (L1 * L2 * Cf))
f_res = w_res / (2 * np.pi)                 # ~1378 Hz

# Damping guideline
Rd_rule = 1.0 / (3.0 * w_res * Cf)          # ~1.92 ohm

# =================================================================
# 3. Transfer Functions: i2(s) / Vinv(s)
# =================================================================
def lcl_tf(f, damped=True):
    """Grid current / inverter voltage for the LCL filter."""
    s = 1j * 2 * np.pi * f
    rd = Rd if damped else 0.0
    num = s * rd * Cf + 1.0
    den = (s**3 * L1 * L2 * Cf
           + s**2 * rd * Cf * (L1 + L2)
           + s * (L1 + L2))
    return num / den

def l_tf(f):
    """Grid current / inverter voltage for an equivalent single L = L1+L2."""
    s = 1j * 2 * np.pi * f
    return 1.0 / (s * (L1 + L2) + (R1 + R2))

freq = np.logspace(1, 5.3, 4000)
mag_lcl_u = 20 * np.log10(np.abs([lcl_tf(f, damped=False) for f in freq]))
mag_lcl_d = 20 * np.log10(np.abs([lcl_tf(f, damped=True)  for f in freq]))
mag_l     = 20 * np.log10(np.abs([l_tf(f) for f in freq]))

# Attenuation at switching frequency
att_lcl = 20 * np.log10(np.abs(lcl_tf(f_sw, damped=True)))
att_l   = 20 * np.log10(np.abs(l_tf(f_sw)))
extra_att_dB = att_l - att_lcl
ripple_ratio = 10 ** (-extra_att_dB / 20)

# =================================================================
# 4. Design Report Output
# =================================================================
print("="*65)
print(" === 100 kW 3-Phase Grid-Tied Inverter — LCL Filter Design ===")
print("="*65)
print(f"  Rated Power         : {P_rated/1000:.1f} kW")
print(f"  Grid                : {V_ll:.0f} V L-L, {f_grid:.0f} Hz (I_rated = {I_rated:.1f} A rms)")
print(f"  Switching Frequency : {f_sw/1000:.1f} kHz, Vdc = {Vdc:.0f} V")
print(f"  Base Values         : Z={Z_base:.2f} ohm, L={L_base*1e3:.2f} mH, C={C_base*1e6:.0f} uF")
print("  -------------------------------------------------------------")
print(f"  L1 (inverter side)  : {L1*1e3:.2f} mH")
print(f"  Cf (filter cap)     : {Cf*1e6:.2f} uF ({Cf/C_base*100:.2f}% of base)")
print(f"  L2 (grid side)      : {L2*1e3:.2f} mH")
print(f"  Rd (damping)        : {Rd:.2f} ohm (Guideline: {Rd_rule:.2f} ohm)")
print(f"  Resonance Frequency : {f_res:.0f} Hz")
print(f"  Safe Band Check     : {10*f_grid:.0f} Hz < {f_res:.0f} Hz < {f_sw/2:.0f} Hz -> "
      f"{'OK' if 10*f_grid < f_res < f_sw/2 else 'ADJUST'}")
print("  -------------------------------------------------------------")
print(f"  Attenuation @ {f_sw/1000:.0f} kHz : LCL {att_lcl:.1f} dB vs L {att_l:.1f} dB")
print(f"  LCL passes only {ripple_ratio*100:.2f}% of switching ripple vs single L ({extra_att_dB:.1f} dB better)")
print("="*65)

# =================================================================
# 5. Plot Bode Response & Attenuation
# =================================================================
fig, ax = plt.subplots(1, 2, figsize=(14, 5.5))
fig.suptitle("100 kW LCL Filter Design — Grid Current / Inverter Voltage",
             fontsize=14, fontweight="bold")

# (1) Bode magnitude comparison
ax[0].semilogx(freq, mag_l, color="tab:gray", lw=1.4, ls="--",
               label="Single-L filter (-20 dB/dec)")
ax[0].semilogx(freq, mag_lcl_u, color="tab:red", lw=1.0, alpha=0.6,
               label="LCL undamped (resonance peak)")
ax[0].semilogx(freq, mag_lcl_d, color="tab:blue", lw=1.6,
               label="LCL with Rd damping (-60 dB/dec)")
ax[0].axvline(f_grid, color="green", lw=1, ls=":", label=f"grid {f_grid:.0f} Hz")
ax[0].axvline(f_res, color="orange", lw=1, ls=":", label=f"resonance {f_res:.0f} Hz")
ax[0].axvline(f_sw, color="purple", lw=1, ls=":", label=f"switching {f_sw/1000:.0f} kHz")
ax[0].set_xlabel("Frequency [Hz]")
ax[0].set_ylabel("Magnitude [dB]")
ax[0].set_title("Frequency response — LCL rolls off 3x faster")
ax[0].grid(True, which="both", alpha=0.3)
ax[0].legend(fontsize=8, loc="lower left")
ax[0].set_ylim(-160, 20)

# (2) Switching ripple attenuation bar chart
ax[1].bar(["Single-L", "LCL + Rd"], [att_l, att_lcl],
          color=["tab:gray", "tab:blue"])
ax[1].set_title(f"Attenuation at f_sw = {f_sw/1000:.0f} kHz (more negative = better)")
ax[1].set_ylabel("Gain at f_sw [dB]")
for i, v in enumerate([att_l, att_lcl]):
    ax[1].text(i, v, f"{v:.1f} dB", ha="center",
               va="top" if v < 0 else "bottom", fontweight="bold")
ax[1].grid(alpha=0.3, axis="y")
ax[1].text(0.5, min(att_l, att_lcl)*0.55,
           f"LCL lets through only\n{ripple_ratio*100:.2f}% of the ripple\n"
           f"({extra_att_dB:.1f} dB better)",
           ha="center", fontsize=10, bbox=dict(boxstyle="round", fc="lightyellow"))

fig.tight_layout(rect=[0, 0, 1, 0.95])
fig.savefig("lcl_filter_design.png", dpi=130)
print("Saved -> lcl_filter_design.png")
