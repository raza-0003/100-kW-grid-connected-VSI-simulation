"""
loss_calculator.py
===================
Analytical semiconductor conduction and switching loss estimation for a 2-level 3-phase VSI.
Python equivalent of estimate_losses.m (Graovac / Infineon AN method).
"""

import numpy as np
from typing import Dict
from .params import SemiconductorParams

def estimate_losses(dev: SemiconductorParams, Iph_pk: float, m_index: float,
                    pf_angle: float = 0.0, Vdc: float = 800.0,
                    fsw: float = 10e3, P_rated: float = 100e3) -> Dict[str, float]:
    """
    Computes semiconductor power losses and inverter efficiency.
    Inputs:
        dev: Semiconductor parameter dataclass
        Iph_pk: Peak phase current [A]
        m_index: Operating modulation index [-]
        pf_angle: Power factor angle [rad] (0 = unity PF)
        Vdc: Operating DC-link voltage [V]
        fsw: Switching frequency [Hz]
        P_rated: Rated active power [W]
    Returns:
        Dictionary containing conduction, switching, total losses per device & overall efficiency [%]
    """
    Ipk = max(float(Iph_pk), 0.0)
    c = np.cos(pf_angle)

    # IGBT Conduction Loss (averaged over fundamental cycle)
    Pc_igbt = (dev.Vce0 * Ipk * (1.0 / (2.0 * np.pi) + (m_index * c) / 8.0)
               + dev.rC * (Ipk ** 2) * (1.0 / 8.0 + (m_index * c) / (3.0 * np.pi)))

    # Diode Conduction Loss
    Pc_diode = (dev.Vf0 * Ipk * (1.0 / (2.0 * np.pi) - (m_index * c) / 8.0)
                + dev.rD * (Ipk ** 2) * (1.0 / 8.0 - (m_index * c) / (3.0 * np.pi)))

    # Switching Loss Scaling (linear scaling from datasheet Vref, Iref)
    if dev.Vref > 0 and dev.Iref > 0:
        ksc = (Vdc / dev.Vref) * (Ipk / (np.pi * dev.Iref))
    else:
        ksc = 0.0

    Psw_igbt = fsw * (dev.Eon + dev.Eoff) * ksc
    Psw_diode = fsw * dev.Err * ksc

    P_igbt = Pc_igbt + Psw_igbt
    P_diode = Pc_diode + Psw_diode
    P_total = 6.0 * (P_igbt + P_diode)

    if (P_rated + P_total) > 0:
        efficiency = (P_rated / (P_rated + P_total)) * 100.0
    else:
        efficiency = 0.0

    return {
        "P_igbt_cond": float(Pc_igbt),
        "P_igbt_sw": float(Psw_igbt),
        "P_diode_cond": float(Pc_diode),
        "P_diode_sw": float(Psw_diode),
        "P_igbt_total": float(P_igbt),
        "P_diode_total": float(P_diode),
        "P_total": float(P_total),
        "efficiency": float(efficiency)
    }
