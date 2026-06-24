"""
Skill runner — wraps the mellea-skills CLI for compile / run / certify operations
and provides helpers to discover skill specs and compiled packages.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

# ── CLI binary resolution ─────────────────────────────────────────────────────
# Prefer the mellea-skills binary installed inside the same venv as the app so
# it works regardless of the shell environment / active virtualenv.

def _mellea_bin() -> str:
    """Return the absolute path to the mellea-skills executable.

    Resolution order:
    1. <venv>/bin/mellea-skills  — the venv the app itself is running inside
    2. mellea-skills              — fall back to PATH (works if already active)
    """
    # sys.executable is e.g. /project/venv/bin/python
    candidate = Path(sys.executable).parent / "mellea-skills"
    if candidate.exists():
        return str(candidate)
    return "mellea-skills"


_MELLEA = _mellea_bin()


# ── Env forwarding ────────────────────────────────────────────────────────────
# mellea-skills compile calls the Anthropic API directly; the subprocess must
# receive the credentials.  We also honour a .env file at the project root so
# the app works whether or not the user's shell has the vars exported.

_ENV_VARS = [
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_AUTH_TOKEN",
    "OLLAMA_API_URL",
]

def _load_dotenv() -> dict[str, str]:
    """Parse <project_root>/.env and return a dict of key=value pairs."""
    env_file = Path(__file__).parent.parent / ".env"
    result: dict[str, str] = {}
    if not env_file.exists():
        return result
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            result[key.strip()] = value.strip()
    return result

def _build_env() -> dict[str, str]:
    """Return the current process env enriched with .env values and the venv bin on PATH."""
    env = os.environ.copy()
    # Overlay .env values only for keys that are currently empty/missing
    for k, v in _load_dotenv().items():
        if k not in env or not env[k]:
            env[k] = v
    # Ensure the venv bin/ is first on PATH so mellea-skills finds its own deps,
    # and add common system bin locations so the `claude` CLI is discoverable
    # even if the app was launched without a full interactive shell PATH.
    venv_bin = str(Path(_MELLEA).parent)
    extra_paths = [
        venv_bin,
        "/opt/homebrew/bin",   # Homebrew (Apple Silicon / Intel Mac)
        "/usr/local/bin",      # Homebrew (Intel) / system
        "/usr/bin",
    ]
    existing = env.get("PATH", "")
    env["PATH"] = os.pathsep.join(extra_paths) + os.pathsep + existing
    return env


# ── Discovery helpers ─────────────────────────────────────────────────────────

def discover_input_skills(root: Path) -> list[dict[str, str]]:
    """
    Recursively scan `root` for spec.md or SKILL.md files and return
    a list of skill descriptors.
    """
    skills: list[dict[str, str]] = []
    if not root.exists():
        return skills
    for spec in sorted(root.rglob("spec.md")) + sorted(root.rglob("SKILL.md")):
        name = spec.parent.name
        tier = _infer_tier(spec)
        emoji = _infer_emoji(spec)
        skills.append({
            "name": name,
            "path": str(spec),
            "tier": tier,
            "emoji": emoji,
        })
    return skills


def discover_compiled_skills(search_roots: list[Path]) -> list[dict[str, str]]:
    """
    Find all *_mellea/ directories under the given search roots.
    """
    packages: list[dict[str, str]] = []
    for root in search_roots:
        if not root.exists():
            continue
        for d in sorted(root.rglob("*_mellea")):
            if d.is_dir():
                packages.append({
                    "name": d.name,
                    "path": str(d),
                    "parent": str(d.parent),
                })
    return packages


def get_audit_artifacts(skill_name: str, search_roots: list[Path]) -> dict[str, Any] | None:
    """
    Locate the audit/ directory adjacent to a compiled *_mellea package and
    return its contents as a dict.
    """
    for root in search_roots:
        if not root.exists():
            continue
        # Look for <skill_name>_mellea adjacent audit/ dir
        for mellea_dir in root.rglob(f"{skill_name}_mellea"):
            audit_dir = mellea_dir.parent / "audit"
            if audit_dir.exists():
                return _read_audit_dir(audit_dir)
        # Also try skill_name directly
        for candidate in root.rglob(skill_name):
            if candidate.is_dir():
                audit_dir = candidate / "audit"
                if audit_dir.exists():
                    return _read_audit_dir(audit_dir)
    return None


def _read_audit_dir(audit_dir: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "audit_dir": str(audit_dir),
        "files": [f.name for f in sorted(audit_dir.iterdir()) if f.is_file()],
    }
    # Policy manifest
    pm = audit_dir / "policy_manifest.json"
    if pm.exists():
        try:
            result["policy_manifest"] = json.loads(pm.read_text())
        except json.JSONDecodeError:
            result["policy_manifest"] = pm.read_text()

    # CERTIFICATION.md
    cert = audit_dir / "CERTIFICATION.md"
    if cert.exists():
        result["certification_md"] = cert.read_text()

    # POLICY.md
    pol = audit_dir / "POLICY.md"
    if pol.exists():
        result["policy_md"] = pol.read_text()

    # audit_trail.jsonl — last 20 lines
    trail = audit_dir / "audit_trail.jsonl"
    if trail.exists():
        lines = trail.read_text().strip().splitlines()[-20:]
        result["audit_trail_tail"] = [json.loads(l) for l in lines if l.strip()]

    # pipeline_report.json
    pr = audit_dir / "pipeline_report.json"
    if pr.exists():
        try:
            result["pipeline_report"] = json.loads(pr.read_text())
        except json.JSONDecodeError:
            pass

    return result


# ── CLI wrappers ──────────────────────────────────────────────────────────────

def compile_skill(
    skill_path: Path,
    model: str = "claude-sonnet-4-5-20250929",
    repair_mode: bool = False,
) -> dict[str, Any]:
    """
    Invoke: mellea-skills compile <skill_path> [--repair-mode] [--model <model>]
    """
    cmd = [_MELLEA, "compile", str(skill_path), "--model", model]
    if repair_mode:
        cmd.insert(2, "--repair-mode")

    result = _run_command(cmd, label="compile")
    return result


def run_skill_pipeline(
    compiled_dir: Path,
    fixture: str | None = None,
    enforce: bool = False,
    no_guardian: bool = False,
) -> dict[str, Any]:
    """
    Invoke: mellea-skills run <compiled_dir> [--fixture <name>] [--enforce] [--no_guardian]
    """
    cmd = [_MELLEA, "run", str(compiled_dir)]
    if fixture:
        cmd += ["--fixture", fixture]
    if enforce:
        cmd.append("--enforce")
    if no_guardian:
        cmd.append("--no_guardian")

    return _run_command(cmd, label="run")


def certify_skill(
    compiled_dir: Path,
    fixture: str | None = None,
    enforce: bool = False,
    model: str = "granite3.3:8b",
    guardian_model: str = "ibm/granite3.3-guardian:8b",
    inference_engine: str = "ollama",
) -> dict[str, Any]:
    """
    Invoke: mellea-skills certify <compiled_dir> [options]
    """
    cmd = [
        _MELLEA, "certify", str(compiled_dir),
        "--model", model,
        "--guardian-model", guardian_model,
        "--inference-engine", inference_engine,
    ]
    if fixture:
        cmd += ["--fixture", fixture]
    if enforce:
        cmd.append("--enforce")

    result = _run_command(cmd, label="certify")

    # Attach audit artifacts if they exist
    skill_name = compiled_dir.name.replace("_mellea", "")
    artifacts = get_audit_artifacts(skill_name, search_roots=[compiled_dir.parent])
    if artifacts:
        result["audit_artifacts"] = artifacts

    return result


# ── Internal helpers ──────────────────────────────────────────────────────────

def _run_command(cmd: list[str], label: str = "") -> dict[str, Any]:
    """
    Execute a shell command, return stdout / stderr / return code as a dict.
    Credentials (.env / shell env) are forwarded to the subprocess automatically.
    """
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,  # 5-minute timeout for compile / certify
            env=_build_env(),
        )
        success = proc.returncode == 0
        return {
            "success": success,
            "command": " ".join(cmd),
            "label": label,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "output": (proc.stdout or "") + (proc.stderr or ""),
        }
    except FileNotFoundError as exc:
        return {
            "success": False,
            "command": " ".join(cmd),
            "label": label,
            "returncode": -1,
            "stdout": "",
            "stderr": str(exc),
            "output": f"Command not found: {cmd[0]}\n"
                      f"Please install mellea-skills-compiler:\n"
                      f"  git clone https://github.com/generative-computing/mellea-skills-compiler\n"
                      f"  cd mellea-skills-compiler && pip install -e .",
            "error": f"Executable not found: {cmd[0]}",
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "command": " ".join(cmd),
            "label": label,
            "returncode": -1,
            "stdout": "",
            "stderr": "Command timed out after 300 seconds",
            "output": "Timeout — the operation took longer than 5 minutes.",
        }


def _infer_tier(spec: Path) -> str:
    """Best-effort tier classification from spec metadata or known names."""
    known_t1 = {"weather", "sentry-find-bugs", "superpowers-systematic-debugging",
                 "security-review", "sentry-code-review", "dstiliadis-security-review",
                 "security-engineer", "checklist"}
    known_t3 = {"clawdefender", "anthropic-webapp-testing", "1password", "github",
                 "slack", "appdeploy", "coding-agent"}
    name = spec.parent.name
    if name in known_t1:
        return "T1"
    if name in known_t3:
        return "T3"
    return "T2"


def _infer_emoji(spec: Path) -> str:
    """Assign an emoji from the spec name for visual differentiation."""
    mapping = {
        "weather": "☔",
        "security-review": "🔐",
        "sentry-find-bugs": "🐛",
        "superpowers-systematic-debugging": "🔍",
        "clawdefender": "🛡️",
        "anthropic-doc-coauthoring": "📝",
        "anthropic-webapp-testing": "🌐",
        "checklist": "✅",
        "github": "🐙",
        "slack": "💬",
        "appdeploy": "🚀",
        "coding-agent": "💻",
        "sentry-code-review": "👁️",
        "1password": "🔑",
    }
    return mapping.get(spec.parent.name, "📄")
