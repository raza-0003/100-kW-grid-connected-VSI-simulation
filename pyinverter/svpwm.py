"""
svpwm.py
========
Space-Vector PWM (SVPWM) via Min-Max Zero-Sequence Injection.
Python equivalent of svpwm.m.
"""

import numpy as np
from typing import Tuple

def min_max_svpwm(Valpha: float, Vbeta: float, Vdc: float) -> Tuple[float, float, float]:
    """
    Computes per-phase SVPWM duty cycles [0, 1] using min-max zero-sequence injection.
    Inputs:
        Valpha, Vbeta: Stationary-frame voltage commands [V]
        Vdc: Measured DC-link voltage [V]
    Returns:
        Da, Db, Dc: Duty cycles for phases A, B, C in range [0, 1]
    """
    # Inverse Clarke transform (alpha-beta -> abc)
    Va = Valpha
    Vb = -0.5 * Valpha + (np.sqrt(3) / 2.0) * Vbeta
    Vc = -0.5 * Valpha - (np.sqrt(3) / 2.0) * Vbeta

    # Zero-sequence (min-max) injection
    Vmax = max(Va, Vb, Vc)
    Vmin = min(Va, Vb, Vc)
    Voff = -0.5 * (Vmax + Vmin)
    
    Va_mod = Va + Voff
    Vb_mod = Vb + Voff
    Vc_mod = Vc + Voff

    # Normalise duty cycle about 0.5 center offset
    if Vdc > 1e-3:
        Da = Va_mod / Vdc + 0.5
        Db = Vb_mod / Vdc + 0.5
        Dc = Vc_mod / Vdc + 0.5
    else:
        Da = Db = Dc = 0.5

    # Saturate to valid modulator range [0, 1]
    Da = float(np.clip(Da, 0.0, 1.0))
    Db = float(np.clip(Db, 0.0, 1.0))
    Dc = float(np.clip(Dc, 0.0, 1.0))

    return Da, Db, Dc

def duty_to_average_voltage(Da: float, Db: float, Dc: float, Vdc: float) -> Tuple[float, float, float]:
    """
    Converts duty cycles back to phase-to-neutral terminal voltages (cycle average).
    """
    Van = (2.0 * Da - Db - Dc) * (Vdc / 3.0)
    Vbn = (2.0 * Db - Da - Dc) * (Vdc / 3.0)
    Vcn = (2.0 * Dc - Da - Db) * (Vdc / 3.0)
    return Van, Vbn, Vcn
