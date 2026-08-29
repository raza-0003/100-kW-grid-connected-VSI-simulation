# EV BMS and Grid-Tied Inverter Project Guide

This guide explains every file in this folder in simple words. It starts with the basic idea, then follows the code step by step, and finishes with interview questions and honest limits of the project.

## 1. What this project is

This folder contains two engineering studies:

1. **Electric vehicle Battery Management System (BMS)**
   - Models a lithium-ion battery cell.
   - Calculates terminal voltage, charge level, temperature, ageing, and safety trips.
   - Compares simple charge counting with an Extended Kalman Filter (EKF).
   - Has Python, MATLAB, and a Simulink starting framework.

2. **Three-phase grid-tied inverter**
   - Designs an LCL filter.
   - Simulates an inverter sending power to a 400 V, 50 Hz electrical grid.
   - Uses a phase-locking loop and current controllers.
   - Shows control of active power and reactive power.

These are simulations. They do not control a real battery or a real inverter.

## 2. Files at a glance

| File | Purpose |
|---|---|
| `bms_simulation.py` | Main Python BMS model: battery physics, sensors, ageing, protection, plots |
| `bms_ekf_simulation.py` | Python comparison of charge counting and EKF state-of-charge estimation |
| `bms_ecm_matlab.m` | MATLAB version of the main BMS model |
| `bms_ekf_matlab.m` | MATLAB version of the EKF comparison |
| `bms_simulink_build.m` | Creates a Simulink/Simscape BMS framework for a 48 V pack |
| `lcl_filter_design.py` | Calculates LCL filter values and frequency response |
| `grid_tied_inverter_sim.py` | Full time simulation of a controlled three-phase inverter |
| `HOW_TO_RUN.md` | Short setup and run instructions |
| `PROJECT_GUIDE.md` | This complete explanation |

The Python scripts create PNG dashboards when they run.

## 3. Basic electrical words

- **Voltage (V):** electrical pressure.
- **Current (A):** flow of electric charge.
- **Resistance (ohm):** opposition to current flow. It also creates heat.
- **Power (W):** rate of energy use or delivery. For a simple circuit, power is voltage times current.
- **Energy (Wh):** power used over time.
- **Capacity (Ah):** how much charge a battery can hold. A 3 Ah cell can ideally give 3 A for one hour.
- **State of Charge (SoC):** how full the battery is, written from 0% to 100%.
- **State of Health (SoH):** how much the aged battery can hold compared with when it was new.
- **AC:** current that repeatedly changes direction, as in the grid.
- **DC:** current that mainly flows in one direction, as in a battery.
- **Inverter:** changes DC into AC.
- **Filter:** removes unwanted fast changes from a signal.
- **Grid-tied:** the inverter works in step with the utility grid.

## 4. Battery model: the main idea

The battery is represented by a **one-RC equivalent circuit model**. This is a small electrical model that behaves like a real cell without solving every chemical process.

The model has:

- An open-circuit voltage source. This is the voltage of the cell when no current is flowing.
- A series resistance `R0`. It causes an immediate voltage change and heat.
- One resistor-capacitor branch, `R1` and `C1`. It represents slower voltage recovery caused by internal battery effects.
- A thermal model. It raises the cell temperature when current creates heat and lowers it when heat leaves for the surroundings.

The sign rule is important:

- Positive current means charging.
- Negative current means discharging.

### 4.1 Battery parameters

The Python cell starts with:

- Nominal capacity: `3.0 Ah`
- Initial SoC: `90%`
- Initial series resistance: `45 mOhm`
- Polarisation resistance: `25 mOhm`
- Polarisation capacitance: `1800 F`
- Ambient temperature: `25 C`
- Under-voltage limit: `3.0 V`
- Over-temperature limit: `45 C`

The RC time constant is:

`tau = R1 * C1 = 0.025 * 1800 = 45 seconds`

This means the RC voltage does not change instantly. It mainly represents a memory of recent current.

### 4.2 Open-circuit voltage

The function `ocv(soc)` converts SoC into open-circuit voltage using a fitted polynomial/exponential curve. The input is limited to 0 through 1 so that invalid SoC values do not produce invalid voltage values.

The code uses the same curve in the Python and MATLAB BMS models. The EKF uses the curve and its slope. The slope tells the EKF how much voltage is expected to change when SoC changes.

### 4.3 Terminal voltage

The cell voltage is calculated as:

`Vt = OCV(SoC) + I * R0 + Vrc`

where:

- `Vt` is measured terminal voltage.
- `OCV(SoC)` is the voltage based on charge level.
- `I * R0` is the immediate resistance effect.
- `Vrc` is the slower RC branch voltage.

With this sign convention, charging current raises terminal voltage and discharging current lowers it.

### 4.4 RC branch update

The branch is updated once per time step using:

`dVrc/dt = -Vrc/(R1*C1) + I/C1`

The first term lets the stored voltage fade away. The second term lets current build it up.

The code uses a forward Euler step:

`Vrc(new) = Vrc(old) + dVrc/dt * dt`

### 4.5 True SoC update

The physical cell uses the currently available capacity:

`SoC(new) = SoC(old) + I * dt / (usable_capacity * 3600)`

The number `3600` converts amp-hours to amp-seconds. The result is limited to 0 through 1.

Because positive current is charging, positive current increases SoC. Negative current decreases it.

### 4.6 Temperature update

The model first calculates heat:

`heat_generated = I^2 * R0 + Vrc^2 / R1`

It calculates cooling as:

`heat_removed = hA * (T - T_ambient)`

Then it updates temperature using:

`mass * cp * dT/dt = heat_generated - heat_removed`

This is a single-temperature model. It treats the whole cell as if it has one temperature value.

## 5. `bms_simulation.py` step by step

### 5.1 `BatteryCell`

`BatteryCell` stores the true physical state:

- `soc`: real SoC.
- `v1`: RC branch voltage.
- `temp`: cell temperature.
- `q_usable`: capacity remaining after ageing.
- `r0`: current series resistance.

The BMS does not directly see these true values. They are used to create the simulated sensor measurements.

Important methods:

- `ocv(soc)`: returns voltage from SoC.
- `terminal_voltage(current)`: calculates cell terminal voltage.
- `step(current, dt)`: advances voltage, SoC, and temperature by one second.
- `apply_ageing(cycle)`: reduces capacity and increases resistance before a cycle.

### 5.2 `BMS`

`BMS` represents what a real controller can calculate from sensors.

- `read_current`: adds 2% random Gaussian noise to current.
- `update_soc`: performs charge counting using the noisy current and nominal capacity.
- `soh`: calculates usable capacity divided by nominal capacity.
- `check_protection`: trips if voltage is below 3.0 V or temperature is above 45 C.

A key design choice is that the physical cell uses true current, but the BMS estimate uses noisy measured current. This creates a realistic difference between truth and estimate.

### 5.3 Current profile

`build_cycle_profile` creates one cycle made of:

1. About 2000 seconds of dynamic discharge at about 1C.
2. 150 seconds of rest.
3. About 2600 seconds of charging at 0.7C.
4. 150 seconds of rest.

The discharge includes random load noise, acceleration pulses, and regenerative braking pulses. The charge also has small random noise.

The profile is a test signal, not a recorded drive-cycle file.

### 5.4 Simulation driver

`run_simulation` does the following:

1. Creates one cell and one BMS.
2. Starts a cycle.
3. Applies the ageing for that cycle.
4. Creates the current profile.
5. Reads noisy current.
6. Updates the true cell.
7. Updates the BMS SoC estimate.
8. Logs voltage, current, true SoC, estimated SoC, temperature, SoH, resistance, and cycle number.
9. Checks protection after each step.
10. Stops immediately when a protection rule trips.

The `_pack` helper changes lists into NumPy arrays and adds summary values to the result.

### 5.5 Dashboard

`plot_dashboard` creates six plots:

1. Current profile.
2. Terminal voltage and the 3.0 V cut-off.
3. True SoC compared with charge-counted SoC.
4. Temperature and the 45 C cut-off.
5. SoH versus cycle.
6. Series resistance versus cycle.

The script uses Matplotlib's `Agg` backend, so it saves a PNG without needing a display window.

### 5.6 Verified result

Running `python bms_simulation.py` with the default settings produced:

- Protection trip: under-voltage.
- Stop time: about `441.6 minutes`.
- Stop point: cycle 6.
- Final SoH: `95.00%`.
- Final R0: `58.5 mOhm`.
- Minimum voltage: `2.95 V`.
- Maximum temperature: `39.6 C`.

The trip is caused by voltage, not temperature. The ageing is deliberately strong so the trend appears in a short simulation.

## 6. SoH and ageing

At the start of each cycle, the code applies:

`usable_capacity = nominal_capacity * (1 - 0.010 * cycle_index)`

`R0 = original_R0 * (1 + 0.060 * cycle_index)`

The cycle index starts at zero for the first cycle. Therefore the first cycle is new, and later cycles have 1% less capacity and 6% more series resistance per cycle.

SoH is calculated only from capacity:

`SoH = usable_capacity / nominal_capacity * 100`

The resistance growth is logged, but it is not combined into a formal SoH formula. In an actual BMS, SoH may use capacity, resistance, power capability, temperature history, and more detailed ageing data.

## 7. Why charge counting is limited

Charge counting integrates current over time. It is simple and useful, but it has two serious weaknesses:

1. A wrong starting SoC remains wrong.
2. Sensor bias accumulates over time.

For example, if the estimator starts at 70% while the real battery starts at 90%, current integration alone has no independent voltage-based fact that can correct the 20% error.

## 8. `bms_ekf_simulation.py`: the EKF upgrade

This file imports `BatteryCell` and `build_cycle_profile` from `bms_simulation.py`. It therefore depends on both files being in the same folder.

It compares:

1. True SoC from the simulated physical cell.
2. Coulomb counting using a biased and noisy current sensor.
3. EKF using current and voltage together.

Both estimators are intentionally told that the starting SoC is 70%, while the true starting SoC is 90%.

### 8.1 EKF state

The EKF stores two estimated values:

`x = [SoC, Vrc]`

This is enough for the one-RC battery model.

### 8.2 EKF prediction

The prediction uses the current measurement to estimate the next state:

`SoC_pred = SoC + I * dt / (Q * 3600)`

`Vrc_pred = a * Vrc + b * I`

where:

`a = exp(-dt/(R1*C1))`

`b = R1 * (1 - a)`

The EKF also updates its uncertainty matrix. In simple words, this matrix records how unsure the filter is about each state and how the uncertainties are related.

### 8.3 EKF voltage correction

The predicted terminal voltage is:

`V_pred = OCV(SoC_pred) + I * R0 + Vrc_pred`

The filter compares measured voltage with predicted voltage:

`voltage_error = measured_voltage - predicted_voltage`

It then uses the Kalman gain to decide how much to correct SoC and RC voltage. The correction is larger when the filter is uncertain and smaller when the measurement is noisy.

Because the OCV curve is not a straight line, the EKF uses the derivative `dOCV/dSoC`. That derivative is the local slope of the voltage curve.

### 8.4 Noise settings

The comparison uses:

- 2% random current noise.
- 1% current bias.
- 5 mV voltage noise.
- Nonzero process-noise values for model mismatch.
- A large initial SoC uncertainty.

These settings make the comparison meaningful: the filter must recover from a wrong start while dealing with imperfect sensors.

### 8.5 Verified result

Running `python bms_ekf_simulation.py` produced:

- Coulomb-counting RMSE: `18.94%`.
- EKF RMSE: `0.24%`.
- Final Coulomb error: `-11.67%`.
- Final EKF error: `-0.09%`.
- Reported EKF improvement: `99%`.

RMSE means root mean square error. In plain words, it is one number that represents the typical size of the estimation error. Lower is better.

### 8.6 EKF limitations to mention in an interview

The EKF is not automatically correct. It depends on:

- A reasonably correct battery model.
- Correct or tuned noise settings.
- A voltage curve with enough slope to reveal SoC.
- Correct resistance and capacity values.
- A stable sample time.

When the voltage curve is flat, voltage gives weak SoC information. Real battery packs also need cell balancing, current limits, contactor control, fault handling, and pack-level sensing.

## 9. MATLAB files

### 9.1 `bms_ecm_matlab.m`

This is the MATLAB twin of `bms_simulation.py`. It uses base MATLAB only. It:

1. Defines cell, thermal, sensor, protection, and ageing parameters.
2. Defines the same OCV curve.
3. Creates true state and logging variables.
4. Repeats the same ageing and current-profile loop.
5. Updates RC voltage, true SoC, terminal voltage, temperature, and estimated SoC.
6. Stops on under-voltage or over-temperature.
7. Shows the same six-part dashboard.

The local MATLAB function `buildCycleProfile` creates the same discharge, rest, charge, and rest pattern.

This file is useful for demonstrating that the model is not tied to Python.

### 9.2 `bms_ekf_matlab.m`

This is the MATLAB twin of `bms_ekf_simulation.py`. It defines the same two-state EKF, noise, wrong starting SoC, prediction, voltage update, error logging, RMSE calculation, and four plots.

The MATLAB name `Kg` is the Kalman gain. The Python name is `K`; they mean the same thing.

These MATLAB files are scripts with local helper functions, so use a reasonably modern MATLAB release that supports local functions in scripts.

## 10. Simulink framework: `bms_simulink_build.m`

This file is different from the cell-level scripts. It prepares a block model for a larger pack:

- `13S1P` arrangement: 13 cells in series and one parallel string.
- Capacity: `100 Ah`.
- Nominal voltage: `48 V`.
- Full voltage: `54.6 V`.
- Minimum voltage: `39.0 V`.
- Approximate energy: `4.8 kWh`.

It creates a `BMS_Framework` model and attempts to add:

- Battery (Table-Based).
- Controlled Current Source.
- Current Sensor.
- Electrical Reference.
- Solver Configuration.
- Signal Editor for current profile.
- Simulink-PS Converter.
- PS-Simulink Converter.
- Scope for SoC.

It puts the pack structure into MATLAB's base workspace using `assignin`, then configures the battery table with SoC, open-circuit voltage, resistance, and capacity data.

The script catches block-path and mask-parameter errors and prints warnings instead of immediately stopping. It also tries to connect the signal-side blocks.

Important status: this is a **baseline framework**, not a finished automatic simulation. The electrical Simscape loop may still need to be wired by hand in the canvas. The line that calls `sim(in)` is commented out. The script itself says to use `bms_ecm_matlab.m` when Simscape Electrical is unavailable or block names do not match the installed MATLAB release.

The pack model and the Python/MATLAB cell models are not identical:

- Python/MATLAB cell models use a 3 Ah cell and 8 or 5 cycles.
- Simulink uses a 48 V, 100 Ah, 13-series pack table.
- Python/MATLAB BMS models include thermal and protection behavior directly.
- The Simulink script mainly builds the electrical block framework and SoC logging path.

This difference is worth stating clearly in an interview.

## 11. LCL filter design

### 11.1 Why an LCL filter is used

An inverter creates the desired 50 Hz waveform, but its switching also creates fast ripple. A filter removes this ripple before current reaches the grid.

A single inductor has one energy-storage element and gives roughly a 20 dB reduction for every tenfold increase in frequency. An LCL filter uses two inductors and a capacitor, so it gives a much stronger high-frequency reduction. Its drawback is a resonance peak, so damping is needed.

### 11.2 `lcl_filter_design.py` inputs

The design starts from:

- Rated power: `10 kW`.
- Grid: `400 V` line-to-line RMS.
- Grid frequency: `50 Hz`.
- Switching frequency: `10 kHz`.
- DC link: `700 V`.

It calculates phase voltage, rated current, and base impedance, capacitance, and inductance.

### 11.3 Component meanings

- `L1`: inverter-side inductor. It limits switching current ripple.
- `Cf`: filter capacitor. It diverts high-frequency ripple.
- `L2`: grid-side inductor. It further limits ripple entering the grid.
- `Rd`: series damping resistor. It reduces the resonance peak.

The chosen values are:

- `L1 = 3.80 mH`
- `Cf = 9.90 uF`
- `L2 = 1.00 mH`
- `Rd = 2.98 ohm`

The resonance is calculated from:

`f_res = (1/(2*pi)) * sqrt((L1 + L2)/(L1 * L2 * Cf))`

The safe design check is:

`10 * f_grid < f_res < 0.5 * f_sw`

For this design:

`500 Hz < 1798 Hz < 5000 Hz`, so the check passes.

The first limit keeps resonance away from the grid fundamental. The second keeps it below half the switching frequency so the control and sampling system have room to handle it.

### 11.4 Frequency-response comparison

The script evaluates the transfer function from inverter voltage to grid current over frequencies from 10 Hz to about 200 kHz. It compares:

- Undamped LCL.
- Damped LCL.
- Equivalent single inductor with `L = L1 + L2`.

At 10 kHz, the verified output is:

- Single L: `-49.6 dB`.
- Damped LCL: `-72.7 dB`.
- Improvement: about `23 dB`.
- LCL ripple is about `7.0%` of the single-L ripple.

The plot shows why damping is necessary: the undamped LCL has a large resonance peak, while the resistor lowers that peak.

## 12. Grid-tied inverter simulation

`grid_tied_inverter_sim.py` uses the same LCL values but runs a closed-loop time simulation. It does not use SciPy; NumPy performs the calculations and Matplotlib creates the plots.

### 12.1 Electrical setup

- Three-phase grid: 400 V line-to-line RMS.
- Grid frequency: 50 Hz.
- DC link: 750 V.
- Time step: 5 microseconds.
- Simulation length: 0.26 seconds.
- Initial grid phase error: 0.6 radian.

The time step is small because the LCL filter has fast electrical dynamics. The inverter switching is represented by an averaged voltage command instead of individual PWM pulses.

### 12.2 Alpha-beta frame

The simulation represents three-phase values using two coordinates called alpha and beta. Two coordinates are enough to represent a balanced three-phase system, while making the equations shorter.

The plant keeps six states:

- Inverter-side current on alpha and beta axes: `i1a`, `i1b`.
- Capacitor voltage on alpha and beta axes: `vca`, `vcb`.
- Grid-side current on alpha and beta axes: `i2a`, `i2b`.

The physical equations are:

`di1/dt = (Vinverter - capacitor_branch_voltage - R1*i1) / L1`

`dvC/dt = (i1 - i2) / Cf`

`di2/dt = (capacitor_branch_voltage - grid_voltage - R2*i2) / L2`

The code integrates these equations with forward Euler steps.

### 12.3 Park transform and dq control

The code rotates alpha-beta values into d-q values using the estimated grid angle.

In simple terms:

- The d axis is lined up with the grid voltage.
- The d-axis current mainly controls active power.
- The q-axis current mainly controls reactive power.

This makes one three-phase control problem look like two simpler current-control problems.

### 12.4 SRF-PLL

The synchronous-reference-frame phase-locking loop, or SRF-PLL, estimates the grid angle and frequency.

Its loop is:

1. Rotate grid voltage into d-q coordinates.
2. Look at q-axis voltage.
3. If q voltage is not near zero, the estimated angle is wrong.
4. A PI controller changes the estimated frequency.
5. Integrating frequency gives the estimated angle.

When locked, q-axis grid voltage is near zero and the estimated frequency is near 50 Hz.

### 12.5 Current controllers

There are two PI controllers:

- d-axis controller for active current.
- q-axis controller for reactive current.

The voltage command also includes:

- Grid-voltage feed-forward. This gives the controller the main voltage it must overcome.
- Cross-coupling compensation. This cancels the effect of d and q currents affecting each other.
- Capacitor-current feed-forward. This accounts for reactive current used by the filter capacitor.

The code controls inverter-side current `i1`, while it uses grid-side current `i2` to calculate delivered power. This is a deliberate stability choice for an LCL filter.

### 12.6 Power references

The active-power target ramps to 10 kW at 60 ms. The reactive-power target ramps to 3 kVAr at 150 ms.

The current references are:

`id_ref = P_ref / (1.5 * V_phase_peak)`

`iq_ref = -Q_ref / (1.5 * V_phase_peak)`

The negative q reference follows the sign convention used by this implementation.

### 12.7 Averaged inverter and saturation

The real inverter would use PWM switches. This simulation uses the average inverter voltage over a switching cycle. That is a useful model for slow current and power behavior, but it does not show individual switch pulses or semiconductor losses.

The voltage vector is limited to:

`|V| <= Vdc / sqrt(3)`

When the command reaches this limit, the code scales it down and applies conditional integration anti-windup. This stops the PI integrators from continuing to grow while the actuator is already at its limit.

### 12.8 Verified result

Running `python grid_tied_inverter_sim.py` produced:

- PLL frequency: `50.000 Hz`.
- Settled active power: `10.00 kW`.
- Settled reactive power: `3.01 kVAr`.
- Final d current: `20.40 A`, reference `20.41 A`.
- Final q current: `-5.11 A`, reference `-5.11 A`.
- Modulator saturation: `0.0%` of the run.

The dashboard contains grid voltage, three-phase grid current, d-axis current, q-axis current, power, and PLL frequency.

## 13. How to run everything

From the project folder:

```text
python -m pip install numpy matplotlib
python bms_simulation.py
python bms_ekf_simulation.py
python lcl_filter_design.py
python grid_tied_inverter_sim.py
```

The scripts save:

- `bms_simulation_results.png`
- `bms_ekf_results.png`
- `lcl_filter_design.png`
- `grid_tied_inverter_results.png`

Use MATLAB for the two `.m` scripts. Use Simulink with Simscape Electrical for the framework script.

The scripts force Matplotlib to save plots without opening windows. To see a live window, remove or comment out the `matplotlib.use("Agg")` line and uncomment `plt.show()` at the bottom.

## 14. Best demonstration order

1. Run `lcl_filter_design.py` and explain why LCL is better than one inductor.
2. Run `grid_tied_inverter_sim.py` and show PLL locking and power control.
3. Run `bms_simulation.py` and explain battery physics and protection.
4. Run `bms_ekf_simulation.py` and show why voltage correction improves SoC estimation.
5. Mention the MATLAB files as independent versions and the Simulink file as the pack-level framework.

## 15. Interview explanation in one minute

This project models two parts of an electric vehicle energy system. First, a lithium-ion BMS uses a one-RC equivalent circuit and a simple thermal model to calculate voltage, SoC, SoH, temperature, and protection faults under dynamic current. It also compares charge counting with an EKF. Charge counting is simple but cannot correct a wrong starting value or sensor bias. The EKF uses both current and terminal voltage, so in this test it reduces SoC RMSE from 18.94% to 0.24%.

Second, the project designs and simulates a three-phase grid-tied inverter. An LCL filter removes switching ripple. An SRF-PLL finds the grid angle, Clarke/Park style coordinate changes make control easier, and two PI current loops control active and reactive power separately. The simulation locks to 50 Hz and reaches 10 kW active and 3 kVAr reactive power without steady-state modulator saturation.

## 16. Common interview questions and simple answers

### Why use an equivalent circuit model?
It is much faster than a full chemical model and is accurate enough for control and estimation studies when its parameters are identified correctly.

### Why is the RC branch needed?
A resistor alone gives an immediate voltage drop. A battery also has slower voltage recovery, and the RC branch represents that behavior.

### Why use 3600 in the SoC equation?
Capacity is in amp-hours, but current times seconds is amp-seconds. One hour has 3600 seconds.

### Why does charge counting drift?
Any current sensor bias is integrated every time step. A small repeated error becomes a large SoC error.

### What does the EKF add?
It predicts the battery state with current, then corrects that prediction with measured voltage and a model of expected voltage.

### Why is it called extended?
The battery voltage relation is nonlinear because OCV is a nonlinear function of SoC. The EKF locally approximates that nonlinear relation using its slope.

### What is RMSE?
It is the typical size of an error, with larger errors receiving more weight. Smaller RMSE means a better estimate.

### What is SoH in this project?
Capacity remaining as a percentage of original capacity. Resistance growth is also tracked, but it is not part of the displayed SoH formula.

### Why does the BMS stop at cycle 6?
The ageing raises resistance and changes the available capacity. Under a dynamic discharge, terminal voltage eventually falls below 3.0 V, so the protection logic halts the simulation.

### Why did temperature not cause the trip?
The tested maximum temperature was about 39.6 C, below the 45 C limit. Voltage reached its limit first.

### Why use an LCL filter?
It gives much stronger high-frequency ripple reduction than one inductor with less total inductance. Its resonance must be designed and damped.

### Why add Rd?
The capacitor and inductors can resonate. The damping resistor reduces the resonance peak and makes the filter easier to control.

### What does the PLL do?
It estimates the grid angle and frequency so the inverter can generate current in step with the grid.

### Why use d-q control?
It turns sinusoidal three-phase quantities into values that are almost constant in a rotating frame. Then ordinary PI controllers can regulate them more easily.

### Which current controls active power?
The d-axis current mainly controls active power when the d axis is aligned with grid voltage.

### Which current controls reactive power?
The q-axis current mainly controls reactive power.

### Why does the simulation use an averaged inverter?
It is faster and focuses on power and current control. It does not model individual PWM switch events.

### Why is the inverter time step so small?
The LCL filter has fast current and capacitor dynamics. A small step improves numerical stability for forward Euler integration.

### What is anti-windup?
It prevents a PI controller's stored error from growing when the voltage command is already limited.

### Is the Simulink model complete?
No. It is a framework that places blocks and prepares parameters. The electrical Simscape connections may need to be completed by hand, and the simulation call is commented out.

## 17. Honest limitations and possible improvements

- The battery ageing rates are exaggerated and linear; real ageing depends on temperature, current, depth of discharge, time, and chemistry.
- The cell has one temperature, while a real pack has temperature differences between cells.
- The OCV curve and electrical parameters are representative, not identified from a specific cell test.
- The BMS does not include cell balancing, contactors, insulation monitoring, charger communication, pack current limits, or short-circuit handling.
- The simple protection logic has no delay, hysteresis, or recovery state.
- The EKF uses fixed parameters even though the battery ages.
- The inverter uses averaged PWM, so switching losses, dead time, semiconductor limits, and individual switch waveforms are absent.
- The inverter uses an ideal grid with fixed voltage and frequency; real grids can contain imbalance, harmonics, faults, and frequency changes.
- The filter design checks resonance and transfer response but does not replace hardware ratings, thermal design, electromagnetic compatibility checks, or a full controller stability study.
- The forward Euler method is simple and transparent, but a real design study should compare it with a more advanced solver and perform time-step convergence checks.

## 18. Strong final project statement

The main value of this project is that it connects physical modelling, noisy measurements, estimation, protection, filter design, and closed-loop control in one understandable set of simulations. It shows both the simple starting methods and the improved methods needed for reliable electric-vehicle and grid-power systems.
