# 100 kW Grid-Connected VSI Python Simulation Guide

This guide explains how to run, configure, and expand the Python simulation package (`pyinverter`) for the **100 kW Three-Phase Grid-Connected Voltage Source Inverter (VSI)** with an LCL filter.

This package replaces MATLAB/Simulink with a fast, dependency-free, pure Python dynamic simulation engine.

---

## 1. System Specifications & Ratings

| Parameter | Symbol | Value | Unit | Notes |
|---|---|---|---|---|
| Rated Active Power | $P_{\text{rated}}$ | 100 | kW | DC renewable / battery injection |
| Line-to-Line Voltage | $V_{ll}$ | 415 | V rms | 3-Phase 50 Hz utility grid |
| Phase Peak Voltage | $V_{ph,pk}$ | 338.85 | V peak | $239.6\text{ V rms}$ |
| Rated Line Current | $I_{\text{rms}} / I_{\text{pk}}$ | 139.1 / 196.7 | A | Balanced sinusoidal injection |
| DC Link Voltage | $V_{dc}$ | 800 | V | DC bus setpoint ($C_{dc} = 3300\ \mu\text{F}$) |
| Switching Frequency | $f_{sw}$ | 10 | kHz | SVPWM carrier ($T_{sw} = 100\ \mu\text{s}$) |
| Converter-Side Inductor | $L_1, R_1$ | 2.0 mH, 0.05 $\Omega$ | H, $\Omega$ | Limits converter switching ripple |
| Grid-Side Inductor | $L_2, R_2$ | 1.0 mH, 0.03 $\Omega$ | H, $\Omega$ | Attenuates harmonics into grid |
| Filter Capacitor | $C_f, R_d$ | 20 $\mu\text{F}$, 1.0 $\Omega$ | F, $\Omega$ | Passive damping resistor $R_d$ |
| Target Performance | THD / Eff | **< 3% / 97–98%** | % | Exceeds IEEE 519 standard |

---

## 2. MATLAB vs. Python File Mapping

| MATLAB File | Python Module | Description |
|---|---|---|
| `params_inverter.m` | [`pyinverter/params.py`](file:///c:/100kw%20Grid_inverter/pyinverter/params.py) | Master system ratings, LCL values, gains, and case definitions. |
| `srf_pll.m` | [`pyinverter/pll.py`](file:///c:/100kw%20Grid_inverter/pyinverter/pll.py) | SRF phase-locked loop ($abc \rightarrow \alpha\beta \rightarrow dq$, driving $V_q \rightarrow 0$). |
| `current_control_dq.m` | [`pyinverter/inner_control.py`](file:///c:/100kw%20Grid_inverter/pyinverter/inner_control.py) | dq current PI control + cross-decoupling + grid feedforward + anti-windup. |
| `voltage_control_outer.m` | [`pyinverter/outer_control.py`](file:///c:/100kw%20Grid_inverter/pyinverter/outer_control.py) | Outer DC-link voltage regulator commanding $I_{d,\text{ref}}$. |
| `svpwm.m` | [`pyinverter/svpwm.py`](file:///c:/100kw%20Grid_inverter/pyinverter/svpwm.py) | Min-max zero-sequence SVPWM duty cycle generator ($D_a, D_b, D_c$). |
| `estimate_losses.m` | [`pyinverter/loss_calculator.py`](file:///c:/100kw%20Grid_inverter/pyinverter/loss_calculator.py) | Analytical Graovac semiconductor conduction & switching loss model. |
| `analyze_thd_efficiency.m` | [`pyinverter/thd_analyzer.py`](file:///c:/100kw%20Grid_inverter/pyinverter/thd_analyzer.py) | IEEE 519 FFT THD calculation, power factor, RMS, and efficiency. |
| `run_simulation_cases.m` | [`pyinverter/cases.py`](file:///c:/100kw%20Grid_inverter/pyinverter/cases.py) | Automated simulation runner for all 7 test cases. |
| N/A | [`run_100kw_simulation.py`](file:///c:/100kw%20Grid_inverter/run_100kw_simulation.py) | Command-line simulation runner & Matplotlib dashboard plotter. |
| N/A | [`web_app.py`](file:///c:/100kw%20Grid_inverter/web_app.py) | Interactive web application dashboard running at `http://localhost:8050`. |

---

## 3. How to Run the Simulations

### Option A: Command Line Interface (CLI)
Run all 7 validation cases and generate summary plot dashboards:
```bash
python run_100kw_simulation.py
```

Run a specific test case (e.g. Case 1: Nominal 100 kW, or Case 6: 0.95 Lagging PF):
```bash
python run_100kw_simulation.py --case 1
python run_100kw_simulation.py --case 6
```

### Option B: Interactive Web Dashboard
Launch the interactive web application server:
```bash
python web_app.py
```
Open your web browser at **`http://localhost:8050`** to:
- Select and run any of the 7 test cases interactively.
- Adjust active power setpoint, reactive current reference, and DC voltage targets.
- View real-time animated Chart.js graphs for 3-phase currents, dq control tracking, active/reactive power, and DC bus dynamics.

### Option C: Python Script / Jupyter Notebook
Import the package directly in your own custom Python scripts:
```python
import pyinverter

# Load default 100 kW parameters
sys_params = pyinverter.get_default_params()

# Run Case 1 (Nominal 100 kW)
results = pyinverter.run_simulation_case(case_id=1, sys_params=sys_params)

metrics = results["metrics"]
losses = results["losses"]

print(f"Grid Current THD : {metrics['THD_pct']:.2f}%")
print(f"Active Power     : {metrics['P_active_W']/1e3:.1f} kW")
print(f"Power Factor     : {metrics['PF']:.3f}")
print(f"Efficiency       : {metrics['efficiency']:.2f}%")
```

---

## 4. The 7 Validation Test Cases

| Case | Scenario Name | Irradiance / Power | Grid Voltage | Grid Freq | Reactive Ref ($I_q$) | Disturbance Event |
|---|---|---|---|---|---|---|
| **C1** | Nominal 100 kW | $1000\text{ W/m}^2$ (100 kW) | 1.00 pu | 50.0 Hz | 0 A (Unity PF) | Steady state rated |
| **C2** | Irradiance Dip | $1000 \rightarrow 600\text{ W/m}^2$ | 1.00 pu | 50.0 Hz | 0 A | Power drops to 60 kW at $t=0.4\text{ s}$ |
| **C3** | Load Step | $500 \rightarrow 1000\text{ W/m}^2$ | 1.00 pu | 50.0 Hz | 0 A | Load steps 50 kW $\rightarrow$ 100 kW at $t=0.4\text{ s}$ |
| **C4** | Voltage Sag 20% | $1000\text{ W/m}^2$ | $1.00 \rightarrow 0.80\text{ pu}$ | 50.0 Hz | 0 A | Grid voltage drops 20% at $t=0.4\text{ s}$ |
| **C5** | Frequency Variation | $1000\text{ W/m}^2$ | 1.00 pu | $50.0 \rightarrow 49.5\text{ Hz}$ | 0 A | Grid frequency shifts at $t=0.4\text{ s}$ |
| **C6** | Reactive 0.95 PF | $1000\text{ W/m}^2$ | 1.00 pu | 50.0 Hz | $64.73\text{ A}$ | $I_q$ reference step at $t=0.4\text{ s}$ |
| **C7** | 3-Phase Fault | $1000\text{ W/m}^2$ | $1.00 \rightarrow 0.00\text{ pu}$ | 50.0 Hz | 0 A | Fault $t=0.4\text{ s}$ to $0.5\text{ s}$, then ride-through |

---

## 5. Control Architecture Summary

```
Grid Voltage (Va,Vb,Vc) ──► SRF-PLL ──► Angle θ ──► Clarke/Park ──► [Id, Iq]
                                                                        │
Vdc_ref vs Vdc_meas ──► Outer Vdc PI Loop ──► Id_ref                     │
Iq_ref ───────────────────────────────────────► Iq_ref                     │
                                                   ▼                     │
                                     Inner dq Current Controller ◄───────┘
                                     (+ decoupling + Vgrid feedforward)
                                                   ▼
                                       Inverter Voltage (Vd, Vq)
                                                   ▼
                                       Inverse Park (Valpha, Vbeta)
                                                   ▼
                                       Min-Max SVPWM (Da, Db, Dc)
                                                   ▼
                                        RK4 LCL Plant Dynamics
```
