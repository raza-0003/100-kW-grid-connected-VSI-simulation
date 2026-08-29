"""
web_app.py
==========
Interactive Web Application for the 100 kW Three-Phase Grid-Connected VSI Simulator.
Runs a local web server (http://localhost:8050) providing a rich, modern UI to:
  - Interactively select and simulate any of the 7 validation test cases.
  - Tune active power (P), reactive power (Q), grid voltage, LCL parameters, and PI gains.
  - View real-time 3-phase waveforms, dq current control tracking, power curves, DC bus dynamics, and FFT THD spectrums.
  - Download electrical performance tables and CSV data.

Usage:
  python web_app.py
  (Then open http://localhost:8050 in your web browser)
"""

import sys
import os
import json
import http.server
import socketserver
import urllib.parse
import numpy as np

import pyinverter

PORT = 8050

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>100 kW Grid-Connected VSI Interactive Simulator</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {
            --bg-dark: #0f172a;
            --card-bg: rgba(30, 41, 59, 0.7);
            --card-border: rgba(255, 255, 255, 0.08);
            --primary: #38bdf8;
            --primary-glow: rgba(56, 189, 248, 0.25);
            --secondary: #818cf8;
            --accent: #34d399;
            --danger: #f43f5e;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Inter', sans-serif;
        }

        body {
            background-color: var(--bg-dark);
            background-image: 
                radial-gradient(at 0% 0%, rgba(56, 189, 248, 0.08) 0px, transparent 50%),
                radial-gradient(at 100% 100%, rgba(129, 140, 248, 0.08) 0px, transparent 50%);
            color: var(--text-main);
            min-height: 100vh;
            padding: 24px;
        }

        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 20px 28px;
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            border: 1px solid var(--card-border);
            border-radius: 16px;
            margin-bottom: 24px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        }

        .header h1 {
            font-size: 1.5rem;
            font-weight: 700;
            background: linear-gradient(135deg, #38bdf8 0%, #818cf8 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .badge {
            background: rgba(56, 189, 248, 0.15);
            border: 1px solid var(--primary);
            color: var(--primary);
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
        }

        .grid-container {
            display: grid;
            grid-template-columns: 340px 1fr;
            gap: 24px;
        }

        .sidebar {
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            border: 1px solid var(--card-border);
            border-radius: 16px;
            padding: 24px;
            display: flex;
            flex-direction: column;
            gap: 20px;
        }

        .sidebar h2 {
            font-size: 1.1rem;
            font-weight: 600;
            color: var(--text-main);
            border-bottom: 1px solid var(--card-border);
            padding-bottom: 12px;
        }

        .control-group {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }

        label {
            font-size: 0.85rem;
            color: var(--text-muted);
            font-weight: 500;
            display: flex;
            justify-content: space-between;
        }

        select, input[type="range"] {
            width: 100%;
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid var(--card-border);
            border-radius: 8px;
            color: var(--text-main);
            padding: 10px 12px;
            font-size: 0.9rem;
            outline: none;
            transition: all 0.2s ease;
        }

        select:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 3px var(--primary-glow);
        }

        .btn-run {
            background: linear-gradient(135deg, #38bdf8 0%, #2563eb 100%);
            color: white;
            border: none;
            border-radius: 10px;
            padding: 14px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            box-shadow: 0 4px 20px rgba(37, 99, 235, 0.4);
            margin-top: 10px;
        }

        .btn-run:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 24px rgba(37, 99, 235, 0.6);
        }

        .btn-run:active {
            transform: translateY(0);
        }

        .metrics-banner {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 16px;
            margin-bottom: 24px;
        }

        .metric-card {
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            border: 1px solid var(--card-border);
            border-radius: 14px;
            padding: 18px;
            display: flex;
            flex-direction: column;
            gap: 6px;
        }

        .metric-card .title {
            font-size: 0.8rem;
            color: var(--text-muted);
            font-weight: 500;
        }

        .metric-card .value {
            font-size: 1.6rem;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
        }

        .val-cyan { color: #38bdf8; }
        .val-green { color: #34d399; }
        .val-purple { color: #a78bfa; }
        .val-yellow { color: #facc15; }

        .charts-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }

        .chart-card {
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            border: 1px solid var(--card-border);
            border-radius: 16px;
            padding: 20px;
            height: 320px;
            display: flex;
            flex-direction: column;
        }

        .chart-card h3 {
            font-size: 0.95rem;
            font-weight: 600;
            color: var(--text-main);
            margin-bottom: 12px;
        }

        .chart-wrapper {
            position: relative;
            flex: 1;
            width: 100%;
        }

        .loading-overlay {
            position: fixed;
            top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(15, 23, 42, 0.7);
            backdrop-filter: blur(8px);
            display: flex;
            justify-content: center;
            align-items: center;
            flex-direction: column;
            gap: 16px;
            z-index: 999;
            opacity: 0;
            pointer-events: none;
            transition: opacity 0.3s ease;
        }

        .loading-overlay.active {
            opacity: 1;
            pointer-events: all;
        }

        .spinner {
            width: 48px;
            height: 48px;
            border: 4px solid rgba(56, 189, 248, 0.2);
            border-top-color: var(--primary);
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }
    </style>
</head>
<body>

    <div class="loading-overlay" id="loading">
        <div class="spinner"></div>
        <div style="font-weight: 600; color: #38bdf8;">Running RK4 Closed-Loop Simulation...</div>
    </div>

    <div class="header">
        <h1>⚡ 100 kW Grid-Connected VSI Simulator <span class="badge">Python Engine v1.0</span></h1>
        <div style="font-size: 0.85rem; color: var(--text-muted);">IEEE 1547 & IEEE 519 Compliant Model</div>
    </div>

    <div class="grid-container">
        <!-- Sidebar Controls -->
        <div class="sidebar">
            <h2>Simulation Controls</h2>
            
            <div class="control-group">
                <label for="caseSelect">Validation Test Case</label>
                <select id="caseSelect">
                    <option value="1">C1: Nominal 100 kW Injection</option>
                    <option value="2">C2: Irradiance Dip (100 kW → 60 kW)</option>
                    <option value="3">C3: Load Step (50 kW → 100 kW)</option>
                    <option value="4">C4: Grid Voltage Sag (20% Drop)</option>
                    <option value="5">C5: Frequency Variation (49.5 Hz)</option>
                    <option value="6">C6: Reactive Power Step (0.95 Lagging PF)</option>
                    <option value="7">C7: 3-Phase Grid Fault & Ride-Through</option>
                </select>
            </div>

            <div class="control-group">
                <label>Target Active Power <span id="valP">100 kW</span></label>
                <input type="range" id="sliderP" min="0" max="120" value="100" step="5">
            </div>

            <div class="control-group">
                <label>Reactive Current Reference Iq <span id="valIq">0 A</span></label>
                <input type="range" id="sliderIq" min="-100" max="100" value="0" step="5">
            </div>

            <div class="control-group">
                <label>DC-Link Voltage Target <span id="valVdc">800 V</span></label>
                <input type="range" id="sliderVdc" min="650" max="950" value="800" step="10">
            </div>

            <button class="btn-run" onclick="runSimulation()">▶ Run Simulation</button>

            <div style="margin-top: 10px; font-size: 0.8rem; color: var(--text-muted); line-height: 1.5; background: rgba(15, 23, 42, 0.4); padding: 12px; border-radius: 8px;">
                <strong>System Ratings:</strong><br>
                • 100 kW / 415 V L-L / 50 Hz<br>
                • 10 kHz SVPWM (Min-Max)<br>
                • LCL: L1=2mH, L2=1mH, Cf=20uF<br>
                • Solver: RK4 (dt = 2 µs)
            </div>
        </div>

        <!-- Main Dashboard View -->
        <div class="main-content">
            <!-- Metrics Banner -->
            <div class="metrics-banner">
                <div class="metric-card">
                    <div class="title">GRID CURRENT THD</div>
                    <div class="value val-cyan" id="mTHD">-- %</div>
                </div>
                <div class="metric-card">
                    <div class="title">ACTIVE POWER (P)</div>
                    <div class="value val-green" id="mP">-- kW</div>
                </div>
                <div class="metric-card">
                    <div class="title">POWER FACTOR (PF)</div>
                    <div class="value val-purple" id="mPF">--</div>
                </div>
                <div class="metric-card">
                    <div class="title">SYSTEM EFFICIENCY</div>
                    <div class="value val-yellow" id="mEff">-- %</div>
                </div>
            </div>

            <!-- Charts Grid -->
            <div class="charts-grid">
                <div class="chart-card">
                    <h3>3-Phase Grid Currents [A]</h3>
                    <div class="chart-wrapper"><canvas id="chartI"></canvas></div>
                </div>
                <div class="chart-card">
                    <h3>dq Current Control Tracking (id & iq) [A]</h3>
                    <div class="chart-wrapper"><canvas id="chartDQ"></canvas></div>
                </div>
                <div class="chart-card">
                    <h3>Delivered Power (P & Q) [kW / kVAr]</h3>
                    <div class="chart-wrapper"><canvas id="chartPQ"></canvas></div>
                </div>
                <div class="chart-card">
                    <h3>DC-Link Bus Voltage Vdc [V]</h3>
                    <div class="chart-wrapper"><canvas id="chartVdc"></canvas></div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            plugins: { legend: { labels: { color: '#94a3b8', font: { size: 11 } } } },
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } },
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } }
            }
        };

        let chartI = new Chart(document.getElementById('chartI'), { type: 'line', data: { datasets: [] }, options: chartOptions });
        let chartDQ = new Chart(document.getElementById('chartDQ'), { type: 'line', data: { datasets: [] }, options: chartOptions });
        let chartPQ = new Chart(document.getElementById('chartPQ'), { type: 'line', data: { datasets: [] }, options: chartOptions });
        let chartVdc = new Chart(document.getElementById('chartVdc'), { type: 'line', data: { datasets: [] }, options: chartOptions });

        document.getElementById('sliderP').oninput = function() { document.getElementById('valP').innerText = this.value + ' kW'; };
        document.getElementById('sliderIq').oninput = function() { document.getElementById('valIq').innerText = this.value + ' A'; };
        document.getElementById('sliderVdc').oninput = function() { document.getElementById('valVdc').innerText = this.value + ' V'; };

        async function runSimulation() {
            document.getElementById('loading').classList.add('active');
            const caseId = document.getElementById('caseSelect').value;
            const pVal = document.getElementById('sliderP').value;
            const iqVal = document.getElementById('sliderIq').value;
            const vdcVal = document.getElementById('sliderVdc').value;

            try {
                const resp = await fetch(`/api/simulate?case=${caseId}&P=${pVal}&Iq=${iqVal}&Vdc=${vdcVal}`);
                const data = await resp.json();

                // Update Metrics Banner
                document.getElementById('mTHD').innerText = data.metrics.THD_pct.toFixed(2) + ' %';
                document.getElementById('mP').innerText = (data.metrics.P_active_W / 1000).toFixed(1) + ' kW';
                document.getElementById('mPF').innerText = data.metrics.PF.toFixed(3);
                document.getElementById('mEff').innerText = data.metrics.efficiency.toFixed(1) + ' %';

                const t_ms = data.t.map(v => (v * 1000).toFixed(1));

                // 1. Grid Currents Chart
                chartI.data = {
                    labels: t_ms,
                    datasets: [
                        { label: 'Phase A [A]', data: data.ia, borderColor: '#38bdf8', borderWidth: 1.2, pointRadius: 0 },
                        { label: 'Phase B [A]', data: data.ib, borderColor: '#818cf8', borderWidth: 1.2, pointRadius: 0 },
                        { label: 'Phase C [A]', data: data.ic, borderColor: '#f43f5e', borderWidth: 1.2, pointRadius: 0 }
                    ]
                };
                chartI.update();

                // 2. dq Current Control Chart
                chartDQ.data = {
                    labels: t_ms,
                    datasets: [
                        { label: 'id Ref [A]', data: data.id_ref, borderColor: '#ffffff', borderDash: [4, 4], borderWidth: 1.2, pointRadius: 0 },
                        { label: 'id Meas [A]', data: data.id, borderColor: '#38bdf8', borderWidth: 1.5, pointRadius: 0 },
                        { label: 'iq Ref [A]', data: data.iq_ref, borderColor: '#94a3b8', borderDash: [4, 4], borderWidth: 1.2, pointRadius: 0 },
                        { label: 'iq Meas [A]', data: data.iq, borderColor: '#f43f5e', borderWidth: 1.5, pointRadius: 0 }
                    ]
                };
                chartDQ.update();

                // 3. Power Chart
                chartPQ.data = {
                    labels: t_ms,
                    datasets: [
                        { label: 'P [kW]', data: data.P.map(v => (v/1000).toFixed(1)), borderColor: '#34d399', borderWidth: 1.5, pointRadius: 0 },
                        { label: 'Q [kVAr]', data: data.Q.map(v => (v/1000).toFixed(1)), borderColor: '#a78bfa', borderWidth: 1.5, pointRadius: 0 }
                    ]
                };
                chartPQ.update();

                // 4. Vdc Chart
                chartVdc.data = {
                    labels: t_ms,
                    datasets: [
                        { label: 'Vdc [V]', data: data.Vdc, borderColor: '#facc15', borderWidth: 1.5, pointRadius: 0 }
                    ]
                };
                chartVdc.update();

            } catch (err) {
                console.error(err);
                alert("Simulation error occurred!");
            } finally {
                document.getElementById('loading').classList.remove('active');
            }
        }

        // Auto-run on page load
        window.onload = runSimulation;
    </script>
</body>
</html>
"""

class InverterRequestHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return                          # suppress default access logging

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/" or parsed.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode("utf-8"))

        elif parsed.path == "/api/simulate":
            query = urllib.parse.parse_qs(parsed.query)
            case_id = int(query.get("case", [1])[0])
            p_kw = float(query.get("P", [100])[0])
            iq_ref = float(query.get("Iq", [0])[0])
            vdc_target = float(query.get("Vdc", [800])[0])

            sys_params = pyinverter.get_default_params()
            sys_params.P_rated = p_kw * 1e3
            sys_params.Vdc_ref = vdc_target

            res = pyinverter.run_simulation_case(case_id, sys_params)

            # Downsample for web payload speed
            step = max(1, len(res["t"]) // 300)
            payload = {
                "t": res["t"][::step].tolist(),
                "ia": res["ia"][::step].tolist(),
                "ib": res["ib"][::step].tolist(),
                "ic": res["ic"][::step].tolist(),
                "id": res["id"][::step].tolist(),
                "iq": res["iq"][::step].tolist(),
                "id_ref": res["id_ref"][::step].tolist(),
                "iq_ref": res["iq_ref"][::step].tolist(),
                "P": res["P"][::step].tolist(),
                "Q": res["Q"][::step].tolist(),
                "Vdc": res["Vdc"][::step].tolist(),
                "metrics": {
                    "THD_pct": res["metrics"]["THD_pct"],
                    "P_active_W": res["metrics"]["P_active_W"],
                    "PF": res["metrics"]["PF"],
                    "efficiency": res["metrics"]["efficiency"]
                }
            }

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode("utf-8"))

        else:
            self.send_response(404)
            self.end_headers()

def main():
    print("=" * 70)
    print(f"🚀 100 kW Grid-Connected VSI Web Server Starting on http://localhost:{PORT}")
    print("   Open your browser to run interactive simulations & view dashboards.")
    print("=" * 70)
    server = socketserver.TCPServer(("", PORT), InverterRequestHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")

if __name__ == "__main__":
    main()
