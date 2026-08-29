"""
params.py
=========
Master Parameter File for the 100 kW Three-Phase Grid-Connected VSI.
Python equivalent of params_inverter.m.
"""

from dataclasses import dataclass, field
import numpy as np
from typing import Dict

@dataclass
class SemiconductorParams:
    """IGBT and Diode loss parameters (e.g. Infineon FF450R12ME4 representative data)."""
    Vce0: float = 1.0        # IGBT on-state threshold voltage [V]
    rC: float = 2.5e-3       # IGBT on-state slope resistance [ohm]
    Vf0: float = 0.9        # Diode on-state threshold voltage [V]
    rD: float = 2.0e-3       # Diode on-state slope resistance [ohm]
    Eon: float = 30e-3       # Turn-on energy @ (Vref, Iref) [J]
    Eoff: float = 35e-3      # Turn-off energy @ (Vref, Iref) [J]
    Err: float = 20e-3       # Diode reverse recovery energy @ (Vref, Iref) [J]
    Vref: float = 600.0      # Datasheet reference voltage [V]
    Iref: float = 450.0      # Datasheet reference current [A]

@dataclass
class SimulationCase:
    """Simulation test case definition matching cases(k) in params_inverter.m."""
    name: str
    G: float = 1000.0         # Irradiance / power ratio [W/m^2] (1000 = 100 kW)
    Vsag: float = 1.00        # Grid voltage multiplier (1.0 = nominal, 0.8 = 20% sag)
    fgrid: float = 50.0       # Grid frequency [Hz]
    Iq: float = 0.0           # Reactive current reference [A]
    step_t: float = 0.4       # Time of disturbance / step event [s]
    duration: float = 0.8     # Total simulation time [s]

@dataclass
class SystemParameters:
    """Master parameter container for 100 kW grid-tied VSI."""
    # 1. Grid & power ratings
    P_rated: float = 100e3                     # Rated active power [W]
    Vll_rms: float = 415.0                     # Grid line-to-line voltage [V rms]
    f_grid: float = 50.0                       # Nominal grid frequency [Hz]
    
    # Derived Grid Quantities
    w_grid: float = field(init=False)
    Vph_rms: float = field(init=False)
    Vph_pk: float = field(init=False)
    I_rms: float = field(init=False)
    I_pk: float = field(init=False)
    
    # 2. DC link
    Vdc: float = 800.0                         # Nominal DC link voltage [V]
    Vdc_ref: float = 800.0                     # DC link voltage reference [V]
    Cdc: float = 3300e-6                       # DC link capacitance [F]
    I_dc: float = field(init=False)
    
    # 3. Inverter & PWM
    fsw: float = 10e3                          # Switching frequency [Hz]
    Tsw: float = field(init=False)
    dt: float = 2e-6                           # Simulation integration timestep [s]
    Tc: float = field(init=False)
    Vpk_max: float = field(init=False)
    m_index: float = field(init=False)
    Vmax_ctrl: float = field(init=False)
    
    # 4. LCL filter
    L1: float = 2e-3                           # Converter-side inductor [H]
    L2: float = 1e-3                           # Grid-side inductor [H]
    Cf: float = 20e-6                          # Filter capacitor [F]
    Rd: float = 1.0                            # Damping resistor [ohm]
    R1: float = 0.05                           # Converter-side ESR [ohm]
    R2: float = 0.03                           # Grid-side ESR [ohm]
    
    Lt: float = field(init=False)
    R_par: float = field(init=False)
    f_res: float = field(init=False)
    Rd_rule: float = field(init=False)
    
    # 5. Inner current loop (PI, dq frame)
    fc_i: float = 1000.0                       # Current loop bandwidth [Hz]
    wc_i: float = field(init=False)
    Kp_i: float = field(init=False)
    Ki_i: float = field(init=False)
    wL: float = field(init=False)
    
    # 6. Outer DC-link voltage loop (PI)
    fc_v: float = 100.0                        # Voltage loop bandwidth [Hz]
    wc_v: float = field(init=False)
    Kp_v: float = field(init=False)
    Ki_v: float = field(init=False)
    Id_max: float = field(init=False)
    
    # 7. SRF-PLL
    zeta_pll: float = 0.707
    fn_pll: float = 25.0
    wn_pll: float = field(init=False)
    Kp_pll: float = field(init=False)
    Ki_pll: float = field(init=False)
    wff_pll: float = field(init=False)
    
    # 8. Nominal current references
    Id_ref0: float = field(init=False)
    Iq_ref0: float = 0.0
    
    # 9. Protection thresholds
    V_trip_hi: float = field(init=False)
    V_trip_lo: float = field(init=False)
    f_trip_hi: float = 50.5
    f_trip_lo: float = 49.5
    t_reconnect: float = 0.20
    
    # 10. Device parameters
    dev: SemiconductorParams = field(default_factory=SemiconductorParams)
    
    # 11. Case Table
    cases: Dict[int, SimulationCase] = field(init=False)

    def __post_init__(self):
        # 1. Grid derivations
        self.w_grid = 2 * np.pi * self.f_grid
        self.Vph_rms = self.Vll_rms / np.sqrt(3)               # 239.60 V
        self.Vph_pk = self.Vph_rms * np.sqrt(2)                # 338.85 V
        self.I_rms = self.P_rated / (np.sqrt(3) * self.Vll_rms) # 139.12 A
        self.I_pk = self.I_rms * np.sqrt(2)                    # 196.75 A
        
        # 2. DC link derivations
        self.I_dc = self.P_rated / self.Vdc                    # 125.0 A
        
        # 3. Inverter derivations
        self.Tsw = 1.0 / self.fsw
        self.Tc = self.Tsw
        self.Vpk_max = self.Vdc / np.sqrt(3)                   # 461.88 V
        self.m_index = self.Vph_pk / self.Vpk_max              # ~0.7335
        self.Vmax_ctrl = self.Vpk_max
        
        # 4. LCL derivations
        self.Lt = self.L1 + self.L2
        self.R_par = self.R1 + self.R2
        w_res = np.sqrt((self.L1 + self.L2) / (self.L1 * self.L2 * self.Cf))
        self.f_res = w_res / (2 * np.pi)                        # ~1378 Hz
        self.Rd_rule = 1.0 / (3.0 * w_res * self.Cf)            # ~1.92 ohm
        
        # 5. Inner current loop gains
        self.wc_i = 2 * np.pi * self.fc_i
        self.Kp_i = self.wc_i * self.Lt                         # ~18.85 V/A
        self.Ki_i = self.wc_i * self.R_par                      # ~502.65 V/(A s)
        self.wL = self.w_grid * self.Lt                         # w*Lt
        
        # 6. Outer voltage loop gains
        self.wc_v = 2 * np.pi * self.fc_v
        self.Kp_v = (self.Vdc * self.Cdc * self.wc_v) / (1.5 * self.Vph_pk) # ~3.26
        self.Ki_v = self.Kp_v * self.wc_v / 10.0                # ~205.0
        self.Id_max = 1.2 * self.I_pk                           # 236.1 A
        
        # 7. SRF-PLL gains
        self.wn_pll = 2 * np.pi * self.fn_pll
        self.Kp_pll = (2 * self.zeta_pll * self.wn_pll) / self.Vph_pk
        self.Ki_pll = (self.wn_pll ** 2) / self.Vph_pk
        self.wff_pll = self.w_grid
        
        # 8. Nominal current references
        self.Id_ref0 = (2 * self.P_rated) / (3 * self.Vph_pk)    # 196.75 A
        
        # 9. Protection thresholds
        self.V_trip_hi = 1.10 * self.Vph_pk
        self.V_trip_lo = 0.88 * self.Vph_pk
        
        # 11. Simulation cases setup
        Iq_case6 = 0.329 * self.I_pk                           # 64.73 A for 0.95 lagging PF
        self.cases = {
            1: SimulationCase("C1 Nominal", G=1000.0, Vsag=1.00, fgrid=50.0, Iq=0.0),
            2: SimulationCase("C2 Irradiance dip", G=600.0, Vsag=1.00, fgrid=50.0, Iq=0.0),
            3: SimulationCase("C3 Load step", G=1000.0, Vsag=1.00, fgrid=50.0, Iq=0.0, step_t=0.4),
            4: SimulationCase("C4 Voltage sag 20%", G=1000.0, Vsag=0.80, fgrid=50.0, Iq=0.0),
            5: SimulationCase("C5 Freq variation", G=1000.0, Vsag=1.00, fgrid=49.5, Iq=0.0),
            6: SimulationCase("C6 Reactive 0.95pf", G=1000.0, Vsag=1.00, fgrid=50.0, Iq=Iq_case6),
            7: SimulationCase("C7 3-ph fault", G=1000.0, Vsag=0.00, fgrid=50.0, Iq=0.0, step_t=0.4)
        }

def get_default_params() -> SystemParameters:
    return SystemParameters()
