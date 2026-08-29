# 100 kW Grid-Tied Inverter Project Guide

This project contains a complete three-phase grid-connected voltage-source inverter simulation with an LCL filter, SRF-PLL, inner dq current control, outer DC-link voltage control, SVPWM, loss estimation, IEEE 519 THD analysis, and an interactive web application.

## System Parameters (100 kW Design)

- **100 kW** active power.
- **415 V** line-to-line (239.6 V phase RMS, 338.9 V phase peak), 50 Hz utility grid.
- **800 V** DC link voltage ($C_{dc} = 3300\ \mu\text{F}$).
- **10 kHz** switching frequency ($T_{sw} = 100\ \mu\text{s}$).
- **LCL Filter**: $L_1 = 2.0\text{ mH}$, $L_2 = 1.0\text{ mH}$, $C_f = 20\ \mu\text{F}$, $R_d = 1.0\ \Omega$ (resonance $f_{res} \approx 1378\text{ Hz}$).
- **Full Closed-Loop Control**: Outer DC voltage loop $\rightarrow$ Inner dq current loop with cross-decoupling $\rightarrow$ SVPWM.

> [!NOTE]
> **Historical Note on Python Scripts**:
> - The old script `grid_tied_inverter_sim.py` was an initial **10 kW / 400 V prototype script**.
> - The new primary simulation suite **`pyinverter`** ([`run_100kw_simulation.py`](file:///c:/100kw%20Grid_inverter/run_100kw_simulation.py) & [`web_app.py`](file:///c:/100kw%20Grid_inverter/web_app.py)) implements the **full 100 kW / 415 V / 800 V DC** design with all 7 validation test cases.

## Key Files

| File | Purpose |
|---|---|
| [`pyinverter/params.py`](file:///c:/100kw%20Grid_inverter/pyinverter/params.py) | Master 100 kW system parameters, LCL values, gains, and case table. |
| [`pyinverter/pll.py`](file:///c:/100kw%20Grid_inverter/pyinverter/pll.py) | SRF phase-locked loop ($abc \rightarrow \alpha\beta \rightarrow dq$, $V_q \rightarrow 0$). |
| [`pyinverter/inner_control.py`](file:///c:/100kw%20Grid_inverter/pyinverter/inner_control.py) | dq current PI controller with decoupling, feedforward, circle saturation, and anti-windup. |
| [`pyinverter/outer_control.py`](file:///c:/100kw%20Grid_inverter/pyinverter/outer_control.py) | Outer DC-link voltage PI controller ($V_{dc} = 800\text{ V}$). |
| [`pyinverter/svpwm.py`](file:///c:/100kw%20Grid_inverter/pyinverter/svpwm.py) | Min-max zero-sequence SVPWM duty cycle generator ($D_a, D_b, D_c$). |
| [`pyinverter/plant.py`](file:///c:/100kw%20Grid_inverter/pyinverter/plant.py) | 4th-order Runge-Kutta (RK4) 6-state LCL filter + DC capacitor solver. |
| [`pyinverter/loss_calculator.py`](file:///c:/100kw%20Grid_inverter/pyinverter/loss_calculator.py) | Graovac analytical semiconductor conduction and switching loss estimator. |
| [`pyinverter/thd_analyzer.py`](file:///c:/100kw%20Grid_inverter/pyinverter/thd_analyzer.py) | IEEE 519 FFT harmonic THD, power factor, RMS, and efficiency analyzer. |
| [`pyinverter/cases.py`](file:///c:/100kw%20Grid_inverter/pyinverter/cases.py) | Batch runner for all 7 validation test cases. |
| [`run_100kw_simulation.py`](file:///c:/100kw%20Grid_inverter/run_100kw_simulation.py) | CLI executable driver for running cases and plotting dashboards. |
| [`web_app.py`](file:///c:/100kw%20Grid_inverter/web_app.py) | Interactive web dashboard server (`http://localhost:8050`). |

## Control Architecture

Grid voltage and current are transformed to dq coordinates using the PLL angle. The outer DC-link loop generates `Id_ref`; `Iq_ref` sets reactive power. The inner dq controller generates inverter voltage references, which are transformed to alpha-beta and sent to SVPWM and the LCL plant.

## Current Project Status

- **Python Simulation Engine**: Fully operational 100 kW dynamic simulation (`pyinverter`).
- **IEEE 519 THD**: Verified $< 3\%$ grid current harmonic distortion.
- **7 Validation Cases**: Batch execution available via `python run_100kw_simulation.py` or interactive web browser app at `http://localhost:8050`.

