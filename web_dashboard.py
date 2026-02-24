"""
LPG Cylinder Testing — Web Dashboard + Manual Entry
Run: python web_dashboard.py
Dashboard:   http://localhost:8000
Entry Page:  http://localhost:8000/entry
"""

import json
import psycopg2
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from services.testing_service import TestingService
from exceptions import LPGTestingError

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://brock:rIuoWBIg_hNbNom7smybKA@lovely-gecko-22540.j77.aws-ap-south-1.cockroachlabs.cloud:26257/defaultdb?sslmode=require"
)

def get_conn():
    return psycopg2.connect(DATABASE_URL)

def query(sql, params=None):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or [])
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return rows
    finally:
        conn.close()

def get_dashboard_data():
    stats = {}
    for row in query("SELECT status, COUNT(*) as cnt FROM cylinders GROUP BY status"):
        stats[row['status']] = row['cnt']

    stages = query("""
        SELECT current_stage, COUNT(*) as cnt
        FROM cylinders GROUP BY current_stage ORDER BY cnt DESC
    """)

    recent = query("""
        SELECT cylinder_id, manufacturer, batch_number, current_stage, status,
               TO_CHAR(updated_at, 'YYYY-MM-DD HH24:MI:SS') as updated_at
        FROM cylinders ORDER BY updated_at DESC LIMIT 15
    """)

    rejected = query("""
        SELECT cylinder_id, manufacturer, current_stage,
               TO_CHAR(updated_at, 'YYYY-MM-DD HH24:MI:SS') as updated_at
        FROM cylinders WHERE status = 'Rejected' ORDER BY updated_at DESC LIMIT 10
    """)

    total = query("SELECT COUNT(*) as total FROM cylinders")[0]['total']
    return {"stats": stats, "stages": stages, "recent": recent, "rejected": rejected, "total": total}


# ─────────────────────────────────────────────
#  DASHBOARD HTML
# ─────────────────────────────────────────────
DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>🏭 LPG Testing Dashboard</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap" rel="stylesheet"/>
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'Inter',sans-serif;background:#0a0e1a;color:#e2e8f0;min-height:100vh;}
header{background:linear-gradient(135deg,#1e3a5f,#0f2044);padding:20px 32px;border-bottom:1px solid #1e3256;display:flex;align-items:center;justify-content:space-between;}
header h1{font-size:20px;font-weight:800;}
header h1 span{color:#60a5fa;}
.nav{display:flex;gap:12px;align-items:center;}
.nav a{background:#1e3a5f;border:1px solid #3b82f6;color:#60a5fa;padding:8px 18px;border-radius:20px;font-size:13px;font-weight:600;text-decoration:none;transition:all .2s;}
.nav a:hover,.nav a.active{background:#3b82f6;color:#fff;}
.container{padding:24px 32px;}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-bottom:24px;}
.card{background:linear-gradient(145deg,#111827,#1a2234);border:1px solid #1e2d47;border-radius:14px;padding:22px;}
.card-label{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:1px;color:#64748b;margin-bottom:8px;}
.card-value{font-size:40px;font-weight:800;line-height:1;}
.card.passed .card-value{color:#4ade80;}.card.rejected .card-value{color:#f87171;}
.card.testing .card-value{color:#facc15;}.card.total .card-value{color:#60a5fa;}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:20px;}
.panel{background:#111827;border:1px solid #1e2d47;border-radius:14px;padding:22px;}
.panel h2{font-size:14px;font-weight:700;margin-bottom:16px;color:#93c5fd;}
.stage-row{display:flex;align-items:center;margin-bottom:10px;gap:10px;}
.stage-label{font-size:12px;color:#94a3b8;width:160px;flex-shrink:0;}
.stage-bar-wrap{flex:1;background:#1e2d47;border-radius:6px;height:8px;overflow:hidden;}
.stage-bar{height:8px;background:linear-gradient(90deg,#3b82f6,#60a5fa);border-radius:6px;transition:width .5s;}
.stage-count{font-size:12px;font-weight:700;color:#e2e8f0;width:30px;text-align:right;}
table{width:100%;border-collapse:collapse;font-size:12px;}
th{text-align:left;padding:9px 12px;font-size:10px;text-transform:uppercase;letter-spacing:1px;color:#4b5563;border-bottom:1px solid #1e2d47;}
td{padding:9px 12px;border-bottom:1px solid #1a2234;color:#cbd5e1;}
tr:last-child td{border-bottom:none;}tr:hover td{background:#1a2234;}
.badge-passed{background:#065f46;color:#34d399;padding:2px 9px;border-radius:20px;font-size:10px;font-weight:600;}
.badge-rejected{background:#7f1d1d;color:#fca5a5;padding:2px 9px;border-radius:20px;font-size:10px;font-weight:600;}
.badge-testing{background:#713f12;color:#fde68a;padding:2px 9px;border-radius:20px;font-size:10px;font-weight:600;}
.refresh-bar{position:fixed;bottom:0;left:0;right:0;background:#1e3a5f;padding:9px 32px;font-size:12px;color:#60a5fa;display:flex;justify-content:space-between;align-items:center;}
.progress{width:200px;height:4px;background:#1e2d47;border-radius:2px;overflow:hidden;}
.progress-fill{height:100%;background:#3b82f6;border-radius:2px;}
</style>
</head>
<body>
<header>
  <div>
    <h1>🏭 LPG Cylinder <span>Periodic Testing</span> Dashboard</h1>
    <div style="font-size:11px;color:#94a3b8;margin-top:3px;">PESO (India) Compliant · CockroachDB Cloud</div>
  </div>
  <div class="nav">
    <a href="/" class="active">📊 Dashboard</a>
    <a href="/entry">✍️ Manual Entry</a>
    <span id="lastRefresh" style="font-size:11px;color:#60a5fa;">Loading...</span>
  </div>
</header>
<div class="container">
  <div class="metrics">
    <div class="card total"><div class="card-label">Total Cylinders</div><div class="card-value" id="metTotal">—</div></div>
    <div class="card passed"><div class="card-label">✅ Passed</div><div class="card-value" id="metPassed">—</div></div>
    <div class="card rejected"><div class="card-label">❌ Rejected</div><div class="card-value" id="metRejected">—</div></div>
    <div class="card testing"><div class="card-label">🔄 In Testing</div><div class="card-value" id="metTesting">—</div></div>
  </div>
  <div class="grid2">
    <div class="panel">
      <h2>📊 Stage-wise Distribution</h2>
      <div id="stageChart"><div style="color:#4b5563;">Loading...</div></div>
    </div>
    <div class="panel">
      <h2>❌ Recently Rejected Cylinders</h2>
      <table><thead><tr><th>Cylinder ID</th><th>Manufacturer</th><th>Failed At</th><th>Time</th></tr></thead>
      <tbody id="rejectedTable"><tr><td colspan="4" style="text-align:center;color:#4b5563;">Loading...</td></tr></tbody></table>
    </div>
  </div>
  <div class="panel">
    <h2>🏭 Live Testing Feed</h2>
    <table><thead><tr><th>Cylinder ID</th><th>Manufacturer</th><th>Batch</th><th>Current Stage</th><th>Status</th><th>Last Updated</th></tr></thead>
    <tbody id="recentTable"><tr><td colspan="6" style="text-align:center;color:#4b5563;">Loading...</td></tr></tbody></table>
  </div>
</div>
<div class="refresh-bar">
  <span>Auto-refreshing every 10 seconds</span>
  <div style="display:flex;align-items:center;gap:10px;">
    <span id="countdown">Next: 10s</span>
    <div class="progress"><div class="progress-fill" id="progressFill" style="width:100%;transition:width 10s linear;"></div></div>
  </div>
</div>
<script>
function statusBadge(s){if(s==='Passed')return'<span class="badge-passed">Passed</span>';if(s==='Rejected')return'<span class="badge-rejected">Rejected</span>';return'<span class="badge-testing">In Testing</span>';}
async function fetchData(){
  try{
    const d=await(await fetch('/api/data')).json();
    document.getElementById('metTotal').textContent=d.total;
    document.getElementById('metPassed').textContent=d.stats['Passed']||0;
    document.getElementById('metRejected').textContent=d.stats['Rejected']||0;
    document.getElementById('metTesting').textContent=d.stats['In Testing']||0;
    document.getElementById('lastRefresh').textContent='🟢 '+new Date().toLocaleTimeString();
    const max=Math.max(...d.stages.map(s=>s.cnt),1);
    document.getElementById('stageChart').innerHTML=d.stages.map(s=>`<div class="stage-row"><div class="stage-label">${s.current_stage}</div><div class="stage-bar-wrap"><div class="stage-bar" style="width:${Math.round(s.cnt/max*100)}%"></div></div><div class="stage-count">${s.cnt}</div></div>`).join('')||'<div style="color:#4b5563;">No data.</div>';
    document.getElementById('recentTable').innerHTML=d.recent.map(r=>`<tr><td style="font-family:monospace;color:#60a5fa;">${r.cylinder_id}</td><td>${r.manufacturer}</td><td><code style="color:#94a3b8;">${r.batch_number}</code></td><td>${r.current_stage}</td><td>${statusBadge(r.status)}</td><td style="color:#64748b;">${r.updated_at}</td></tr>`).join('')||'<tr><td colspan="6" style="text-align:center;">No data.</td></tr>';
    document.getElementById('rejectedTable').innerHTML=d.rejected.map(r=>`<tr><td style="font-family:monospace;color:#f87171;">${r.cylinder_id}</td><td>${r.manufacturer}</td><td>${r.current_stage}</td><td style="color:#64748b;">${r.updated_at}</td></tr>`).join('')||'<tr><td colspan="4" style="text-align:center;color:#4ade80;">No rejections!</td></tr>';
  }catch(e){document.getElementById('lastRefresh').textContent='🔴 Error';}
}
let c=10;
function tick(){const f=document.getElementById('progressFill'),l=document.getElementById('countdown');f.style.transition='none';f.style.width='100%';setTimeout(()=>{f.style.transition='width 10s linear';f.style.width='0%';},50);c=10;const t=setInterval(()=>{c--;l.textContent='Next: '+c+'s';if(c<=0){clearInterval(t);fetchData();tick();}},1000);}
fetchData();tick();
</script>
</body></html>"""


# ─────────────────────────────────────────────
#  ENTRY PAGE HTML
# ─────────────────────────────────────────────
ENTRY_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>✍️ Manual Data Entry — LPG Testing</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap" rel="stylesheet"/>
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'Inter',sans-serif;background:#0a0e1a;color:#e2e8f0;min-height:100vh;}
header{background:linear-gradient(135deg,#1e3a5f,#0f2044);padding:20px 32px;border-bottom:1px solid #1e3256;display:flex;align-items:center;justify-content:space-between;}
header h1{font-size:20px;font-weight:800;}header h1 span{color:#60a5fa;}
.nav a{background:#1e3a5f;border:1px solid #3b82f6;color:#60a5fa;padding:8px 18px;border-radius:20px;font-size:13px;font-weight:600;text-decoration:none;margin-left:10px;transition:all .2s;}
.nav a:hover,.nav a.active{background:#3b82f6;color:#fff;}
.container{padding:28px 32px;max-width:900px;margin:0 auto;}
.stage-tabs{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:28px;}
.tab{padding:8px 18px;background:#111827;border:1px solid #1e2d47;border-radius:20px;cursor:pointer;font-size:12px;font-weight:600;color:#64748b;transition:all .2s;}
.tab:hover{border-color:#3b82f6;color:#60a5fa;}
.tab.active{background:linear-gradient(135deg,#1d4ed8,#3b82f6);border-color:#3b82f6;color:#fff;}
.form-panel{background:#111827;border:1px solid #1e2d47;border-radius:16px;padding:28px;display:none;}
.form-panel.active{display:block;}
.form-panel h2{font-size:16px;font-weight:700;margin-bottom:6px;color:#93c5fd;}
.form-panel p{font-size:12px;color:#64748b;margin-bottom:22px;}
.form-row{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px;}
.form-row.full{grid-template-columns:1fr;}
label{display:block;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.8px;color:#64748b;margin-bottom:6px;}
input,select{width:100%;padding:10px 14px;background:#0f172a;border:1px solid #1e2d47;border-radius:8px;color:#e2e8f0;font-size:13px;outline:none;transition:border .2s;}
input:focus,select:focus{border-color:#3b82f6;}
select option{background:#0f172a;}
.btn{background:linear-gradient(135deg,#1d4ed8,#3b82f6);color:#fff;border:none;padding:12px 32px;border-radius:8px;font-size:14px;font-weight:700;cursor:pointer;transition:all .2s;width:100%;margin-top:8px;}
.btn:hover{background:linear-gradient(135deg,#2563eb,#60a5fa);}
.result{margin-top:20px;padding:16px;border-radius:10px;font-size:13px;display:none;}
.result.success{background:#065f46;border:1px solid #34d399;color:#6ee7b7;}
.result.error{background:#450a0a;border:1px solid #dc2626;color:#fca5a5;}
.field-hint{font-size:10px;color:#4b5563;margin-top:4px;}
.steps{display:flex;align-items:center;gap:0;margin-bottom:28px;overflow-x:auto;padding-bottom:4px;}
.step{display:flex;align-items:center;flex-shrink:0;}
.step-dot{width:28px;height:28px;border-radius:50%;background:#1e2d47;border:2px solid #1e2d47;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:#4b5563;cursor:pointer;transition:all .2s;}
.step-dot:hover{border-color:#3b82f6;color:#60a5fa;}
.step-dot.done{background:#065f46;border-color:#34d399;color:#34d399;}
.step-dot.active{background:#1d4ed8;border-color:#60a5fa;color:#fff;}
.step-line{width:32px;height:2px;background:#1e2d47;flex-shrink:0;}
.step-label{font-size:9px;color:#4b5563;text-align:center;margin-top:4px;max-width:60px;}
.step-wrap{display:flex;flex-direction:column;align-items:center;}
</style>
</head>
<body>
<header>
  <div>
    <h1>✍️ Manual <span>Data Entry</span> — LPG Testing</h1>
    <div style="font-size:11px;color:#94a3b8;margin-top:3px;">PESO (India) Compliant Stage-by-Stage Entry</div>
  </div>
  <div class="nav">
    <a href="/">📊 Dashboard</a>
    <a href="/entry" class="active">✍️ Manual Entry</a>
  </div>
</header>

<div class="container">

  <!-- Stage Progress Indicator -->
  <div class="steps" id="stepsIndicator">
    <div class="step-wrap"><div class="step-dot active" onclick="showTab(0)">1</div><div class="step-label">Register</div></div>
    <div class="step-line"></div>
    <div class="step-wrap"><div class="step-dot" onclick="showTab(1)">2</div><div class="step-label">Degassing</div></div>
    <div class="step-line"></div>
    <div class="step-wrap"><div class="step-dot" onclick="showTab(2)">3</div><div class="step-label">Visual</div></div>
    <div class="step-line"></div>
    <div class="step-wrap"><div class="step-dot" onclick="showTab(3)">4</div><div class="step-label">Internal</div></div>
    <div class="step-line"></div>
    <div class="step-wrap"><div class="step-dot" onclick="showTab(4)">5</div><div class="step-label">Hydro Test</div></div>
    <div class="step-line"></div>
    <div class="step-wrap"><div class="step-dot" onclick="showTab(5)">6</div><div class="step-label">Valve</div></div>
    <div class="step-line"></div>
    <div class="step-wrap"><div class="step-dot" onclick="showTab(6)">7</div><div class="step-label">Leak Test</div></div>
    <div class="step-line"></div>
    <div class="step-wrap"><div class="step-dot" onclick="showTab(7)">8</div><div class="step-label">Dispatch</div></div>
  </div>

  <!-- Stage Tabs -->
  <div class="stage-tabs">
    <div class="tab active" onclick="showTab(0)">1️⃣ Registration</div>
    <div class="tab" onclick="showTab(1)">2️⃣ Degassing</div>
    <div class="tab" onclick="showTab(2)">3️⃣ Visual Inspection</div>
    <div class="tab" onclick="showTab(3)">4️⃣ Internal Inspection</div>
    <div class="tab" onclick="showTab(4)">5️⃣ Hydro Test</div>
    <div class="tab" onclick="showTab(5)">6️⃣ Valve Replacement</div>
    <div class="tab" onclick="showTab(6)">7️⃣ Leak Test</div>
    <div class="tab" onclick="showTab(7)">8️⃣ Painting & Dispatch</div>
  </div>

  <!-- Stage 1: Registration -->
  <div class="form-panel active" id="tab0">
    <h2>Stage 1: Cylinder Registration</h2>
    <p>Register a new LPG cylinder into the testing system. The cylinder will automatically be queued for degassing.</p>
    <div class="form-row">
      <div><label>Cylinder ID *</label><input id="reg_cid" placeholder="e.g. LPG-ABC12345"/><div class="field-hint">Must be unique across the system</div></div>
      <div><label>Manufacturer *</label><select id="reg_mfr"><option>HP Gas</option><option>Indane</option><option>Bharat Gas</option><option>Other</option></select></div>
    </div>
    <div class="form-row">
      <div><label>Manufacturing Date *</label><input type="date" id="reg_mfg_date"/></div>
      <div><label>Batch Number *</label><input id="reg_batch" placeholder="e.g. BATCH-201"/></div>
    </div>
    <button class="btn" onclick="submitStage('register')">🚀 Register Cylinder</button>
    <div class="result" id="result0"></div>
  </div>

  <!-- Stage 2: Degassing -->
  <div class="form-panel" id="tab1">
    <h2>Stage 2: Degassing & Valve Removal</h2>
    <p>Record degassing parameters. Residual gas must be below 0.5 ppm and valve must be removed before progressing.</p>
    <div class="form-row">
      <div><label>Cylinder ID *</label><input id="deg_cid" placeholder="e.g. LPG-ABC12345"/></div>
      <div><label>Residual Gas Level (ppm) *</label><input type="number" step="0.01" id="deg_gas" placeholder="e.g. 0.3"/><div class="field-hint">Must be &lt; 0.5 ppm to pass</div></div>
    </div>
    <div class="form-row full">
      <div><label>Valve Removed?</label><select id="deg_valve"><option value="true">Yes — Valve Removed</option><option value="false">No — Valve Still Attached</option></select></div>
    </div>
    <button class="btn" onclick="submitStage('degassing')">✅ Submit Degassing</button>
    <div class="result" id="result1"></div>
  </div>

  <!-- Stage 3: Visual Inspection -->
  <div class="form-panel" id="tab2">
    <h2>Stage 3: Visual Inspection</h2>
    <p>External physical inspection. Dent level &gt; 4, corrosion &gt; 4, or fire damage will automatically REJECT the cylinder.</p>
    <div class="form-row">
      <div><label>Cylinder ID *</label><input id="vis_cid" placeholder="e.g. LPG-ABC12345"/></div>
      <div><label>Inspector ID *</label><input id="vis_ins" placeholder="e.g. INS-001"/></div>
    </div>
    <div class="form-row">
      <div><label>Dent Level (0–10) *</label><input type="number" min="0" max="10" id="vis_dent" placeholder="0–10"/><div class="field-hint">Fail if &gt; 4</div></div>
      <div><label>Corrosion Level (0–10) *</label><input type="number" min="0" max="10" id="vis_corr" placeholder="0–10"/><div class="field-hint">Fail if &gt; 4</div></div>
    </div>
    <div class="form-row">
      <div><label>Bulge Present?</label><select id="vis_bulge"><option value="false">No</option><option value="true">Yes</option></select></div>
      <div><label>Fire Damage?</label><select id="vis_fire"><option value="false">No</option><option value="true">Yes — Auto Reject</option></select></div>
    </div>
    <button class="btn" onclick="submitStage('visual')">🔍 Submit Visual Inspection</button>
    <div class="result" id="result2"></div>
  </div>

  <!-- Stage 4: Internal Inspection -->
  <div class="form-panel" id="tab3">
    <h2>Stage 4: Internal Inspection</h2>
    <p>Internal rust and pitting analysis. Rust level above 3 will REJECT the cylinder.</p>
    <div class="form-row">
      <div><label>Cylinder ID *</label><input id="int_cid" placeholder="e.g. LPG-ABC12345"/></div>
      <div><label>Internal Rust Level (0–10) *</label><input type="number" min="0" max="10" id="int_rust" placeholder="0–10"/><div class="field-hint">Fail if &gt; 3</div></div>
    </div>
    <div class="form-row full">
      <div><label>Pitting Depth (mm) *</label><input type="number" step="0.1" id="int_pit" placeholder="e.g. 0.5"/></div>
    </div>
    <button class="btn" onclick="submitStage('internal')">🔧 Submit Internal Inspection</button>
    <div class="result" id="result3"></div>
  </div>

  <!-- Stage 5: Hydro Test -->
  <div class="form-panel" id="tab4">
    <h2>Stage 5: Hydrostatic Pressure Test (Core)</h2>
    <p>The most critical test. Any leakage or permanent expansion &gt; 10.0% will REJECT the cylinder.</p>
    <div class="form-row">
      <div><label>Cylinder ID *</label><input id="hyd_cid" placeholder="e.g. LPG-ABC12345"/></div>
      <div><label>Test Pressure (bar) *</label><input type="number" step="0.1" id="hyd_pres" placeholder="e.g. 25.5"/></div>
    </div>
    <div class="form-row">
      <div><label>Total Expansion Value *</label><input type="number" step="0.1" id="hyd_exp" placeholder="e.g. 5.2"/></div>
      <div><label>Permanent Expansion *</label><input type="number" step="0.1" id="hyd_perm" placeholder="e.g. 2.5"/><div class="field-hint">Fail if &gt; 10.0</div></div>
    </div>
    <div class="form-row full">
      <div><label>Leakage Detected?</label><select id="hyd_leak"><option value="false">No Leakage</option><option value="true">Yes — Leakage Found (Auto Reject)</option></select></div>
    </div>
    <button class="btn" onclick="submitStage('hydro')">💧 Submit Hydro Test</button>
    <div class="result" id="result4"></div>
  </div>

  <!-- Stage 6: Valve Replacement -->
  <div class="form-panel" id="tab5">
    <h2>Stage 6: Valve Replacement</h2>
    <p>Fit new valve and record tightening torque. Torque must be 140–160 Nm and valve test must pass.</p>
    <div class="form-row">
      <div><label>Cylinder ID *</label><input id="val_cid" placeholder="e.g. LPG-ABC12345"/></div>
      <div><label>Valve Type *</label><select id="val_type"><option>F-Type</option><option>B-Type</option><option>HP-Type</option></select></div>
    </div>
    <div class="form-row">
      <div><label>Valve Batch Number *</label><input id="val_batch" placeholder="e.g. V-99"/></div>
      <div><label>Torque Value (Nm) *</label><input type="number" step="0.1" id="val_torque" placeholder="e.g. 150"/><div class="field-hint">Must be 140–160 Nm</div></div>
    </div>
    <div class="form-row full">
      <div><label>Valve Test Result</label><select id="val_result"><option>Pass</option><option>Fail</option></select></div>
    </div>
    <button class="btn" onclick="submitStage('valve')">⚙️ Submit Valve Replacement</button>
    <div class="result" id="result5"></div>
  </div>

  <!-- Stage 7: Leak Test -->
  <div class="form-panel" id="tab6">
    <h2>Stage 7: Leak Test</h2>
    <p>Final leak verification after valve replacement. Any leakage will REJECT the cylinder.</p>
    <div class="form-row">
      <div><label>Cylinder ID *</label><input id="lk_cid" placeholder="e.g. LPG-ABC12345"/></div>
      <div><label>Detection Method *</label><select id="lk_method"><option>Water Bath</option><option>Soap Solution</option><option>Electronic Detector</option></select></div>
    </div>
    <div class="form-row full">
      <div><label>Leak Detected?</label><select id="lk_found"><option value="false">No Leak — Safe</option><option value="true">Yes — Leak Found (Auto Reject)</option></select></div>
    </div>
    <button class="btn" onclick="submitStage('leak')">🧪 Submit Leak Test</button>
    <div class="result" id="result6"></div>
  </div>

  <!-- Stage 8: Painting & Dispatch -->
  <div class="form-panel" id="tab7">
    <h2>Stage 8: Painting & Dispatch</h2>
    <p>Final stage. Only fully passed cylinders can be dispatched. Next test code is auto-calculated based on the quarter.</p>
    <div class="form-row">
      <div><label>Cylinder ID *</label><input id="disp_cid" placeholder="e.g. LPG-ABC12345"/></div>
      <div><label>Paint Status</label><select id="disp_paint"><option>Done</option><option>Pending</option></select></div>
    </div>
    <div class="form-row full">
      <div><label>Dispatch Date *</label><input type="date" id="disp_date"/></div>
    </div>
    <button class="btn" onclick="submitStage('dispatch')">🚛 Dispatch Cylinder</button>
    <div class="result" id="result7"></div>
  </div>

</div>

<script>
let currentTab = 0;
function showTab(n) {
  document.querySelectorAll('.form-panel').forEach((p,i) => p.classList.toggle('active', i===n));
  document.querySelectorAll('.tab').forEach((t,i) => t.classList.toggle('active', i===n));
  document.querySelectorAll('.step-dot').forEach((d,i) => {d.classList.remove('active');if(i<n)d.classList.add('done');if(i===n)d.classList.add('active');});
  currentTab = n;
}

function showResult(idx, success, msg) {
  const el = document.getElementById('result'+idx);
  el.style.display='block';
  el.className='result '+(success?'success':'error');
  el.innerHTML = success ? '✅ <strong>Success!</strong> ' + msg : '❌ <strong>Error:</strong> ' + msg;
  el.scrollIntoView({behavior:'smooth',block:'nearest'});
}

async function submitStage(stage) {
  const data = {};
  try {
    if(stage==='register'){
      data.cylinder_id=document.getElementById('reg_cid').value.trim();
      data.manufacturer=document.getElementById('reg_mfr').value;
      data.manufacturing_date=document.getElementById('reg_mfg_date').value;
      data.batch_number=document.getElementById('reg_batch').value.trim();
    } else if(stage==='degassing'){
      data.cylinder_id=document.getElementById('deg_cid').value.trim();
      data.residual_gas_level=parseFloat(document.getElementById('deg_gas').value);
      data.valve_removed=document.getElementById('deg_valve').value==='true';
    } else if(stage==='visual'){
      data.cylinder_id=document.getElementById('vis_cid').value.trim();
      data.inspector_id=document.getElementById('vis_ins').value.trim();
      data.dent_level=parseInt(document.getElementById('vis_dent').value);
      data.corrosion_level=parseInt(document.getElementById('vis_corr').value);
      data.bulge_flag=document.getElementById('vis_bulge').value==='true';
      data.fire_damage=document.getElementById('vis_fire').value==='true';
    } else if(stage==='internal'){
      data.cylinder_id=document.getElementById('int_cid').value.trim();
      data.internal_rust_level=parseInt(document.getElementById('int_rust').value);
      data.pitting_depth=parseFloat(document.getElementById('int_pit').value);
    } else if(stage==='hydro'){
      data.cylinder_id=document.getElementById('hyd_cid').value.trim();
      data.test_pressure=parseFloat(document.getElementById('hyd_pres').value);
      data.expansion_value=parseFloat(document.getElementById('hyd_exp').value);
      data.permanent_expansion=parseFloat(document.getElementById('hyd_perm').value);
      data.leakage_flag=document.getElementById('hyd_leak').value==='true';
    } else if(stage==='valve'){
      data.cylinder_id=document.getElementById('val_cid').value.trim();
      data.valve_type=document.getElementById('val_type').value;
      data.valve_batch=document.getElementById('val_batch').value.trim();
      data.torque_value=parseFloat(document.getElementById('val_torque').value);
      data.valve_test_result=document.getElementById('val_result').value;
    } else if(stage==='leak'){
      data.cylinder_id=document.getElementById('lk_cid').value.trim();
      data.leak_detected=document.getElementById('lk_found').value==='true';
      data.detection_method=document.getElementById('lk_method').value;
    } else if(stage==='dispatch'){
      data.cylinder_id=document.getElementById('disp_cid').value.trim();
      data.paint_status=document.getElementById('disp_paint').value;
      data.dispatch_date=document.getElementById('disp_date').value;
    }

    const res = await fetch('/api/stage', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({stage, ...data})
    });
    const result = await res.json();
    if(result.success){
      showResult(currentTab, true, result.message);
    } else {
      showResult(currentTab, false, result.error);
    }
  } catch(e) {
    showResult(currentTab, false, 'Network error: ' + e.message);
  }
}

// Auto-fill today's date
document.getElementById('reg_mfg_date').valueAsDate = new Date();
document.getElementById('disp_date').valueAsDate = new Date();
</script>
</body>
</html>"""


# ─────────────────────────────────────────────
#  HTTP REQUEST HANDLER
# ─────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        pass  # Suppress verbose request logs

    def send_json(self, data, status=200):
        body = json.dumps(data, default=str).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, html):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode())

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/':
            self.send_html(DASHBOARD_HTML)
        elif path == '/entry':
            self.send_html(ENTRY_HTML)
        elif path == '/api/data':
            try:
                self.send_json(get_dashboard_data())
            except Exception as e:
                self.send_json({"error": str(e)}, 500)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == '/api/stage':
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length).decode())

            stage = body.get('stage')
            conn = None
            try:
                conn = get_conn()
                svc = TestingService(conn)

                if stage == 'register':
                    from datetime import date
                    d = date.fromisoformat(body['manufacturing_date'])
                    svc.register_cylinder(body['cylinder_id'], body['manufacturer'], d, body['batch_number'])
                    self.send_json({"success": True, "message": f"Cylinder {body['cylinder_id']} registered! Now queued for Degassing."})

                elif stage == 'degassing':
                    svc.degassing(body['cylinder_id'], float(body['residual_gas_level']), bool(body['valve_removed']))
                    self.send_json({"success": True, "message": f"Degassing passed! {body['cylinder_id']} moved to Visual Inspection."})

                elif stage == 'visual':
                    svc.visual_inspection(body['cylinder_id'], int(body['dent_level']), bool(body['bulge_flag']), int(body['corrosion_level']), bool(body['fire_damage']), body['inspector_id'])
                    self.send_json({"success": True, "message": f"Visual Inspection passed! {body['cylinder_id']} moved to Internal Inspection."})

                elif stage == 'internal':
                    svc.internal_inspection(body['cylinder_id'], int(body['internal_rust_level']), float(body['pitting_depth']))
                    self.send_json({"success": True, "message": f"Internal Inspection passed! {body['cylinder_id']} moved to Hydro Test."})

                elif stage == 'hydro':
                    svc.hydro_test(body['cylinder_id'], float(body['test_pressure']), float(body['expansion_value']), float(body['permanent_expansion']), bool(body['leakage_flag']))
                    self.send_json({"success": True, "message": f"Hydro Test passed! {body['cylinder_id']} moved to Valve Replacement."})

                elif stage == 'valve':
                    svc.valve_replacement(body['cylinder_id'], body['valve_type'], body['valve_batch'], float(body['torque_value']), body['valve_test_result'])
                    self.send_json({"success": True, "message": f"Valve Replacement passed! {body['cylinder_id']} moved to Leak Test."})

                elif stage == 'leak':
                    svc.leak_test(body['cylinder_id'], bool(body['leak_detected']), body['detection_method'])
                    self.send_json({"success": True, "message": f"Leak Test passed! {body['cylinder_id']} moved to Painting & Dispatch."})

                elif stage == 'dispatch':
                    from datetime import date
                    d = date.fromisoformat(body['dispatch_date'])
                    code = svc.painting_and_dispatch(body['cylinder_id'], body['paint_status'], d)
                    self.send_json({"success": True, "message": f"Cylinder {body['cylinder_id']} DISPATCHED! ✅ Status = Passed. Next Test Code: {code}"})

                else:
                    self.send_json({"success": False, "error": f"Unknown stage: {stage}"}, 400)

            except LPGTestingError as e:
                self.send_json({"success": False, "error": str(e)})
            except Exception as e:
                self.send_json({"success": False, "error": str(e)}, 500)
            finally:
                if conn:
                    conn.close()
        else:
            self.send_response(404)
            self.end_headers()


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    server = HTTPServer(('0.0.0.0', port), Handler)
    print("=" * 60)
    print("  LPG Cylinder Testing - Web Application")
    print("=" * 60)
    print(f"  Dashboard:   http://0.0.0.0:{port}")
    print(f"  Entry Page:  http://0.0.0.0:{port}/entry")
    print(f"  Press Ctrl+C to stop")
    print("=" * 60)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
