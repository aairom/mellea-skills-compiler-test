"""
Mellea Skills Compiler — End-to-End Demo Application
FastAPI web interface for compiling, running, and certifying Mellea agent skills.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.output_formatter import format_certification_report
from src.skill_runner import (
    certify_skill,
    compile_skill,
    discover_input_skills,
    discover_compiled_skills,
    get_audit_artifacts,
    run_skill_pipeline,
)

# ── App ─────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Mellea Skills Compiler Demo",
    description="End-to-end demonstration of the Mellea Skills Compiler pipeline",
    version="1.0.0",
)

# ── Request / Response models ────────────────────────────────────────────────

class CompileRequest(BaseModel):
    skill_path: str          # path to spec.md or skill directory inside input/
    model: str = "claude-sonnet-4-5-20250929"
    repair_mode: bool = False


class RunRequest(BaseModel):
    compiled_skill_dir: str  # path to compiled *_mellea directory
    fixture: str | None = None
    enforce: bool = False
    no_guardian: bool = False


class CertifyRequest(BaseModel):
    compiled_skill_dir: str
    fixture: str | None = None
    enforce: bool = False
    model: str = "granite3.3:8b"
    guardian_model: str = "ibm/granite3.3-guardian:8b"
    inference_engine: str = "ollama"


# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the dashboard UI."""
    return _render_dashboard()


@app.get("/api/skills/input")
async def list_input_skills():
    """List all skill specs found recursively under input/."""
    skills = discover_input_skills(Path("input"))
    return {"skills": skills}


@app.get("/api/skills/compiled")
async def list_compiled_skills():
    """List all compiled *_mellea packages found under input/ and output/."""
    skills = discover_compiled_skills([Path("input"), Path("output")])
    return {"skills": skills}


@app.post("/api/compile")
async def compile(req: CompileRequest, background_tasks: BackgroundTasks):
    """
    Compile a skill specification into a typed Mellea pipeline package.
    Runs: mellea-skills compile <path> [--repair-mode] [--model <model>]
    """
    skill_path = Path(req.skill_path)
    if not skill_path.exists():
        raise HTTPException(status_code=404, detail=f"Skill path not found: {skill_path}")

    result = compile_skill(
        skill_path=skill_path,
        model=req.model,
        repair_mode=req.repair_mode,
    )
    return result


@app.post("/api/run")
async def run(req: RunRequest):
    """
    Run a compiled skill pipeline against an optional fixture.
    Runs: mellea-skills run <compiled_dir> [--fixture <name>] [--enforce] [--no_guardian]
    """
    compiled_dir = Path(req.compiled_skill_dir)
    if not compiled_dir.exists():
        raise HTTPException(status_code=404, detail=f"Compiled skill not found: {compiled_dir}")

    result = run_skill_pipeline(
        compiled_dir=compiled_dir,
        fixture=req.fixture,
        enforce=req.enforce,
        no_guardian=req.no_guardian,
    )
    return result


@app.post("/api/certify")
async def certify(req: CertifyRequest):
    """
    Run the full end-to-end certification pipeline.
    Runs: mellea-skills certify <compiled_dir> [options]
    """
    compiled_dir = Path(req.compiled_skill_dir)
    if not compiled_dir.exists():
        raise HTTPException(status_code=404, detail=f"Compiled skill not found: {compiled_dir}")

    result = certify_skill(
        compiled_dir=compiled_dir,
        fixture=req.fixture,
        enforce=req.enforce,
        model=req.model,
        guardian_model=req.guardian_model,
        inference_engine=req.inference_engine,
    )
    return result


@app.get("/api/audit/{skill_name}")
async def get_audit(skill_name: str):
    """
    Return certification artifacts (policy_manifest, CERTIFICATION.md, audit_trail)
    for a given compiled skill name.
    """
    # Search for audit/ directory adjacent to any *_mellea package
    artifacts = get_audit_artifacts(skill_name, search_roots=[Path("input"), Path("output")])
    if not artifacts:
        raise HTTPException(status_code=404, detail=f"No audit artifacts found for: {skill_name}")
    return artifacts


@app.get("/api/report/{skill_name}")
async def get_report(skill_name: str):
    """Return a formatted HTML certification report for display in the dashboard."""
    artifacts = get_audit_artifacts(skill_name, search_roots=[Path("input"), Path("output")])
    if not artifacts:
        raise HTTPException(status_code=404, detail=f"No audit artifacts found for: {skill_name}")
    html = format_certification_report(skill_name, artifacts)
    return HTMLResponse(content=html)


@app.get("/api/status")
async def status():
    """Return environment / dependency status for the demo."""
    checks = _check_dependencies()
    return {"status": "ok" if all(v["ok"] for v in checks.values()) else "degraded", "checks": checks}


# ── UI helper ────────────────────────────────────────────────────────────────

def _render_dashboard() -> str:
    """Return the full single-page HTML dashboard."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Mellea Skills Compiler — Demo</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:-apple-system,"Segoe UI",system-ui,sans-serif;font-size:14px;line-height:1.6;color:#1f2328;background:#f7f8fa}
  header{background:#fff;border-bottom:1px solid #e5e7eb;padding:14px 24px;display:flex;align-items:center;gap:12px}
  header h1{font-size:18px;font-weight:600}
  header .badge{background:#3b82d4;color:#fff;border-radius:4px;padding:2px 8px;font-size:11px;font-weight:600}
  .layout{display:grid;grid-template-columns:260px 1fr;min-height:calc(100vh - 53px)}
  .sidebar{background:#fff;border-right:1px solid #e5e7eb;padding:20px 16px}
  .sidebar h2{font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.5px;color:#57606a;margin-bottom:12px}
  .skill-item{padding:8px 10px;border-radius:6px;cursor:pointer;display:flex;align-items:center;gap:8px;border:1px solid transparent;margin-bottom:4px;font-size:13px}
  .skill-item:hover{background:#f7f8fa;border-color:#e5e7eb}
  .skill-item.active{background:#eef4ff;border-color:#3b82d4;color:#3b82d4}
  .skill-item .pill{margin-left:auto;background:#f0f0f0;border-radius:10px;padding:1px 6px;font-size:10px;color:#57606a}
  .main{padding:24px;overflow-y:auto}
  .card{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:20px;margin-bottom:20px}
  .card-title{font-size:15px;font-weight:600;margin-bottom:4px}
  .card-desc{font-size:13px;color:#57606a;margin-bottom:16px}
  .section-title{font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.5px;color:#57606a;margin-bottom:10px}
  .pipeline-steps{display:flex;gap:0;margin-bottom:20px}
  .step{flex:1;background:#f7f8fa;border:1px solid #e5e7eb;padding:14px 16px;position:relative}
  .step:not(:last-child){border-right:none}
  .step:first-child{border-radius:6px 0 0 6px}
  .step:last-child{border-radius:0 6px 6px 0}
  .step .num{font-size:10px;font-weight:700;color:#57606a;text-transform:uppercase;letter-spacing:.5px}
  .step .label{font-size:13px;font-weight:600;margin-top:2px}
  .step .sub{font-size:11px;color:#57606a;margin-top:2px}
  .step.active-step{background:#eef4ff;border-color:#3b82d4}
  .step.done-step{background:#f0fdf4;border-color:#22c55e}
  .btn{display:inline-flex;align-items:center;gap:6px;padding:8px 16px;border-radius:6px;font-size:13px;font-weight:500;cursor:pointer;border:1px solid transparent;transition:opacity .15s}
  .btn:hover{opacity:.85}
  .btn:disabled{opacity:.4;cursor:not-allowed}
  .btn-primary{background:#3b82d4;color:#fff;border-color:#3b82d4}
  .btn-secondary{background:#fff;color:#1f2328;border-color:#d1d5db}
  .btn-success{background:#16a34a;color:#fff;border-color:#16a34a}
  .btn-danger{background:#dc2626;color:#fff;border-color:#dc2626}
  .btn-group{display:flex;gap:8px;flex-wrap:wrap}
  label{font-size:12px;font-weight:500;color:#57606a;display:block;margin-bottom:4px}
  input,select{width:100%;padding:7px 10px;border:1px solid #d1d5db;border-radius:6px;font-size:13px;outline:none}
  input:focus,select:focus{border-color:#3b82d4}
  .form-row{margin-bottom:12px}
  .form-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
  .checkbox-row{display:flex;align-items:center;gap:8px;margin-bottom:8px}
  .checkbox-row input{width:auto}
  .output-box{background:#0d1117;color:#e6edf3;border-radius:6px;padding:16px;font-family:'SF Mono','Consolas',monospace;font-size:12px;line-height:1.7;max-height:420px;overflow-y:auto;white-space:pre-wrap;word-break:break-all;margin-top:12px}
  .output-box.empty{color:#57606a;font-style:italic}
  .badge-severity{display:inline-block;padding:1px 7px;border-radius:10px;font-size:11px;font-weight:600}
  .sev-critical{background:#fee2e2;color:#b91c1c}
  .sev-high{background:#fef3c7;color:#b45309}
  .sev-medium{background:#fff7ed;color:#c2410c}
  .sev-low{background:#f0fdf4;color:#15803d}
  .sev-info{background:#eff6ff;color:#1d4ed8}
  .sev-clean{background:#f0fdf4;color:#15803d}
  .status-dot{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:4px}
  .dot-ok{background:#22c55e}
  .dot-warn{background:#f59e0b}
  .dot-err{background:#ef4444}
  .spinner{display:inline-block;width:14px;height:14px;border:2px solid #e5e7eb;border-top-color:#3b82d4;border-radius:50%;animation:spin .7s linear infinite}
  @keyframes spin{to{transform:rotate(360deg)}}
  .tabs{display:flex;gap:0;border-bottom:1px solid #e5e7eb;margin-bottom:16px}
  .tab{padding:8px 16px;font-size:13px;font-weight:500;cursor:pointer;border:1px solid transparent;border-bottom:none;border-radius:6px 6px 0 0;color:#57606a;margin-bottom:-1px}
  .tab.active{background:#fff;border-color:#e5e7eb;color:#1f2328}
  .tab-content{display:none}
  .tab-content.active{display:block}
  .finding-card{border:1px solid #e5e7eb;border-radius:6px;padding:12px 14px;margin-bottom:10px}
  .finding-card.critical{border-left:3px solid #ef4444}
  .finding-card.high{border-left:3px solid #f59e0b}
  .finding-card.medium{border-left:3px solid #f97316}
  .finding-card.low{border-left:3px solid #22c55e}
  .finding-card.info{border-left:3px solid #3b82d4}
  .finding-title{font-weight:600;font-size:13px;margin-bottom:4px}
  .finding-meta{font-size:11px;color:#57606a;margin-bottom:6px}
  .finding-body{font-size:12px;color:#374151}
  .finding-rec{background:#f0fdf4;border-radius:4px;padding:6px 10px;font-size:12px;margin-top:6px;color:#15803d}
  .stat-row{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px}
  .stat-box{background:#f7f8fa;border:1px solid #e5e7eb;border-radius:6px;padding:12px 16px;min-width:80px;text-align:center}
  .stat-box .val{font-size:22px;font-weight:700}
  .stat-box .lbl{font-size:11px;color:#57606a;text-transform:uppercase;letter-spacing:.5px}
  .empty-state{text-align:center;padding:40px;color:#57606a}
  .empty-state .icon{font-size:32px;margin-bottom:8px}
  footer{text-align:center;font-size:11px;color:#57606a;padding:16px;border-top:1px solid #e5e7eb;background:#fff;margin-top:40px}
  .notification{position:fixed;top:16px;right:16px;z-index:999;background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:12px 16px;box-shadow:0 4px 12px rgba(0,0,0,.08);max-width:340px;font-size:13px;display:none}
  .notification.show{display:flex;align-items:center;gap:10px}
  .notification.success{border-left:3px solid #22c55e}
  .notification.error{border-left:3px solid #ef4444}
  .notification.info{border-left:3px solid #3b82d4}
</style>
</head>
<body>

<header>
  <span style="font-size:20px">🔧</span>
  <h1>Mellea Skills Compiler</h1>
  <span class="badge">Demo</span>
  <div style="margin-left:auto;display:flex;align-items:center;gap:8px;font-size:12px;color:#57606a">
    <span id="env-status">Checking dependencies…</span>
  </div>
</header>

<div class="layout">
  <!-- Sidebar -->
  <aside class="sidebar">
    <h2>Input Skills</h2>
    <div id="skill-list">
      <div class="empty-state"><div class="spinner"></div></div>
    </div>
    <div style="margin-top:16px">
      <h2>Compiled Packages</h2>
      <div id="compiled-list">
        <div style="color:#57606a;font-size:12px;padding:4px 0">None yet — compile a skill first</div>
      </div>
    </div>
  </aside>

  <!-- Main content -->
  <main class="main">
    <!-- Pipeline overview -->
    <div class="card" id="pipeline-overview">
      <div class="card-title">Pipeline Overview</div>
      <div class="card-desc">Mellea Skills Compiler operates as a two-step workflow — <strong>compile</strong> then <strong>certify</strong>. Select a skill from the sidebar to begin.</div>
      <div class="pipeline-steps" id="pipeline-steps">
        <div class="step" id="step-compile">
          <div class="num">Step 1</div>
          <div class="label">Compile</div>
          <div class="sub">spec.md → typed Mellea pipeline</div>
        </div>
        <div class="step" id="step-run">
          <div class="num">Step 2</div>
          <div class="label">Run</div>
          <div class="sub">Execute against fixtures</div>
        </div>
        <div class="step" id="step-certify">
          <div class="num">Step 3</div>
          <div class="label">Certify</div>
          <div class="sub">Risk identification + compliance report</div>
        </div>
        <div class="step" id="step-audit">
          <div class="num">Step 4</div>
          <div class="label">Audit</div>
          <div class="sub">Inspect artifacts + policy manifest</div>
        </div>
      </div>
    </div>

    <!-- Tabs -->
    <div class="card">
      <div class="tabs">
        <div class="tab active" onclick="switchTab('compile')">1 · Compile</div>
        <div class="tab" onclick="switchTab('run')">2 · Run</div>
        <div class="tab" onclick="switchTab('certify')">3 · Certify</div>
        <div class="tab" onclick="switchTab('audit')">4 · Audit</div>
      </div>

      <!-- Compile tab -->
      <div class="tab-content active" id="tab-compile">
        <div class="section-title">Compile Skill Specification</div>
        <div class="form-grid">
          <div class="form-row">
            <label>Skill Path (spec.md or directory)</label>
            <input type="text" id="compile-path" placeholder="input/weather/spec.md" />
          </div>
          <div class="form-row">
            <label>Claude Model</label>
            <select id="compile-model">
              <option value="claude-sonnet-4-5">claude-sonnet-4-5 (default)</option>
              <option value="claude-opus-4-5">claude-opus-4-5</option>
              <option value="aws/claude-opus-4-5">aws/claude-opus-4-5</option>
              <option value="aws/claude-sonnet-4-5">aws/claude-sonnet-4-5</option>
            </select>
          </div>
        </div>
        <div class="checkbox-row">
          <input type="checkbox" id="compile-repair" />
          <label style="margin:0">Repair Mode (fix compilation errors)</label>
        </div>
        <div class="btn-group" style="margin-top:12px">
          <button class="btn btn-primary" onclick="doCompile()">
            <span>▶ Compile</span>
          </button>
          <button class="btn btn-secondary" onclick="loadSkillPaths()">↺ Refresh</button>
        </div>
        <div id="compile-output" class="output-box empty">Output will appear here…</div>
      </div>

      <!-- Run tab -->
      <div class="tab-content" id="tab-run">
        <div class="section-title">Run Compiled Pipeline</div>
        <div class="form-grid">
          <div class="form-row">
            <label>Compiled Skill Directory (*_mellea)</label>
            <input type="text" id="run-dir" placeholder="input/weather/weather_mellea" />
          </div>
          <div class="form-row">
            <label>Fixture Name (optional)</label>
            <input type="text" id="run-fixture" placeholder="e.g. rain_check" />
          </div>
        </div>
        <div class="checkbox-row">
          <input type="checkbox" id="run-enforce" />
          <label style="margin:0">--enforce (block execution on Guardian risk detection)</label>
        </div>
        <div class="checkbox-row">
          <input type="checkbox" id="run-no-guardian" />
          <label style="margin:0">--no_guardian (skip Guardian checks)</label>
        </div>
        <div class="btn-group" style="margin-top:12px">
          <button class="btn btn-primary" onclick="doRun()">▶ Run Pipeline</button>
        </div>
        <div id="run-output" class="output-box empty">Output will appear here…</div>
      </div>

      <!-- Certify tab -->
      <div class="tab-content" id="tab-certify">
        <div class="section-title">Full Certification Pipeline</div>
        <div class="form-grid">
          <div class="form-row">
            <label>Compiled Skill Directory (*_mellea)</label>
            <input type="text" id="certify-dir" placeholder="input/weather/weather_mellea" />
          </div>
          <div class="form-row">
            <label>Fixture Name (optional)</label>
            <input type="text" id="certify-fixture" placeholder="e.g. rain_check" />
          </div>
          <div class="form-row">
            <label>Risk Model (Ollama)</label>
            <input type="text" id="certify-model" value="granite3.3:8b" />
          </div>
          <div class="form-row">
            <label>Guardian Model (Ollama)</label>
            <input type="text" id="certify-guardian" value="ibm/granite3.3-guardian:8b" />
          </div>
        </div>
        <div class="checkbox-row">
          <input type="checkbox" id="certify-enforce" />
          <label style="margin:0">--enforce (block on risk detection)</label>
        </div>
        <div class="btn-group" style="margin-top:12px">
          <button class="btn btn-success" onclick="doCertify()">✔ Run Certification</button>
        </div>
        <div id="certify-output" class="output-box empty">Output will appear here…</div>
      </div>

      <!-- Audit tab -->
      <div class="tab-content" id="tab-audit">
        <div class="section-title">Inspect Certification Artifacts</div>
        <div class="form-row">
          <label>Skill Name (e.g. weather)</label>
          <input type="text" id="audit-skill-name" placeholder="weather" />
        </div>
        <div class="btn-group" style="margin-top:12px">
          <button class="btn btn-secondary" onclick="doLoadAudit()">📄 Load Artifacts</button>
          <button class="btn btn-primary" onclick="doLoadReport()">📊 View Report</button>
        </div>
        <div id="audit-content" style="margin-top:16px"></div>
      </div>
    </div>
  </main>
</div>

<div class="notification" id="notification"></div>

<footer>Made with IBM Bob</footer>

<script>
// ── State ──────────────────────────────────────────────────────────────────
let selectedSkill = null;

// ── Init ───────────────────────────────────────────────────────────────────
(async () => {
  await checkStatus();
  await loadSkillPaths();
  await loadCompiledSkills();
})();

async function checkStatus() {
  try {
    const r = await fetch('/api/status');
    const d = await r.json();
    const el = document.getElementById('env-status');
    const ok = d.status === 'ok';
    el.innerHTML = '<span class="status-dot ' + (ok ? 'dot-ok' : 'dot-warn') + '"></span>' +
      (ok ? 'Environment ready' : 'Some dependencies missing');
  } catch(e) {
    document.getElementById('env-status').textContent = 'Status check failed';
  }
}

async function loadSkillPaths() {
  const r = await fetch('/api/skills/input');
  const d = await r.json();
  const el = document.getElementById('skill-list');
  if (!d.skills || d.skills.length === 0) {
    el.innerHTML = '<div style="color:#57606a;font-size:12px;padding:4px 0">No specs found in input/</div>';
    return;
  }
  el.innerHTML = d.skills.map(s => `
    <div class="skill-item" onclick="selectSkill('${s.path}','${s.name}')" id="skill-${s.name}">
      <span>${s.emoji || '📄'}</span>
      <div>
        <div>${s.name}</div>
        <div style="font-size:10px;color:#57606a">${s.path}</div>
      </div>
      <span class="pill">${s.tier || 'T1'}</span>
    </div>`).join('');
}

async function loadCompiledSkills() {
  const r = await fetch('/api/skills/compiled');
  const d = await r.json();
  const el = document.getElementById('compiled-list');
  if (!d.skills || d.skills.length === 0) {
    el.innerHTML = '<div style="color:#57606a;font-size:12px;padding:4px 0">None yet — compile a skill first</div>';
    return;
  }
  el.innerHTML = d.skills.map(s => `
    <div class="skill-item" onclick="selectCompiled('${s.path}','${s.name}')">
      <span>📦</span>
      <div>
        <div>${s.name}</div>
        <div style="font-size:10px;color:#57606a">${s.path}</div>
      </div>
    </div>`).join('');
}

function selectSkill(path, name) {
  document.querySelectorAll('.skill-item').forEach(e => e.classList.remove('active'));
  const el = document.getElementById('skill-' + name);
  if (el) el.classList.add('active');
  document.getElementById('compile-path').value = path;
  document.getElementById('audit-skill-name').value = name;
  switchTab('compile');
  notify('Selected: ' + name, 'info');
}

function selectCompiled(path, name) {
  document.getElementById('run-dir').value = path;
  document.getElementById('certify-dir').value = path;
  document.getElementById('audit-skill-name').value = name.replace('_mellea', '');
  switchTab('run');
}

// ── Actions ────────────────────────────────────────────────────────────────

async function doCompile() {
  const path = document.getElementById('compile-path').value.trim();
  if (!path) { notify('Enter a skill path', 'error'); return; }
  const body = {
    skill_path: path,
    model: document.getElementById('compile-model').value,
    repair_mode: document.getElementById('compile-repair').checked,
  };
  showOutput('compile', '⏳ Compiling…');
  markStep('step-compile', 'active');
  try {
    const r = await fetch('/api/compile', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body) });
    const d = await r.json();
    showOutput('compile', JSON.stringify(d, null, 2));
    if (d.success) {
      markStep('step-compile', 'done');
      notify('Compilation complete: ' + path, 'success');
      await loadCompiledSkills();
    } else {
      markStep('step-compile', 'none');
      notify('Compilation failed', 'error');
    }
  } catch(e) {
    showOutput('compile', 'Error: ' + e.message);
    notify('Request failed: ' + e.message, 'error');
  }
}

async function doRun() {
  const dir = document.getElementById('run-dir').value.trim();
  if (!dir) { notify('Enter a compiled skill directory', 'error'); return; }
  const body = {
    compiled_skill_dir: dir,
    fixture: document.getElementById('run-fixture').value.trim() || null,
    enforce: document.getElementById('run-enforce').checked,
    no_guardian: document.getElementById('run-no-guardian').checked,
  };
  showOutput('run', '⏳ Running pipeline…');
  markStep('step-run', 'active');
  try {
    const r = await fetch('/api/run', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body) });
    const d = await r.json();
    showOutput('run', JSON.stringify(d, null, 2));
    markStep('step-run', d.success ? 'done' : 'none');
    notify(d.success ? 'Pipeline run complete' : 'Pipeline run failed', d.success ? 'success' : 'error');
  } catch(e) {
    showOutput('run', 'Error: ' + e.message);
    notify('Request failed', 'error');
  }
}

async function doCertify() {
  const dir = document.getElementById('certify-dir').value.trim();
  if (!dir) { notify('Enter a compiled skill directory', 'error'); return; }
  const body = {
    compiled_skill_dir: dir,
    fixture: document.getElementById('certify-fixture').value.trim() || null,
    enforce: document.getElementById('certify-enforce').checked,
    model: document.getElementById('certify-model').value,
    guardian_model: document.getElementById('certify-guardian').value,
    inference_engine: 'ollama',
  };
  showOutput('certify', '⏳ Running certification…');
  markStep('step-certify', 'active');
  try {
    const r = await fetch('/api/certify', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body) });
    const d = await r.json();
    showOutput('certify', JSON.stringify(d, null, 2));
    markStep('step-certify', d.success ? 'done' : 'none');
    if (d.success) {
      notify('Certification complete!', 'success');
      markStep('step-audit', 'active');
    }
  } catch(e) {
    showOutput('certify', 'Error: ' + e.message);
  }
}

async function doLoadAudit() {
  const name = document.getElementById('audit-skill-name').value.trim();
  if (!name) { notify('Enter a skill name', 'error'); return; }
  try {
    const r = await fetch('/api/audit/' + encodeURIComponent(name));
    if (!r.ok) { document.getElementById('audit-content').innerHTML = '<div style="color:#ef4444">No audit artifacts found for: ' + name + '</div>'; return; }
    const d = await r.json();
    renderAuditArtifacts(d);
    markStep('step-audit', 'done');
  } catch(e) {
    document.getElementById('audit-content').innerHTML = '<div style="color:#ef4444">Error: ' + e.message + '</div>';
  }
}

async function doLoadReport() {
  const name = document.getElementById('audit-skill-name').value.trim();
  if (!name) { notify('Enter a skill name', 'error'); return; }
  try {
    const r = await fetch('/api/report/' + encodeURIComponent(name));
    if (!r.ok) { document.getElementById('audit-content').innerHTML = '<div style="color:#ef4444">No report found for: ' + name + '</div>'; return; }
    const html = await r.text();
    const div = document.getElementById('audit-content');
    div.innerHTML = html;
  } catch(e) {
    document.getElementById('audit-content').innerHTML = '<div style="color:#ef4444">Error: ' + e.message + '</div>';
  }
}

// ── Helpers ────────────────────────────────────────────────────────────────

function switchTab(name) {
  document.querySelectorAll('.tab').forEach((t,i) => { t.classList.toggle('active', ['compile','run','certify','audit'][i] === name); });
  document.querySelectorAll('.tab-content').forEach(t => { t.classList.toggle('active', t.id === 'tab-' + name); });
}

function showOutput(tab, text) {
  const el = document.getElementById(tab + '-output');
  if (!el) return;
  el.classList.remove('empty');
  el.textContent = text;
}

function markStep(id, state) {
  const el = document.getElementById(id);
  if (!el) return;
  el.classList.remove('active-step', 'done-step');
  if (state === 'active') el.classList.add('active-step');
  if (state === 'done') el.classList.add('done-step');
}

function notify(msg, type='info') {
  const el = document.getElementById('notification');
  const icons = {success:'✓', error:'✗', info:'ℹ'};
  el.className = 'notification show ' + type;
  el.innerHTML = '<span>' + (icons[type]||'') + '</span><span>' + msg + '</span>';
  setTimeout(() => el.classList.remove('show'), 4000);
}

function renderAuditArtifacts(d) {
  const c = document.getElementById('audit-content');
  let html = '<div class="section-title">Certification Artifacts</div>';
  if (d.policy_manifest) {
    const m = typeof d.policy_manifest === 'string' ? JSON.parse(d.policy_manifest) : d.policy_manifest;
    html += '<div style="margin-bottom:12px"><strong>Policy Manifest</strong> — ' + (m.risks?.length || 0) + ' risks identified</div>';
  }
  if (d.certification_md) {
    html += '<div class="output-box" style="max-height:300px">' + escHtml(d.certification_md) + '</div>';
  }
  if (d.files) {
    html += '<div style="margin-top:12px"><strong>Artifact files:</strong><ul style="margin-top:6px;padding-left:18px">' +
      d.files.map(f => '<li style="font-size:12px;color:#57606a">' + f + '</li>').join('') + '</ul></div>';
  }
  c.innerHTML = html;
}

function escHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
</script>
</body>
</html>"""


# ── Dependency checker ───────────────────────────────────────────────────────

def _run_check(cmd: list[str]) -> dict:
    """Run a single dependency check, returning ok/detail even if the binary is missing."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        return {"ok": r.returncode == 0, "detail": r.stdout.strip() or r.stderr.strip() or "ok"}
    except FileNotFoundError:
        return {"ok": False, "detail": f"not found — install {cmd[0]}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "detail": "timed out"}


def _check_dependencies() -> dict[str, dict]:
    checks: dict[str, dict] = {}

    # mellea-skills CLI — resolve from venv the same way skill_runner does
    # (mellea-skills has no --version flag; --help exits 0 and prints the version line)
    from src.skill_runner import _MELLEA
    result = _run_check([_MELLEA, "--help"])
    # Extract version from help text if present, else mark as available
    version = next(
        (line for line in result.get("detail", "").splitlines() if "version" in line.lower()),
        "available" if result["ok"] else result.get("detail", "not found"),
    )
    checks["mellea_skills"] = {"ok": result["ok"], "detail": version}

    # Ollama
    checks["ollama"] = _run_check(["ollama", "list"])
    if checks["ollama"]["ok"]:
        checks["ollama"]["detail"] = "available"

    # Python version
    pv = sys.version_info
    checks["python"] = {"ok": pv >= (3, 11), "detail": f"{pv.major}.{pv.minor}.{pv.micro}"}

    # Claude Code (claude)
    checks["claude_code"] = _run_check(["claude", "--version"])

    return checks
