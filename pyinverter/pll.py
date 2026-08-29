"""
pll.py
======
Synchronous Reference Frame Phase-Locked Loop (SRF-PLL).
Python equivalent of srf_pll.m.
"""

import numpy as np

class SRFPLL:
    def __init__(self, Kp: float, Ki: float, wff: float, initial_theta: float = 0.0):
        self.Kp = Kp
        self.Ki = Ki
        self.wff = wff
        self.theta_int = float(initial_theta)
        self.q_int = 0.0
        self.w = wff
        self.Vd = 0.0
        self.Vq = 0.0

    def reset(self, initial_theta: float = 0.0):
        self.theta_int = float(initial_theta)
        self.q_int = 0.0
        self.w = self.wff
        self.Vd = 0.0
        self.Vq = 0.0

    def step(self, Va: float, Vb: float, Vc: float, Ts: float):
        """
        Executes one discrete step of the SRF-PLL.
        Inputs:
            Va, Vb, Vc: 3-phase grid voltages [V]
            Ts: Discrete timestep [s]
        Returns:
            theta: Estimated grid voltage phase angle [rad] (0 to 2*pi)
            w: Estimated angular frequency [rad/s]
            Vd, Vq: Grid voltage in dq frame [V]
        """
        # Clarke transform (abc -> alpha-beta), amplitude invariant (factor 2/3)
        Valpha = (2.0 / 3.0) * (Va - 0.5 * Vb - 0.5 * Vc)
        Vbeta = (2.0 / 3.0) * ((np.sqrt(3) / 2.0) * (Vb - Vc))

        # Park transform using current angle estimate
        c, s = np.cos(self.theta_int), np.sin(self.theta_int)
        self.Vd = c * Valpha + s * Vbeta
        self.Vq = -s * Valpha + c * Vbeta

        # PI regulator driving Vq -> 0
        self.q_int += self.Ki * self.Vq * Ts
        self.w = self.Kp * self.Vq + self.q_int + self.wff

        # Frequency integration -> theta, wrapped to [0, 2*pi)
        self.theta_int += self.w * Ts
        self.theta_int = np.mod(self.theta_int, 2.0 * np.pi)

        return self.theta_int, self.w, self.Vd, self.Vq
