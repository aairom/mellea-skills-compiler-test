# Mellea Skills Compiler — End-to-End Demo

> **Practical showcase of the [Mellea Skills Compiler](https://github.com/generative-computing/mellea-skills-compiler)** — a certification pipeline for AI agent skills from IBM Research.

---

## What is This?

This project is a complete, runnable end-to-end demonstration of the Mellea Skills Compiler. It provides:

- **Two skill specifications** (`weather` and `security-review`) ready to compile and certify
- **A FastAPI web application** with a single-page dashboard to drive the full pipeline interactively
- **Clean CLI wrappers** (`src/skill_runner.py`) that invoke the `mellea-skills` tool
- **An HTML report generator** (`src/output_formatter.py`) that surfaces certification artifacts in the browser
- **Start / stop scripts** for detached process management

---

## Architecture

The demo implements the four-step Mellea pipeline:

```
spec.md  →  COMPILE  →  RUN  →  CERTIFY  →  AUDIT
                ↓          ↓          ↓           ↓
           *_mellea/   fixtures   audit/      report
            package   executed  artifacts   displayed
```

Full architecture with Mermaid diagrams: **[Docs/Architecture.md](Docs/Architecture.md)**

> 🚀 **New here?** See the **[Quickstart guide](Docs/Quickstart.md)** to be up and running in under 10 minutes.

### Pipeline Overview

| Step | Command | What it does |
|------|---------|--------------|
| 1 · **Compile** | `mellea-skills compile spec.md` | Decomposes the Markdown spec into a typed Mellea pipeline (Pydantic schemas, `@generative` extraction slots, validators, fixtures) via the `claude` CLI |
| 2 · **Run** | `mellea-skills run *_mellea/` | Executes the pipeline against fixtures; optional Guardian risk enforcement |
| 3 · **Certify** | `mellea-skills certify *_mellea/` | Full governance: AI Atlas Nexus risk ID → Guardian hooks → compliance report |
| 4 · **Audit** | (inspect `audit/`) | Policy manifest, CERTIFICATION.md, POLICY.md, audit_trail.jsonl |

---

## Prerequisites

| Requirement | Version | Notes |
|------------|---------|-------|
| Python | ≥ 3.11, < 3.14.4 | Required |
| Node.js / npm | any LTS | Required — for Claude Code CLI |
| [Claude Code](https://code.claude.com/docs/en/quickstart) (`claude` CLI) | latest | Required for **Compile** step — installed via npm |
| Anthropic API key | — | Required for **Compile** step; must have credit balance |
| [Ollama](https://ollama.com/) | any | Required for **Certify** step |
| [Mellea Skills Compiler](https://github.com/generative-computing/mellea-skills-compiler) | latest | Installed into the project venv automatically |

### Recommended Ollama Models

```bash
# For Risk Identification (Certify step)
ollama pull granite3.3:8b

# For Runtime Risk Detection (Guardian)
ollama pull ibm/granite3.3-guardian:8b
```

---

## Setup

### 1 · Install Claude Code (claude CLI)

The `compile` step internally calls the `claude` binary. Install it globally via npm:

```bash
npm install -g @anthropic-ai/claude-code
claude --version   # verify: should print version e.g. 2.1.187
```

### 2 · Install Mellea Skills Compiler

The project venv installs this automatically on first `./scripts/start.sh`, but you can
also do it manually:

```bash
git clone https://github.com/generative-computing/mellea-skills-compiler ~/mellea-skills-compiler
cd mellea-skills-compiler-test
python3 -m venv venv && source venv/bin/activate
pip install -e ~/mellea-skills-compiler
```

### 3 · Configure Credentials

Create a `.env` file from the provided template:

```bash
cp .env.example .env
```

Open `.env` and fill in your Anthropic API key:

```ini
# Minimum required
ANTHROPIC_API_KEY=sk-ant-...

# Optional — LiteLLM / custom gateway instead of direct Anthropic
# ANTHROPIC_BASE_URL=https://your-gateway/
# ANTHROPIC_AUTH_TOKEN=your-token

# Optional — if Ollama is not on localhost:11434
# OLLAMA_API_URL=http://localhost:11434
```

> **Note:** The `.env` file is read automatically at startup and forwarded to every subprocess. You do **not** need to `export` variables in your shell.

### 4 · Launch the Application

```bash
chmod +x scripts/start.sh scripts/stop.sh
./scripts/start.sh
```

The console will print:

```
📋 Loading environment from .env...
📦 Installing / updating dependencies...
🚀 Starting Mellea Skills Compiler Demo...

✅ App is running!
   PID : 12345
   URL : http://localhost:8080
   Logs: /path/to/app.log
```

Open **http://localhost:8080** in your browser.

---

## Using the Dashboard

### Sidebar

The left sidebar lists:
- **Input Skills** — spec.md files discovered recursively under `input/` (click to select)
- **Compiled Packages** — `*_mellea/` directories ready to run/certify

### Step 1 · Compile

1. Select a skill from the sidebar or type the path manually
2. Choose a Claude model from the dropdown (default: `claude-sonnet-4-5-20250929`)
3. (Optional) Enable **Repair Mode** to auto-fix compilation errors
4. Click **▶ Compile**

The compiled `*_mellea/` package is written alongside the spec.md.

### Step 2 · Run

1. Enter the compiled skill directory path (auto-filled when selecting from sidebar)
2. (Optional) specify a fixture name (e.g. `rain_check` for weather)
3. Toggle `--enforce` to block execution if Guardian detects risks
4. Click **▶ Run Pipeline**

### Step 3 · Certify

Full governance in one click:
1. Enter the compiled skill directory path
2. Configure Ollama models (defaults: `granite3.3:8b` + `ibm/granite3.3-guardian:8b`)
3. Click **✔ Run Certification**

Artifacts are written to `audit/` adjacent to the compiled package.

### Step 4 · Audit

1. Enter the skill name (e.g. `weather`)
2. Click **📄 Load Artifacts** to inspect raw JSON/Markdown artifacts
3. Click **📊 View Report** for a rendered HTML certification report

---

## CLI Usage (without the dashboard)

All operations can also be driven directly with the `mellea-skills` CLI:

```bash
# Activate the project venv first
source venv/bin/activate

# Compile
mellea-skills compile input/weather/spec.md --model claude-sonnet-4-5-20250929
mellea-skills compile input/security-review/spec.md --model claude-sonnet-4-5-20250929

# Run (assumes *_mellea was produced adjacent to spec.md)
mellea-skills run input/weather/weather_mellea --fixture rain_check
mellea-skills run input/weather/weather_mellea --enforce

# Certify
mellea-skills certify input/weather/weather_mellea
mellea-skills certify input/weather/weather_mellea \
  --model granite3.3:8b \
  --guardian-model ibm/granite3.3-guardian:8b \
  --inference-engine ollama

# Export (experimental)
mellea-skills export --target mcp input/weather/weather_mellea
```

---

## Skill Specifications

### `input/weather/spec.md` — Weather Skill (T1)

- **Archetype**: Fetch + Summarise
- **Tier**: T1 (runs out of the box after compile — no external credentials needed at runtime)
- **API**: Public `wttr.in` HTTP, no authentication required
- **Intents**: 7 query intent classes dispatched to URL templates
- **Output schema**: location, intent, URL, raw response, human summary

### `input/security-review/spec.md` — Security Review Skill (T1)

- **Archetype**: Structured Analysis
- **Tier**: T1 (pure reasoning over user-supplied code)
- **Taxonomy**: OWASP Top 10 (2021) + CWE identifiers
- **Phases**: Language detection → threat surface mapping → finding generation → risk score
- **Output schema**: findings with severity, CWE ID, OWASP category, recommendations

---

## Certification Artifacts

After `mellea-skills certify`, the following are written to `<skill>/audit/`:

| File | Content |
|------|---------|
| `policy_manifest.json` | Risks identified + governance actions (AUTOMATED/PARTIAL/MANUAL) |
| `POLICY.md` | Human-readable policy document |
| `CERTIFICATION.md` | Certification report with coverage summary |
| `audit_trail.jsonl` | Runtime Guardian verdicts (one JSON line per LLM generation) |
| `pipeline_report.json` | Full pipeline execution output |

---

## Application Control

```bash
# Start on default port 8080
./scripts/start.sh

# Start on a custom port
./scripts/start.sh 9090

# Stop gracefully
./scripts/stop.sh

# Tail logs
tail -f app.log
```

---

## Project Structure

```
mellea-skills-compiler-test/
├── app.py                       # FastAPI app + single-page dashboard UI
├── requirements.txt             # Python dependencies (FastAPI, uvicorn, pydantic)
├── .env.example                 # Credential template — copy to .env
├── .gitignore
│
├── input/
│   ├── weather/
│   │   └── spec.md              # Weather skill specification (T1)
│   └── security-review/
│       └── spec.md              # Security review skill specification (T1)
│
├── src/
│   ├── __init__.py
│   ├── skill_runner.py          # mellea-skills CLI wrappers + env forwarding
│   └── output_formatter.py     # Audit artifacts → HTML report
│
├── output/                      # Generated output documents (timestamped)
│
├── Docs/
│   ├── Architecture.md          # Architecture + Mermaid flow diagrams
│   └── Quickstart.md            # 5-step getting-started guide
│
└── scripts/
    ├── start.sh                 # Load .env, create venv, launch in detached mode
    ├── stop.sh                  # Graceful SIGTERM shutdown
    └── github-push.sh           # Git push helper
```

---

## Governance Components

The Mellea Skills Compiler integrates three IBM Research technologies:

| Component | Role | License |
|-----------|------|---------|
| **[Mellea](https://github.com/generative-computing/mellea)** | Structured generative programs with typed schemas, validation, and hooks | Apache 2.0 |
| **[Granite Guardian](https://huggingface.co/ibm-granite/granite-guardian-3.3-8b)** | Runtime risk detection integrated via Mellea's hook system | Apache 2.0 |
| **[AI Atlas Nexus](https://github.com/IBM/ai-atlas-nexus)** | Governance knowledge graph mapping use cases to risks across NIST AI RMF, EU AI Act, and CWE taxonomies | Apache 2.0 |

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| `No such file or directory: 'mellea-skills'` | Compiler not installed in venv | Run `pip install -e ~/mellea-skills-compiler` inside the project venv |
| `No such file or directory: 'claude'` | Claude Code CLI not installed | `npm install -g @anthropic-ai/claude-code` |
| `authentication_error` / `invalid x-api-key` | Wrong or expired API key | Check the key in `.env`; verify it at [console.anthropic.com](https://console.anthropic.com) |
| `Credit balance is too low` | Anthropic account has no credits | Add credits at [console.anthropic.com/settings/billing](https://console.anthropic.com/settings/billing) |
| `Invalid Claude model provided` | Model name not recognised by the API | Use a versioned name e.g. `claude-sonnet-4-5-20250929` |
| Guardian errors | Ollama model not pulled | `ollama pull ibm/granite3.3-guardian:8b` |
| Port already in use | Another process on 8080 | `./scripts/start.sh 9090` |
| `Access denied` on macOS port 5000 | AirDrop reservation | Use any port ≥ 8000 except 5000 |

---

## References

- [Mellea Skills Compiler GitHub](https://github.com/generative-computing/mellea-skills-compiler)
- [Tutorial](https://github.com/generative-computing/mellea-skills-compiler/blob/main/docs/TUTORIAL.md)
- [From Stubs to Running](https://github.com/generative-computing/mellea-skills-compiler/blob/main/docs/FROM_STUBS_TO_RUNNING.md)
- [Tech Report (PDF)](https://github.com/generative-computing/mellea-skills-compiler/blob/main/docs/Mellea_Skills_Compiler-tech_report.pdf)
- [FAQs](https://github.com/generative-computing/mellea-skills-compiler/blob/main/FAQs.md)

---

## License

This demo project is released under the **Apache License 2.0**.

```
Copyright 2026 IBM Research

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```

The upstream components used by this project — **Mellea**, **Granite Guardian**, and **AI Atlas Nexus** — are each independently licensed under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).
