import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

fig, ax = plt.subplots(figsize=(18, 11))
ax.set_xlim(0, 18)
ax.set_ylim(0, 11)
ax.axis("off")
fig.patch.set_facecolor("white")

colors = {
    "power": "#e8f1fb",
    "filter": "#eaf7ee",
    "control": "#fff3d6",
    "measure": "#f3eafa",
    "fault": "#fde8e8",
}

def box(x, y, w, h, text, color, size=10):
    patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08",
                           linewidth=1.4, edgecolor="#263238", facecolor=color)
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=size, color="#172027", wrap=True)

def arrow(x1, y1, x2, y2, label=None, color="#263238", style="-|>", lw=1.6):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=14, linewidth=lw, color=color,
                                 connectionstyle="arc3,rad=0.0"))
    if label:
        ax.text((x1+x2)/2, (y1+y2)/2 + 0.16, label, ha="center", va="bottom",
                fontsize=8, color=color, bbox=dict(facecolor="white", edgecolor="none", pad=1))

ax.text(9, 10.65, "100 kW Grid-Tied VSI - Simulink Wiring Reference", ha="center",
        fontsize=18, fontweight="bold", color="#172027")
ax.text(9, 10.28, "Power circuit on top | Control and measurement signals below",
        ha="center", fontsize=10, color="#546e7a")

# Power circuit
box(0.45, 7.8, 1.65, 1.0, "DC Voltage\nSource\nVdc = 800 V", colors["power"])
box(2.8, 7.8, 1.65, 1.0, "DC Link\nCapacitor\nCdc", colors["power"])
box(5.25, 7.55, 2.0, 1.5, "Universal Bridge\n3-phase\nIGBT/Diode", colors["power"], 11)
box(8.0, 7.8, 1.55, 1.0, "L1\nconverter-side", colors["filter"])
box(10.2, 7.8, 1.45, 1.0, "Cf + Rd\nfilter branch", colors["filter"])
box(12.35, 7.8, 1.55, 1.0, "L2\ngrid-side", colors["filter"])
box(14.55, 7.8, 1.65, 1.0, "3-phase grid\nsource + breaker", colors["power"])

arrow(2.1, 8.3, 2.8, 8.3, "+ DC")
arrow(4.45, 8.3, 5.25, 8.3, "DC bus")
arrow(7.25, 8.3, 8.0, 8.3, "abc")
arrow(9.55, 8.3, 10.2, 8.3, "filter node")
arrow(11.65, 8.3, 12.35, 8.3)
arrow(13.9, 8.3, 14.55, 8.3, "grid abc")

# capacitor branch
box(10.35, 6.25, 1.15, 0.65, "Cf + Rd\nto neutral", colors["filter"], 8)
arrow(10.93, 7.8, 10.93, 6.9, color="#2e7d32")

# control chain
box(0.45, 4.75, 1.85, 0.9, "Vabc grid\nmeasurement", colors["measure"])
box(2.95, 4.75, 1.65, 0.9, "SRF-PLL\ntheta, w, Vd, Vq", colors["control"])
box(5.25, 4.75, 1.75, 0.9, "abc -> dq\nId, Iq", colors["control"])
box(7.7, 4.75, 1.85, 0.9, "DC-link PI\nId_ref", colors["control"])
box(10.2, 4.75, 2.0, 0.9, "dq current PI\nVd_ref, Vq_ref", colors["control"])
box(12.8, 4.75, 1.85, 0.9, "inverse Park\nValpha, Vbeta", colors["control"])
box(15.2, 4.75, 1.95, 0.9, "SVPWM + PWM\n6 gate signals", colors["control"])

arrow(2.3, 5.2, 2.95, 5.2, "Vabc", color="#6a1b9a")
arrow(4.6, 5.2, 5.25, 5.2, "theta", color="#ef6c00")
arrow(7.0, 5.2, 7.7, 5.2, "Vdc", color="#ef6c00")
arrow(9.55, 5.2, 10.2, 5.2, "Id_ref", color="#ef6c00")
arrow(12.2, 5.2, 12.8, 5.2, "Vdq", color="#ef6c00")
arrow(14.65, 5.2, 15.2, 5.2, "duty", color="#ef6c00")
arrow(16.18, 5.65, 6.25, 7.55, "g", color="#c62828", lw=2.0)

# feedback and references
box(0.7, 2.65, 1.65, 0.8, "Vdc measurement", colors["measure"])
box(3.1, 2.65, 1.65, 0.8, "Vdc_ref\n800 V", colors["measure"])
box(5.55, 2.65, 1.65, 0.8, "Iq_ref\n0 or case value", colors["measure"])
box(8.0, 2.65, 1.7, 0.8, "Iabc grid\nmeasurement", colors["measure"])
box(10.5, 2.65, 1.65, 0.8, "theta\nfrom PLL", colors["measure"])
box(13.0, 2.65, 2.0, 0.8, "To Workspace\ntout, currents, Vdc", colors["measure"])
box(15.6, 2.65, 1.55, 0.8, "Scopes\nTHD/PF", colors["measure"])

arrow(1.55, 3.45, 8.85, 4.75, "Vdc_meas", color="#6a1b9a")
arrow(3.9, 3.45, 8.55, 4.75, "Vdc_ref", color="#6a1b9a")
arrow(6.35, 3.45, 11.15, 4.75, "Iq_ref", color="#6a1b9a")
arrow(8.85, 3.45, 6.1, 4.75, "Iabc", color="#6a1b9a")
arrow(11.3, 3.45, 13.7, 4.75, "theta", color="#6a1b9a")
arrow(9.7, 3.1, 13.0, 3.1, "logged signals", color="#6a1b9a")
arrow(15.0, 3.05, 15.6, 3.05, color="#6a1b9a")

# measurement taps from power circuit
arrow(15.35, 7.8, 1.4, 5.65, "Vabc", color="#6a1b9a", lw=1.3)
arrow(13.1, 7.8, 8.8, 3.45, "Iabc", color="#6a1b9a", lw=1.3)
arrow(3.6, 7.8, 1.5, 3.45, "Vdc", color="#6a1b9a", lw=1.3)

ax.text(0.5, 1.35, "Build order: 1) power circuit  2) measurements  3) PLL and dq transforms  4) controllers  5) SVPWM/gates  6) scopes/logging",
        fontsize=10, color="#37474f")
ax.text(0.5, 0.88, "Important: use Specialized Power Systems blocks consistently with powergui, or add the required Solver Configuration for Simscape physical blocks.",
        fontsize=9, color="#b71c1c")

plt.tight_layout()
fig.savefig("GridInverterVSI_wiring_reference.png", dpi=160, bbox_inches="tight")
print("Saved GridInverterVSI_wiring_reference.png")
