"""
run_100kw_simulation.py
========================
Main Command-Line Driver for the 100 kW Grid-Connected VSI Simulation Package.

Usage:
  python run_100kw_simulation.py               # Runs all 7 cases and generates summary dashboard
  python run_100kw_simulation.py --case 1       # Runs Case 1 (Nominal 100 kW) and plots detailed results
  python run_100kw_simulation.py --case 6       # Runs Case 6 (0.95 Lagging PF)
"""

import sys
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import pyinverter

def plot_case_dashboard(res: dict, filename: str = "grid_inverter_100kw_results.png"):
    """Generates a high-resolution 6-panel dashboard plot for a simulation case."""
    t_ms = res["t"] * 1e3
    case_name = res["case_name"]
    m = res["metrics"]
    l = res["losses"]

    fig, ax = plt.subplots(3, 2, figsize=(14, 11))
    fig.suptitle(f"100 kW Grid-Connected VSI Vector Control — {case_name}\n"
                 f"THD: {m['THD_pct']:.2f}% | Power: {m['P_active_W']/1e3:.1f} kW | "
                 f"PF: {m['PF']:.3f} | Eff: {m['efficiency']:.1f}% | Loss: {l['P_total']:.0f} W",
                 fontsize=14, fontweight="bold")

    # 1. Grid Voltage
    ax[0, 0].plot(t_ms, res["va"], label="va", lw=0.9)
    ax[0, 0].plot(t_ms, res["vb"], label="vb", lw=0.9)
    ax[0, 0].plot(t_ms, res["vc"], label="vc", lw=0.9)
    ax[0, 0].set_title("3-Phase Grid Line-to-Neutral Voltage [V]")
    ax[0, 0].set_ylabel("Voltage [V]")
    ax[0, 0].legend(loc="upper right", fontsize=8)

    # 2. Grid Current
    ax[0, 1].plot(t_ms, res["ia"], label="ia", lw=0.9)
    ax[0, 1].plot(t_ms, res["ib"], label="ib", lw=0.9)
    ax[0, 1].plot(t_ms, res["ic"], label="ic", lw=0.9)
    ax[0, 1].set_title("Injected 3-Phase Grid Current [A]")
    ax[0, 1].set_ylabel("Current [A]")
    ax[0, 1].legend(loc="upper right", fontsize=8)

    # 3. d-axis Current (Active)
    ax[1, 0].plot(t_ms, res["id_ref"], "k--", label="id ref", lw=1.2)
    ax[1, 0].plot(t_ms, res["id"], color="tab:blue", label="id measured", lw=1.0)
    ax[1, 0].set_title("d-axis Current Control (Active Power)")
    ax[1, 0].set_ylabel("id [A]")
    ax[1, 0].legend(loc="lower right", fontsize=8)

    # 4. q-axis Current (Reactive)
    ax[1, 1].plot(t_ms, res["iq_ref"], "k--", label="iq ref", lw=1.2)
    ax[1, 1].plot(t_ms, res["iq"], color="tab:red", label="iq measured", lw=1.0)
    ax[1, 1].set_title("q-axis Current Control (Reactive Power)")
    ax[1, 1].set_ylabel("iq [A]")
    ax[1, 1].legend(loc="lower right", fontsize=8)

    # 5. Power & DC Link
    ax[2, 0].plot(t_ms, res["P"] / 1e3, color="tab:green", label="P [kW]", lw=1.2)
    ax[2, 0].plot(t_ms, res["Q"] / 1e3, color="tab:purple", label="Q [kVAr]", lw=1.2)
    ax[2, 0].set_title("Delivered Active (P) & Reactive (Q) Power")
    ax[2, 0].set_ylabel("Power [kW / kVAr]")
    ax[2, 0].legend(loc="center right", fontsize=8)

    # 6. DC Voltage & PLL Freq
    ax[2, 1].plot(t_ms, res["Vdc"], color="tab:orange", label="Vdc [V]", lw=1.2)
    ax[2, 1].axhline(800, color="k", ls=":", lw=0.8, label="Vdc ref (800 V)")
    ax[2, 1].set_title("DC-Link Voltage Dynamics [V]")
    ax[2, 1].set_ylabel("Vdc [V]")
    ax[2, 1].legend(loc="lower right", fontsize=8)

    for a in ax.ravel():
        a.set_xlabel("Time [ms]")
        a.grid(True, alpha=0.3)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(filename, dpi=130)
    plt.close(fig)
    print(f"Saved dashboard plot -> {filename}")

def plot_thd_spectrum(res: dict, filename: str = "thd_spectrum_100kw.png"):
    """Plots FFT Harmonic spectrum of the grid current."""
    m = res["metrics"]
    freqs = m.get("freqs")
    fft_mag = m.get("fft_mag")

    if freqs is None or fft_mag is None:
        return

    fig, ax = plt.subplots(figsize=(10, 4.5))
    mask = freqs <= 3000                        # up to 3 kHz harmonics
    ax.bar(freqs[mask], fft_mag[mask], width=15, color="tab:cyan", edgecolor="tab:blue", alpha=0.8)
    ax.set_title(f"IEEE 519 Grid Current FFT Spectrum ({res['case_name']}) — THD = {m['THD_pct']:.2f}%",
                 fontsize=12, fontweight="bold")
    ax.set_xlabel("Frequency [Hz]")
    ax.set_ylabel("Current Amplitude [A peak]")
    ax.grid(True, alpha=0.3)

    # Highlight fundamental & key harmonics
    ax.annotate(f"Fundamental (50 Hz)\n{m['I_fund_pk']:.1f} A", xy=(50, m['I_fund_pk']),
                xytext=(200, m['I_fund_pk']*0.85),
                arrowprops=dict(facecolor='black', shrink=0.05, width=1, headwidth=6))

    fig.tight_layout()
    fig.savefig(filename, dpi=130)
    plt.close(fig)
    print(f"Saved FFT spectrum plot -> {filename}")

def main():
    parser = argparse.ArgumentParser(description="100 kW Grid-Connected VSI Python Simulator")
    parser.add_argument("--case", type=int, choices=range(1, 8), help="Specific test case ID (1 to 7)")
    args = parser.parse_args()

    if args.case:
        print(f"\n--- Running Case {args.case} ---")
        res = pyinverter.run_simulation_case(args.case)
        plot_case_dashboard(res, f"grid_inverter_case_{args.case}_results.png")
        plot_thd_spectrum(res, f"grid_inverter_case_{args.case}_spectrum.png")
    else:
        results = pyinverter.run_all_cases()
        # Plot dashboard for Case 1 (Nominal) and Case 6 (Reactive)
        plot_case_dashboard(results[0], "grid_inverter_100kw_results.png")
        plot_thd_spectrum(results[0], "thd_spectrum_100kw.png")

if __name__ == "__main__":
    main()
