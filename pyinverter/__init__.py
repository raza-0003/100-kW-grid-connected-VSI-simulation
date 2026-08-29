"""
100 kW Three-Phase Grid-Connected Voltage Source Inverter (VSI) Simulation Package
==================================================================================
Python implementation of a 100 kW grid-tied inverter with LCL filter, SRF-PLL,
dq vector current control, outer DC-link voltage loop, min-max SVPWM, semiconductor
loss estimation, and IEEE 519 FFT THD analysis.
"""

from .params import SystemParameters, get_default_params, SemiconductorParams, SimulationCase
from .pll import SRFPLL
from .inner_control import DQCurrentController
from .outer_control import OuterDCVoltageController
from .svpwm import min_max_svpwm
from .plant import LCLInverterPlant
from .loss_calculator import estimate_losses
from .thd_analyzer import analyze_thd_efficiency
from .cases import run_simulation_case, run_all_cases

__version__ = "1.0.0"
