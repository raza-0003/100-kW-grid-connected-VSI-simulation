"""
inner_control.py
================
Inner dq-frame PI current controller with cross-decoupling, grid-voltage feedforward,
circle voltage magnitude saturation, and back-calculation anti-windup.
Python equivalent of current_control_dq.m.
"""

import numpy as np

class DQCurrentController:
    def __init__(self, Kp: float, Ki: float, Vmax: float):
        self.Kp = Kp
        self.Ki = Ki
        self.Vmax = Vmax
        self.d_int = 0.0
        self.q_int = 0.0

    def reset(self):
        self.d_int = 0.0
        self.q_int = 0.0

    def step(self, Id_ref: float, Iq_ref: float, Id: float, Iq: float,
             Vd_grid: float, Vq_grid: float, wL: float, Ts: float):
        """
        Executes one discrete step of the dq current controller.
        Inputs:
            Id_ref, Iq_ref: Current references [A]
            Id, Iq: Measured dq currents [A]
            Vd_grid, Vq_grid: Grid voltage components in dq frame [V]
            wL: Cross-coupling impedance term (w*Lt) [ohm]
            Ts: Controller sample time [s]
        Returns:
            Vd_ref, Vq_ref: Inverter voltage command components in dq frame [V]
        """
        # Tracking errors
        ed = Id_ref - Id
        eq = Iq_ref - Iq

        # Integrator updates (pre-saturation)
        self.d_int += self.Ki * ed * Ts
        self.q_int += self.Ki * eq * Ts

        # PI output + decoupling + grid voltage feedforward
        Vd_un = self.Kp * ed + self.d_int - wL * Iq + Vd_grid
        Vq_un = self.Kp * eq + self.q_int + wL * Id + Vq_grid

        # Circle (magnitude) voltage saturation
        Vmag = np.hypot(Vd_un, Vq_un)
        if Vmag > self.Vmax:
            scale = self.Vmax / Vmag
            Vd_ref = Vd_un * scale
            Vq_ref = Vq_un * scale
            # Back-calculation anti-windup: remove excess clipped portion
            self.d_int -= (Vd_un - Vd_ref)
            self.q_int -= (Vq_un - Vq_ref)
        else:
            Vd_ref = Vd_un
            Vq_ref = Vq_un

        return Vd_ref, Vq_ref
