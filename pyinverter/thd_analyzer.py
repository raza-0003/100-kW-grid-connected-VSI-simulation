"""
thd_analyzer.py
===============
FFT & IEEE 519 THD analyzer, RMS values, Active/Reactive/Apparent Power, Power Factor,
and overall conversion efficiency calculator.
Python equivalent of analyze_thd_efficiency.m.
"""

import numpy as np
from typing import Dict, Tuple

def analyze_thd_efficiency(t: np.ndarray, ia_grid: np.ndarray, va_grid: np.ndarray,
                           Pdc: float, f0: float = 50.0, n_cycles: int = 5) -> Dict[str, float]:
    """
    Computes grid current harmonic THD per IEEE 519 standard along with power metrics.
    Inputs:
        t: Time vector [s]
        ia_grid: Phase-A grid current array [A]
        va_grid: Phase-A grid voltage array [V]
        Pdc: Mean DC input power [W]
        f0: Fundamental frequency [Hz] (50 Hz)
        n_cycles: Number of fundamental cycles for FFT evaluation
    Returns:
        Dictionary of computed electrical metrics and FFT spectrum data.
    """
    if len(t) < 10:
        return {
            "THD_pct": 0.0, "I_fund_pk": 0.0, "Irms": 0.0, "Vrms": 0.0,
            "P_active_W": 0.0, "Q_react_var": 0.0, "S_apparent": 0.0,
            "PF": 1.0, "efficiency": 0.0
        }

    dt_avg = float(np.mean(np.diff(t)))
    fs = 1.0 / dt_avg

    # Extract steady-state cycles
    samples_per_cycle = int(round(fs / f0))
    N_total = n_cycles * samples_per_cycle

    if len(ia_grid) < N_total:
        ia = np.asarray(ia_grid)
        va = np.asarray(va_grid)
        Ns = len(ia)
    else:
        ia = np.asarray(ia_grid[-N_total:])
        va = np.asarray(va_grid[-N_total:])
        Ns = N_total

    # Single-sided FFT spectrum
    X = np.fft.fft(ia)
    half = Ns // 2
    Xmag = np.abs(X[:half]) * (2.0 / Ns)
    df = fs / Ns
    kf = int(round(f0 / df))

    # Fundamental amplitude
    if kf < len(Xmag):
        I1 = Xmag[kf]
    else:
        I1 = 1e-6

    if I1 < 1e-6:
        I1 = 1e-6

    # Harmonics (exclude DC and fundamental)
    harm = np.copy(Xmag)
    harm[0] = 0.0                       # remove DC
    if kf < len(harm):
        harm[kf] = 0.0                  # remove fundamental

    # IEEE 519 THD percentage
    THD = (np.sqrt(np.sum(harm ** 2)) / I1) * 100.0

    # Electrical quantities
    Irms = float(np.sqrt(np.mean(ia ** 2)))
    Vrms = float(np.sqrt(np.mean(va ** 2)))
    P3 = 3.0 * float(np.mean(va * ia))            # Total 3-phase active power
    S3 = 3.0 * Vrms * Irms                         # Total 3-phase apparent power

    if S3 > 1e-3:
        PF = float(np.clip(P3 / S3, -1.0, 1.0))
    else:
        PF = 1.0

    Q3 = float(np.sqrt(max(S3**2 - P3**2, 0.0)))
    
    if Pdc > 1e-3:
        eff = (P3 / Pdc) * 100.0
    else:
        eff = 0.0

    freqs = np.linspace(0, half * df, half)

    return {
        "THD_pct": float(THD),
        "I_fund_pk": float(I1),
        "Irms": float(Irms),
        "Vrms": float(Vrms),
        "P_active_W": float(P3),
        "Q_react_var": float(Q3),
        "S_apparent": float(S3),
        "PF": float(PF),
        "efficiency": float(eff),
        "freqs": freqs,
        "fft_mag": Xmag
    }
