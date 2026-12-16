"""Lightweight built-in web dashboard for the Smart Agriculture Decision-Making Agent."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import webbrowser
from typing import Type

from .agent import SmartAgriAgent
from .sensors import EnvironmentSimulator, FieldState

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Smart Agriculture Decision-Making Agent</title>
<style>
  :root {
    --bg: #0f172a;
    --panel: #1e293b;
    --border: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --green: #22c55e;
    --amber: #f59e0b;
    --red: #ef4444;
    --blue: #38bdf8;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 24px;
  }
  .container { max-width: 1120px; margin: 0 auto; }
  h1 { margin: 0 0 6px; font-size: 1.65rem; }
  .subtitle { color: var(--muted); margin: 0 0 24px; font-size: 0.95rem; }
  .grid { display: grid; grid-template-columns: 360px 1fr; gap: 20px; }
  @media (max-width: 860px) { .grid { grid-template-columns: 1fr; } }
  .card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px;
  }
  .card h2 { margin: 0 0 14px; font-size: 1.05rem; color: var(--blue); }
  .field { margin-bottom: 12px; }
  .field label {
    display: flex;
    justify-content: space-between;
    font-size: 0.85rem;
    color: var(--muted);
    margin-bottom: 4px;
  }
  .field label span { color: var(--text); font-weight: 600; }
  input[type="range"] { width: 100%; accent-color: var(--green); }
  select {
    width: 100%;
    padding: 7px 10px;
    border-radius: 6px;
    background: var(--bg);
    color: var(--text);
    border: 1px solid var(--border);
  }
  .btn-row { display: flex; gap: 10px; margin-top: 14px; }
  button {
    flex: 1;
    padding: 10px;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    cursor: pointer;
    background: var(--green);
    color: #052e16;
  }
  button.secondary { background: var(--blue); color: #082f49; }
  .metrics {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin-bottom: 18px;
  }
  @media (max-width: 600px) { .metrics { grid-template-columns: repeat(2, 1fr); } }
  .metric {
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px;
  }
  .metric .label { font-size: 0.78rem; color: var(--muted); }
  .metric .val { font-size: 1.35rem; font-weight: 700; margin-top: 4px; }
  .action-item {
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 10px;
    background: rgba(15, 23, 42, 0.55);
  }
  .action-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .badge {
    font-size: 0.72rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    text-transform: uppercase;
  }
  .p-CRITICAL { background: rgba(239,68,68,0.2); color: #fca5a5; }
  .p-HIGH { background: rgba(245,158,11,0.2); color: #fcd34d; }
  .p-MEDIUM { background: rgba(56,189,248,0.2); color: #7dd3fc; }
  .p-LOW, .p-NONE { background: rgba(34,197,94,0.18); color: #86efac; }
  .reason { font-size: 0.86rem; color: var(--muted); margin-top: 6px; }
  .amount { font-size: 0.85rem; color: var(--blue); margin-top: 4px; font-weight: 600; }
  table { width: 100%; border-collapse: collapse; font-size: 0.84rem; margin-top: 10px; }
  th, td { padding: 8px; border-bottom: 1px solid var(--border); text-align: left; }
  th { color: var(--muted); font-weight: 600; }
</style>
</head>
<body>
<div class="container">
  <h1>Smart Agriculture Decision-Making Agent</h1>
  <p class="subtitle">Adjust field sensor telemetry to inspect autonomous irrigation, NPK fertilization, and pest-control decisions.</p>

  <div class="grid">
    <div class="card">
      <h2>Field Sensor Inputs</h2>
      <div class="field">
        <label>Crop Type</label>
        <select id="crop" onchange="evaluateField()">
          <option value="wheat">Wheat</option>
          <option value="rice">Rice</option>
          <option value="tomato">Tomato</option>
          <option value="maize">Maize</option>
        </select>
      </div>
      <div class="field">
        <label>Growth Stage</label>
        <select id="growth_stage" onchange="evaluateField()">
          <option value="germination">Germination</option>
          <option value="vegetative" selected>Vegetative</option>
          <option value="flowering">Flowering</option>
          <option value="ripening">Ripening</option>
        </select>
      </div>
      <div class="field"><label>Soil Moisture (%) <span id="v_soil_moisture">42</span></label><input id="soil_moisture" type="range" min="10" max="90" value="42" oninput="sync(this)"></div>
      <div class="field"><label>Soil pH <span id="v_soil_ph">6.5</span></label><input id="soil_ph" type="range" min="4.5" max="8.5" step="0.1" value="6.5" oninput="sync(this)"></div>
      <div class="field"><label>Nitrogen N (mg/kg) <span id="v_nitrogen">95</span></label><input id="nitrogen" type="range" min="10" max="180" value="95" oninput="sync(this)"></div>
      <div class="field"><label>Phosphorus P (mg/kg) <span id="v_phosphorus">48</span></label><input id="phosphorus" type="range" min="5" max="100" value="48" oninput="sync(this)"></div>
      <div class="field"><label>Potassium K (mg/kg) <span id="v_potassium">45</span></label><input id="potassium" type="range" min="5" max="140" value="45" oninput="sync(this)"></div>
      <div class="field"><label>Temperature (C) <span id="v_temperature_c">24</span></label><input id="temperature_c" type="range" min="10" max="42" value="24" oninput="sync(this)"></div>
      <div class="field"><label>Humidity (%) <span id="v_humidity_pct">62</span></label><input id="humidity_pct" type="range" min="20" max="95" value="62" oninput="sync(this)"></div>
      <div class="field"><label>Rain Forecast 24h (mm) <span id="v_rain_forecast_mm">0</span></label><input id="rain_forecast_mm" type="range" min="0" max="30" value="0" oninput="sync(this)"></div>
      <div class="field"><label>Pest Index (0-1) <span id="v_pest_index">0.20</span></label><input id="pest_index" type="range" min="0" max="1" step="0.05" value="0.2" oninput="sync(this)"></div>
      <div class="btn-row">
        <button onclick="evaluateField()">Evaluate Now</button>
        <button class="secondary" onclick="runSim()">Simulate 7 Days</button>
      </div>
    </div>

    <div>
      <div class="card" style="margin-bottom: 18px;">
        <h2>Agent Decision Report</h2>
        <div class="metrics">
          <div class="metric"><div class="label">Field Health</div><div class="val" id="m_health">--</div></div>
          <div class="metric"><div class="label">Irrigation</div><div class="val" id="m_irr">--</div></div>
          <div class="metric"><div class="label">Water Saved</div><div class="val" id="m_saved">--</div></div>
          <div class="metric"><div class="label">Pest Spray</div><div class="val" id="m_pest">--</div></div>
        </div>
        <div id="actions_list"></div>
      </div>

      <div class="card" id="sim_card" style="display:none;">
        <h2>7-Day Closed-Loop Simulation</h2>
        <table>
          <thead>
            <tr><th>Day</th><th>Moisture</th><th>Rain</th><th>Health</th><th>Irrigation</th><th>NPK Added</th><th>Pest Spray</th></tr>
          </thead>
          <tbody id="sim_body"></tbody>
        </table>
      </div>
    </div>
  </div>
</div>

<script>
function sync(el) {
  document.getElementById('v_' + el.id).textContent = el.value;
  evaluateField();
}

function payload() {
  return {
    crop: document.getElementById('crop').value,
    growth_stage: document.getElementById('growth_stage').value,
    soil_moisture: parseFloat(document.getElementById('soil_moisture').value),
    soil_ph: parseFloat(document.getElementById('soil_ph').value),
    nitrogen: parseFloat(document.getElementById('nitrogen').value),
    phosphorus: parseFloat(document.getElementById('phosphorus').value),
    potassium: parseFloat(document.getElementById('potassium').value),
    temperature_c: parseFloat(document.getElementById('temperature_c').value),
    humidity_pct: parseFloat(document.getElementById('humidity_pct').value),
    rain_forecast_mm: parseFloat(document.getElementById('rain_forecast_mm').value),
    pest_index: parseFloat(document.getElementById('pest_index').value)
  };
}

async function evaluateField() {
  const res = await fetch('/api/decide', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload())
  });
  const data = await res.json();
  document.getElementById('m_health').textContent = data.health_score + '/100';
  document.getElementById('m_irr').textContent = data.irrigation_mm + ' mm';
  document.getElementById('m_saved').textContent = data.water_saved_mm + ' mm';
  document.getElementById('m_pest').textContent = data.pesticide_applied ? 'YES' : 'NO';

  const list = document.getElementById('actions_list');
  list.innerHTML = '';
  for (const a of data.actions) {
    const div = document.createElement('div');
    div.className = 'action-item';
    div.innerHTML = `
      <div class="action-head">
        <strong>${a.category}: ${a.action}</strong>
        <span class="badge p-${a.priority}">${a.priority}</span>
      </div>
      ${a.amount ? `<div class="amount">Dosage / Amount: ${a.amount}</div>` : ''}
      <div class="reason">${a.reason}</div>
    `;
    list.appendChild(div);
  }
}

async function runSim() {
  const res = await fetch('/api/simulate', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ state: payload(), days: 7 })
  });
  const rows = await res.json();
  document.getElementById('sim_card').style.display = 'block';
  const body = document.getElementById('sim_body');
  body.innerHTML = rows.map(r => `
    <tr>
      <td>Day ${r.day}</td>
      <td>${r.soil_moisture}%</td>
      <td>${r.rain_forecast_mm} mm</td>
      <td>${r.health_score}</td>
      <td>${r.irrigation_mm} mm</td>
      <td>${r.fertilizer_npk.N}-${r.fertilizer_npk.P}-${r.fertilizer_npk.K}</td>
      <td>${r.pesticide_applied ? 'Yes' : 'No'}</td>
    </tr>
  `).join('');
}

evaluateField();
</script>
</body>
</html>
"""


def _make_handler(agent: SmartAgriAgent) -> Type[BaseHTTPRequestHandler]:
    class DashboardHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, data: object) -> None:
            body = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                body = HTML_PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                self._send_json(400, {"error": "Invalid JSON"})
                return

            if self.path == "/api/decide":
                state = FieldState(**data)
                report = agent.decide(state)
                self._send_json(200, report.to_dict())
                return

            if self.path == "/api/simulate":
                days = max(1, min(30, int(data.get("days", 7))))
                state = FieldState(**data.get("state", {}))
                sim = EnvironmentSimulator(seed=42)
                history = []
                for _ in range(days):
                    report = agent.decide(state)
                    entry = report.to_dict()
                    entry["soil_moisture"] = state.soil_moisture
                    entry["rain_forecast_mm"] = state.rain_forecast_mm
                    history.append(entry)
                    state = sim.step(
                        state,
                        irrigation_mm=report.irrigation_mm,
                        fertilizer_npk=report.fertilizer_npk,
                        pesticide_applied=report.pesticide_applied,
                    )
                self._send_json(200, history)
                return

            self._send_json(404, {"error": "Not found"})

        def log_message(self, format: str, *args: object) -> None:
            return  # Keep console clean

    return DashboardHandler


def start_dashboard(port: int = 8080, open_browser: bool = True) -> None:
    """Start the local HTTP dashboard server."""
    agent = SmartAgriAgent()
    server = HTTPServer(("127.0.0.1", port), _make_handler(agent))
    url = f"http://127.0.0.1:{port}"
    print(f"Smart Agriculture Agent Dashboard running at {url} (Press Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down dashboard.")
        server.server_close()
