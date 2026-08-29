"""
outer_control.py
================
Outer DC-link voltage PI control loop.
Regulates DC-bus voltage by commanding the active (d-axis) current reference
for the inner loop. Includes clamping saturation and anti-windup.
Python equivalent of voltage_control_outer.m.
"""

class OuterDCVoltageController:
    def __init__(self, Kp: float, Ki: float, Id_max: float):
        self.Kp = Kp
        self.Ki = Ki
        self.Id_max = Id_max
        self.v_int = 0.0

    def reset(self):
        self.v_int = 0.0

    def step(self, Vdc_ref: float, Vdc_meas: float, Ts: float) -> float:
        """
        Executes one discrete step of the outer DC voltage loop.
        Convention: Id_ref > 0 injects active power into the grid, which DISCHARGES
        the DC link. Rising bus voltage commands more injection to hold Vdc at Vdc_ref.
        Inputs:
            Vdc_ref: Reference DC-link voltage [V]
            Vdc_meas: Measured DC-link voltage [V]
            Ts: Controller sample time [s]
        Returns:
            Id_ref: Active current reference for the inner dq loop [A]
        """
        e = Vdc_meas - Vdc_ref
        self.v_int += self.Ki * e * Ts
        Id_ref = self.Kp * e + self.v_int

        # Clamp with anti-windup (freeze/reset integrator at limit)
        if Id_ref > self.Id_max:
            Id_ref = self.Id_max
            self.v_int = self.Id_max - self.Kp * e
        elif Id_ref < -self.Id_max:
            Id_ref = -self.Id_max
            self.v_int = -self.Id_max - self.Kp * e

        return Id_ref
