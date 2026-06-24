"""
Output formatter — converts raw audit artifacts into readable HTML reports.
"""

from __future__ import annotations

from typing import Any


def format_certification_report(skill_name: str, artifacts: dict[str, Any]) -> str:
    """
    Produce a self-contained HTML block (not a full page) summarising
    the certification artifacts for display inside the dashboard.
    """
    parts: list[str] = []

    # ── Header ───────────────────────────────────────────────────────────────
    parts.append(f"""
<div style="margin-bottom:16px">
  <h3 style="font-size:16px;font-weight:700;margin-bottom:4px">
    Certification Report — <code>{skill_name}</code>
  </h3>
  <div style="font-size:12px;color:#57606a">Audit directory: {artifacts.get('audit_dir','—')}</div>
</div>
""")

    # ── Policy Manifest ───────────────────────────────────────────────────────
    pm = artifacts.get("policy_manifest")
    if pm:
        risks = pm.get("risks", []) if isinstance(pm, dict) else []
        n = len(risks)
        parts.append(f"""
<div style="background:#f7f8fa;border:1px solid #e5e7eb;border-radius:6px;padding:14px;margin-bottom:12px">
  <div style="font-size:13px;font-weight:600;margin-bottom:8px">
    📋 Policy Manifest — {n} risk{'s' if n != 1 else ''} identified
  </div>
""")
        for risk in risks[:10]:  # cap at 10 for display
            cat = risk.get("category", "")
            desc = risk.get("description", risk.get("name", ""))
            status = risk.get("governance_status", risk.get("coverage", "MANUAL"))
            color = {"AUTOMATED": "#22c55e", "PARTIAL": "#f59e0b", "MANUAL": "#ef4444"}.get(status, "#57606a")
            parts.append(f"""
  <div style="display:flex;align-items:baseline;gap:8px;margin-bottom:4px;font-size:12px">
    <span style="background:{color};color:#fff;border-radius:10px;padding:1px 6px;font-size:10px;white-space:nowrap">{status}</span>
    <span style="font-weight:500">{cat}</span>
    <span style="color:#57606a">{desc[:80]}{'…' if len(desc)>80 else ''}</span>
  </div>""")
        if n > 10:
            parts.append(f'  <div style="font-size:11px;color:#57606a;margin-top:4px">… and {n-10} more</div>')
        parts.append("</div>")

    # ── Certification MD ──────────────────────────────────────────────────────
    cert_md = artifacts.get("certification_md", "")
    if cert_md:
        # Simple MD → HTML: headers, bold, code
        html_cert = _md_to_html(cert_md)
        parts.append(f"""
<div style="background:#fff;border:1px solid #e5e7eb;border-radius:6px;padding:14px;margin-bottom:12px">
  <div style="font-size:13px;font-weight:600;margin-bottom:10px">📄 CERTIFICATION.md</div>
  <div style="font-size:12px;line-height:1.7;color:#374151">{html_cert}</div>
</div>
""")

    # ── Audit Trail Tail ─────────────────────────────────────────────────────
    trail = artifacts.get("audit_trail_tail", [])
    if trail:
        parts.append("""
<div style="background:#0d1117;border-radius:6px;padding:14px;margin-bottom:12px">
  <div style="font-size:12px;font-weight:600;color:#e6edf3;margin-bottom:8px">🔍 Audit Trail (last entries)</div>
""")
        for entry in trail[-5:]:
            verdict = entry.get("verdict", "")
            risk = entry.get("risk", entry.get("risk_detected", ""))
            ts = entry.get("timestamp", "")
            color = "#22c55e" if str(verdict).upper() in ("PASS", "SAFE", "0") else "#ef4444"
            parts.append(
                f'  <div style="font-family:monospace;font-size:11px;color:#8b949e;margin-bottom:3px">'
                f'<span style="color:{color}">{verdict or "—"}</span>'
                f'{" | " + str(risk)[:60] if risk else ""}'
                f'{" @ " + ts[:19] if ts else ""}'
                f'</div>'
            )
        parts.append("</div>")

    # ── Artifact file list ────────────────────────────────────────────────────
    files = artifacts.get("files", [])
    if files:
        file_items = "".join(f'<li style="font-size:12px;color:#57606a">{f}</li>' for f in files)
        parts.append(f"""
<div style="margin-bottom:12px">
  <div style="font-size:12px;font-weight:600;margin-bottom:6px">📁 Artifact Files</div>
  <ul style="padding-left:18px">{file_items}</ul>
</div>
""")

    if not parts:
        parts.append('<div style="color:#57606a">No certification artifacts found.</div>')

    return "".join(parts)


# ── Minimal Markdown → HTML ──────────────────────────────────────────────────

def _md_to_html(md: str) -> str:
    """Very lightweight Markdown renderer for common constructs only."""
    import re
    lines: list[str] = []
    for line in md.splitlines():
        # H3
        if line.startswith("### "):
            line = f"<strong style='display:block;margin-top:10px'>{line[4:]}</strong>"
        # H2
        elif line.startswith("## "):
            line = f"<strong style='display:block;font-size:13px;margin-top:12px'>{line[3:]}</strong>"
        # H1
        elif line.startswith("# "):
            line = f"<strong style='display:block;font-size:14px;margin-top:12px'>{line[2:]}</strong>"
        # Bullets
        elif line.startswith("- ") or line.startswith("* "):
            line = f"• {line[2:]}"
        # Inline code
        line = re.sub(r"`([^`]+)`", r"<code>\1</code>", line)
        # Bold
        line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        lines.append(line)
    return "<br>".join(lines)
