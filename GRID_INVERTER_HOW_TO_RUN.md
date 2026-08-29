# How to Run the Grid-Tied Inverter Project

## Python prototype

Install the required packages:

```text
python -m pip install numpy matplotlib
```

Run the LCL filter design first:

```text
python lcl_filter_design.py
```

Then run the averaged closed-loop inverter simulation:

```text
python grid_tied_inverter_sim.py
```

Expected output files:

- `lcl_filter_design.png`
- `grid_tied_inverter_results.png`

The Python prototype reports PLL frequency, active power, reactive power, current tracking, and modulation saturation. It is a 10 kW prototype, not the 100 kW MATLAB design.

## MATLAB/Simulink design

Run the parameter script first:

```matlab
params_inverter
```

The intended model name is:

```matlab
GridInverterVSI
```

Follow [SIMULINK_BUILD_GUIDE.md](SIMULINK_BUILD_GUIDE.md) to construct and configure the model. The model should include the bridge, DC link, LCL filter, grid source, PLL, dq controllers, inverse Park transform, SVPWM, measurements, logging, protection, and fault events.

After the model is complete, run a single simulation and analyze logged signals:

```matlab
simOut = sim('GridInverterVSI');
met = analyze_thd_efficiency(tout, ia_grid, va_grid, ...
    mean(Vdc_log .* Idc_log), f_grid);
```

## Seven validation cases

`run_simulation_cases.m` describes the following cases:

1. Nominal operation.
2. Irradiance dip.
3. Load step.
4. 20% voltage sag.
5. Grid-frequency variation.
6. 0.95 power-factor reactive operation.
7. Three-phase fault and reconnection.

The batch simulation section is currently commented out and requires matching model block paths, logging names, fault events, and scenario inputs before it can execute.

## Current model warning

The visible Simulink file is `untitled.slx`, while the documentation expects `GridInverterVSI.slx`. MATLAB previously reported that `untitled.slx` had no Solver Configuration block and could not run. Resolve those issues before using the batch runner.

## Validation requirements

Do not claim the 100 kW design is validated until simulation results demonstrate grid-current THD, DC-link ripple, current ripple, settling time, power factor, efficiency, LCL stability, modulation limits, fault behavior, and protection/reconnection performance.
