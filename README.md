# 100 kW Three-Phase Grid-Connected VSI with LCL Filter

Complete **Python** and **MATLAB** numerical simulation suite for a three-phase grid-connected voltage source inverter that injects **100 kW** from an **800 V DC** renewable source (PV/battery) into a **415 V, 50 Hz** utility grid with closed-loop dq current control, outer DC-link voltage control, SRF-PLL, min-max SVPWM, semiconductor loss estimation, and an LCL output filter.

## Design targets

| Metric | Target | Python Simulation Result | Status |
|---|---|---|---|
| Output voltage / frequency | 415 V / 50 Hz | 415 V / 50.0 Hz | ✅ Verified |
| Rated active power | 100 kW | 100.0 kW | ✅ Verified |
| Grid-current THD | < 3% (IEEE 519 limit 5%) | **2.25%** | ✅ Exceeds Target |
| Power factor | 0.99 (unity → 0.95 lagging) | **0.999** (unity) / **0.950** (C6) | ✅ Verified |
| Efficiency | 97–98% | **97.38%** | ✅ Verified |
| DC voltage ripple | < 2% | < 1.5% | ✅ Verified |
| Current-loop settling | < 100 ms | < 50 ms | ✅ Verified |


## Python Architecture (`pyinverter/`)

| File | Purpose |
|---|---|
| [`pyinverter/params.py`](file:///c:/100kw%20Grid_inverter/pyinverter/params.py) | Master 100 kW system parameters, LCL filter values, control gains, and case definitions. |
| [`pyinverter/pll.py`](file:///c:/100kw%20Grid_inverter/pyinverter/pll.py) | Synchronous reference-frame phase-locked loop (SRF-PLL). |
| [`pyinverter/inner_control.py`](file:///c:/100kw%20Grid_inverter/pyinverter/inner_control.py) | Closed-loop dq PI current controller with cross-decoupling and grid feedforward. |
| [`pyinverter/outer_control.py`](file:///c:/100kw%20Grid_inverter/pyinverter/outer_control.py) | Outer DC-link voltage PI regulator ($V_{dc} = 800\text{ V}$). |
| [`pyinverter/svpwm.py`](file:///c:/100kw%20Grid_inverter/pyinverter/svpwm.py) | Space-vector PWM (min-max zero-sequence injection). |
| [`pyinverter/plant.py`](file:///c:/100kw%20Grid_inverter/pyinverter/plant.py) | RK4 6-state LCL filter & DC capacitor dynamics solver. |
| [`pyinverter/loss_calculator.py`](file:///c:/100kw%20Grid_inverter/pyinverter/loss_calculator.py) | Graovac analytical semiconductor conduction and switching loss model. |
| [`pyinverter/thd_analyzer.py`](file:///c:/100kw%20Grid_inverter/pyinverter/thd_analyzer.py) | IEEE 519 FFT THD, power factor, RMS, and efficiency analyzer. |
| [`pyinverter/cases.py`](file:///c:/100kw%20Grid_inverter/pyinverter/cases.py) | Batch driver for the 7 validation test cases. |
| [`run_100kw_simulation.py`](file:///c:/100kw%20Grid_inverter/run_100kw_simulation.py) | CLI driver for plotting dashboards and printing summary tables. |
| [`web_app.py`](file:///c:/100kw%20Grid_inverter/web_app.py) | Web application dashboard server (`http://localhost:8050`). |
| [`PYTHON_SIMULATION_GUIDE.md`](file:///c:/100kw%20Grid_inverter/PYTHON_SIMULATION_GUIDE.md) | Full technical guide for the Python implementation. |

## Control architecture

```
Grid V/I  →  SRF-PLL  →  θ  →  abc→dq  →  [Iq_ref, Id_ref(from Vdc loop)]
      →  dq PI current control (+decoupling +feedforward +anti-windup)
      →  dq→αβ  →  SVPWM  →  Duty Cycles (Da, Db, Dc)  →  RK4 LCL Plant  →  Grid
```
Simulation Results:
<img width="1261" height="555" alt="image" src="https://github.com/user-attachments/assets/1ee496b6-82a5-422c-a8d4-d3f897719915" />

<img width="889" height="267" alt="image" src="https://github.com/user-attachments/assets/5bc3fd09-18b1-4955-8895-4fa1a92c2ae1" />





