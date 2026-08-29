"""
cases.py
========
Simulation Case Runner for all 7 Validation Cases matching run_simulation_cases.m.
Runs full closed-loop time-domain simulations and collects electrical & loss metrics.
"""

import numpy as np
from typing import Dict, Any, List
from .params import SystemParameters, SimulationCase, get_default_params
from .pll import SRFPLL
from .inner_control import DQCurrentController
from .outer_control import OuterDCVoltageController
from .svpwm import min_max_svpwm
from .plant import LCLInverterPlant
from .loss_calculator import estimate_losses
from .thd_analyzer import analyze_thd_efficiency

def run_simulation_case(case_id: int, sys_params: SystemParameters = None) -> Dict[str, Any]:
    """
    Simulates a specific test case (1 to 7) and returns full log data and summary metrics.
    """
    if sys_params is None:
        sys_params = get_default_params()

    sim_case = sys_params.cases.get(case_id)
    if sim_case is None:
        raise ValueError(f"Invalid case_id: {case_id}. Must be 1 to 7.")

    dt = sys_params.dt
    T_end = sim_case.duration
    N_steps = int(round(T_end / dt))

    # Initialize Controllers and Plant
    pll = SRFPLL(Kp=sys_params.Kp_pll, Ki=sys_params.Ki_pll, wff=sys_params.wff_pll)
    inner_ctrl = DQCurrentController(Kp=sys_params.Kp_i, Ki=sys_params.Ki_i, Vmax=sys_params.Vmax_ctrl)
    outer_ctrl = OuterDCVoltageController(Kp=sys_params.Kp_v, Ki=sys_params.Ki_v, Id_max=sys_params.Id_max)
    plant = LCLInverterPlant(
        L1=sys_params.L1, R1=sys_params.R1,
        Cf=sys_params.Cf, Rd=sys_params.Rd,
        L2=sys_params.L2, R2=sys_params.R2,
        Cdc=sys_params.Cdc
    )

    # Pre-allocate logs (decimated for memory & speed)
    dec = max(1, int(1e-5 / dt))                 # log every ~10 us
    log_t, log_va, log_vb, log_vc = [], [], [], []
    log_ia, log_ib, log_ic = [], [], []
    log_id, log_iq, log_idr, log_iqr = [], [], [], []
    log_P, log_Q, log_Vdc, log_fpll = [], [], [], []
    log_Da, log_Db, log_Dc = [], [], []

    # Dynamic scenario parameters
    Pdc_target = sys_params.P_rated * (sim_case.G / 1000.0)
    Pdc_in = Pdc_target
    Vsag_mult = sim_case.Vsag
    f_grid_curr = sim_case.fgrid
    Iq_ref_target = sim_case.Iq

    # Case-specific initial setups & step events
    if case_id == 2:                             # C2: Irradiance dip (100k -> 60k at step_t)
        Pdc_in = sys_params.P_rated
    elif case_id == 3:                           # C3: Load step (50k -> 100k at step_t)
        Pdc_in = 0.5 * sys_params.P_rated
    elif case_id == 4:                           # C4: Voltage sag (1.0 -> 0.8 at step_t)
        Vsag_mult = 1.00
    elif case_id == 5:                           # C5: Frequency variation (50.0 -> 49.5 at step_t)
        f_grid_curr = 50.0
    elif case_id == 6:                           # C6: Reactive step (0 -> Iq at step_t)
        Iq_ref_target = 0.0

    # Main Simulation Loop
    for k in range(N_steps):
        t = k * dt

        # Apply Step Events at t == sim_case.step_t
        if t >= sim_case.step_t:
            if case_id == 2:
                Pdc_in = 0.6 * sys_params.P_rated
            elif case_id == 3:
                Pdc_in = sys_params.P_rated
            elif case_id == 4:
                Vsag_mult = sim_case.Vsag
            elif case_id == 5:
                f_grid_curr = sim_case.fgrid
            elif case_id == 6:
                Iq_ref_target = sim_case.Iq
            elif case_id == 7:                   # C7: 3-ph fault (t=0.4 to 0.5s)
                if t <= sim_case.step_t + 0.10:
                    Vsag_mult = 0.00
                else:
                    Vsag_mult = 1.00

        # Grid 3-Phase Voltages
        w_curr = 2.0 * np.pi * f_grid_curr
        V_pk_curr = Vsag_mult * sys_params.Vph_pk
        th_g = w_curr * t
        vga = V_pk_curr * np.cos(th_g)
        vgb = V_pk_curr * np.sin(th_g)
        vgc = V_pk_curr * np.cos(th_g - 2.0 * np.pi / 3.0)

        # 1. SRF-PLL Execution
        th_pll, w_pll, vd_pll, vq_pll = pll.step(vga, vgb, vgc, dt)

        # 2. Measure Grid Currents in dq Frame
        c_pll, s_pll = np.cos(th_pll), np.sin(th_pll)
        i1a, i1b = plant.i1a, plant.i1b
        i1d = c_pll * i1a + s_pll * i1b
        i1q = -s_pll * i1a + c_pll * i1b

        i2a, i2b = plant.i2a, plant.i2b
        i2d = c_pll * i2a + s_pll * i2b
        i2q = -s_pll * i2a + c_pll * i2b

        # 3. Outer DC Voltage Controller (generates Id_ref)
        Id_ref = outer_ctrl.step(sys_params.Vdc_ref, plant.Vdc, dt)
        Iq_ref = Iq_ref_target

        # 4. Inner dq Current Controller
        wL = sys_params.wL
        Vd_ref, Vq_ref = inner_ctrl.step(Id_ref, Iq_ref, i1d, i1q, vd_pll, vq_pll, wL, dt)

        # 5. Inverse Park Transform -> Inverse Clarke -> SVPWM
        Vinva = c_pll * Vd_ref - s_pll * Vq_ref
        Vinvb = s_pll * Vd_ref + c_pll * Vq_ref

        Da, Db, Dc = min_max_svpwm(Vinva, Vinvb, plant.Vdc)

        # 6. Plant Integration Step
        plant.step(Vinva, Vinvb, vga, vgb, Pdc_in, dt)

        # 7. Logging (decimated)
        if k % dec == 0:
            # 3-phase grid current from alpha-beta
            ic2 = -0.5 * i2a + (np.sqrt(3) / 2.0) * i2b
            ic_ = -0.5 * i2a - (np.sqrt(3) / 2.0) * i2b
            
            # Delivered active & reactive power
            P = 1.5 * (vd_pll * i2d + vq_pll * i2q)
            Q = 1.5 * (vq_pll * i2d - vd_pll * i2q)

            log_t.append(t)
            log_va.append(vga); log_vb.append(vgb); log_vc.append(vgc)
            log_ia.append(i2a); log_ib.append(ic2); log_ic.append(ic_)
            log_id.append(i1d); log_iq.append(i1q)
            log_idr.append(Id_ref); log_iqr.append(Iq_ref)
            log_P.append(P); log_Q.append(Q)
            log_Vdc.append(plant.Vdc)
            log_fpll.append(w_pll / (2.0 * np.pi))
            log_Da.append(Da); log_Db.append(Db); log_Dc.append(Dc)

    # Convert logs to NumPy arrays
    t_arr = np.array(log_t)
    va_arr = np.array(log_va)
    ia_arr = np.array(log_ia)
    P_arr = np.array(log_P)

    # Post-processing Metrics (last 5 cycles)
    metrics = analyze_thd_efficiency(
        t=t_arr, ia_grid=ia_arr, va_grid=va_arr,
        Pdc=Pdc_in, f0=sys_params.f_grid
    )

    # Loss Estimation
    Iph_pk_settled = metrics["I_fund_pk"]
    losses = estimate_losses(
        dev=sys_params.dev, Iph_pk=Iph_pk_settled,
        m_index=sys_params.m_index, pf_angle=np.arccos(np.clip(metrics["PF"], -1, 1)),
        Vdc=sys_params.Vdc, fsw=sys_params.fsw, P_rated=sys_params.P_rated
    )

    return {
        "case_id": case_id,
        "case_name": sim_case.name,
        "t": t_arr,
        "va": va_arr, "vb": np.array(log_vb), "vc": np.array(log_vc),
        "ia": ia_arr, "ib": np.array(log_ib), "ic": np.array(log_ic),
        "id": np.array(log_id), "iq": np.array(log_iq),
        "id_ref": np.array(log_idr), "iq_ref": np.array(log_iqr),
        "P": P_arr, "Q": np.array(log_Q),
        "Vdc": np.array(log_Vdc),
        "f_pll": np.array(log_fpll),
        "Da": np.array(log_Da), "Db": np.array(log_Db), "Dc": np.array(log_Dc),
        "metrics": metrics,
        "losses": losses
    }

def run_all_cases(sys_params: SystemParameters = None) -> List[Dict[str, Any]]:
    """
    Batch-runs all 7 simulation test cases and prints summary comparison table.
    """
    if sys_params is None:
        sys_params = get_default_params()

    results = []
    print("\n" + "="*80)
    print(" 100 kW GRID-TIED VSI SIMULATION — BATCH EXECUTION OF ALL 7 TEST CASES")
    print("="*80)

    for case_id in range(1, 8):
        res = run_simulation_case(case_id, sys_params)
        results.append(res)
        m = res["metrics"]
        l = res["losses"]
        print(f"Case {case_id}: {res['case_name']:<22} | THD: {m['THD_pct']:>5.2f}% | "
              f"P: {m['P_active_W']/1e3:>5.1f} kW | Q: {m['Q_react_var']/1e3:>5.1f} kVAr | "
              f"PF: {m['PF']:>5.3f} | Loss: {l['P_total']:>5.0f} W | Eff: {m['efficiency']:>5.1f}%")

    print("="*80 + "\n")
    return results
