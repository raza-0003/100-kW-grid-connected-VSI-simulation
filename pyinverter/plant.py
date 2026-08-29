"""
plant.py
========
Physical LCL Filter & DC-Link Capacitor Dynamics Solver.
Integrates 6-state LCL filter in stationary alpha-beta frame plus DC-link voltage.
"""

import numpy as np
from typing import Tuple, Dict

class LCLInverterPlant:
    def __init__(self, L1: float, R1: float, Cf: float, Rd: float, L2: float, R2: float, Cdc: float):
        self.L1 = L1
        self.R1 = R1
        self.Cf = Cf
        self.Rd = Rd
        self.L2 = L2
        self.R2 = R2
        self.Cdc = Cdc

        # States (alpha, beta)
        self.i1a = 0.0
        self.i1b = 0.0
        self.vca = 0.0
        self.vcb = 0.0
        self.i2a = 0.0
        self.i2b = 0.0
        self.Vdc = 800.0

    def reset(self, Vdc_init: float = 800.0):
        self.i1a = 0.0
        self.i1b = 0.0
        self.vca = 0.0
        self.vcb = 0.0
        self.i2a = 0.0
        self.i2b = 0.0
        self.Vdc = float(Vdc_init)

    def _derivatives(self, state: np.ndarray, Vinva: float, Vinvb: float,
                     vga: float, vgb: float, Pdc_in: float) -> np.ndarray:
        i1a, i1b, vca, vcb, i2a, i2b, Vdc = state

        # Capacitor branch voltages with passive damping
        vc_br_a = vca + self.Rd * (i1a - i2a)
        vc_br_b = vcb + self.Rd * (i1b - i2b)

        # Inductor currents and capacitor voltage derivatives
        di1a = (Vinva - vc_br_a - self.R1 * i1a) / self.L1
        di1b = (Vinvb - vc_br_b - self.R1 * i1b) / self.L1
        dvca = (i1a - i2a) / self.Cf
        dvcb = (i1b - i2b) / self.Cf
        di2a = (vc_br_a - vga - self.R2 * i2a) / self.L2
        di2b = (vc_br_b - vgb - self.R2 * i2b) / self.L2

        # DC link capacitor energy balance
        # DC source power input -> Idc_in = Pdc_in / Vdc
        P_inv = 1.5 * (Vinva * i1a + Vinvb * i1b)
        if Vdc > 10.0:
            Idc_src = Pdc_in / Vdc
            Idc_inv = P_inv / Vdc
        else:
            Idc_src = 0.0
            Idc_inv = 0.0

        dVdc = (Idc_src - Idc_inv) / self.Cdc

        return np.array([di1a, di1b, dvca, dvcb, di2a, di2b, dVdc])

    def step(self, Vinva: float, Vinvb: float, vga: float, vgb: float,
             Pdc_in: float, dt: float) -> Dict[str, float]:
        """
        Integrates plant dynamics over timestep dt using 4th-order Runge-Kutta (RK4).
        """
        state = np.array([self.i1a, self.i1b, self.vca, self.vcb, self.i2a, self.i2b, self.Vdc])

        k1 = self._derivatives(state, Vinva, Vinvb, vga, vgb, Pdc_in)
        k2 = self._derivatives(state + 0.5 * dt * k1, Vinva, Vinvb, vga, vgb, Pdc_in)
        k3 = self._derivatives(state + 0.5 * dt * k2, Vinva, Vinvb, vga, vgb, Pdc_in)
        k4 = self._derivatives(state + dt * k3, Vinva, Vinvb, vga, vgb, Pdc_in)

        new_state = state + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

        self.i1a, self.i1b, self.vca, self.vcb, self.i2a, self.i2b, self.Vdc = new_state

        # Prevent unphysical negative Vdc
        if self.Vdc < 0.0:
            self.Vdc = 0.0

        return {
            "i1a": self.i1a, "i1b": self.i1b,
            "vca": self.vca, "vcb": self.vcb,
            "i2a": self.i2a, "i2b": self.i2b,
            "Vdc": self.Vdc
        }
