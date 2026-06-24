# Architecture

## Mellea Skills Compiler — End-to-End Demo

This document describes the system architecture of the demo application built on top of the [Mellea Skills Compiler](https://github.com/generative-computing/mellea-skills-compiler).

---

## High-Level Architecture

```mermaid
graph TB
    subgraph User["👤 User"]
        Browser["Web Browser\n(Dashboard UI)"]
    end

    subgraph App["🖥️ Demo Application (FastAPI · port 8080)"]
        API["REST API\napp.py"]
        Runner["Skill Runner\nsrc/skill_runner.py"]
        Formatter["Output Formatter\nsrc/output_formatter.py"]
        DotEnv[".env\n(credentials)"]
    end

    subgraph Inputs["📂 Input"]
        SpecWeather["input/weather/spec.md"]
        SpecSecurity["input/security-review/spec.md"]
    end

    subgraph MelleaCompiler["⚙️ Mellea Skills Compiler (CLI · project venv)"]
        Compile["mellea-skills compile"]
        Run["mellea-skills run"]
        Certify["mellea-skills certify"]
        Export["mellea-skills export"]
    end

    subgraph ClaudeCLI["🤖 Claude Code CLI (npm global)"]
        ClaudeBin["claude binary\n/opt/homebrew/bin/claude"]
    end

    subgraph LLMs["🤖 AI Models (via Ollama)"]
        Granite["granite3.3:8b\n(Risk Identification)"]
        Guardian["ibm/granite3.3-guardian:8b\n(Runtime Risk Detection)"]
    end

    subgraph Anthropic["☁️ Anthropic API"]
        ClaudeAPI["Claude claude-sonnet-4-5-20250929\n(Spec decomposition)"]
    end

    subgraph Governance["🏛️ Governance Components"]
        AIAtlas["AI Atlas Nexus\n(Risk Knowledge Graph)"]
        GuardianHook["Granite Guardian\n(Runtime Monitoring)"]
        NIST["NIST AI RMF\n(Compliance Framework)"]
    end

    subgraph Outputs["📄 Output Artifacts"]
        Compiled["*_mellea/\n(Compiled Pipeline Package)"]
        Audit["audit/\n(Certification Artifacts)"]
        PolicyManifest["policy_manifest.json"]
        CertReport["CERTIFICATION.md"]
        AuditTrail["audit_trail.jsonl"]
    end

    Browser -->|HTTP REST| API
    API --> Runner
    API --> Formatter
    DotEnv -->|env vars forwarded| Runner
    Runner -->|subprocess + env| Compile
    Runner -->|subprocess + env| Run
    Runner -->|subprocess + env| Certify
    Inputs -->|spec.md| Compile
    Compile -->|spawns| ClaudeBin
    ClaudeBin -->|ANTHROPIC_API_KEY| ClaudeAPI
    ClaudeAPI -->|Pydantic schemas + pipeline code| Compile
    Compile --> Compiled
    Run --> Compiled
    Certify --> Compiled
    Certify -->|Risk ID| AIAtlas
    AIAtlas --> Granite
    Certify -->|Runtime hooks| GuardianHook
    GuardianHook --> Guardian
    Certify --> NIST
    Certify --> Audit
    Audit --> PolicyManifest
    Audit --> CertReport
    Audit --> AuditTrail
    Formatter -->|HTML report| Browser
```

---

## Pipeline Workflow

```mermaid
flowchart LR
    A([🗒️ spec.md\nNatural-language\nskill specification]) --> B

    subgraph B["Step 1 · COMPILE"]
        B1["mellea-skills compile\n--model claude-sonnet-4-5-20250929"]
        B2["↳ spawns claude CLI\n(npm global binary)"]
        B3["↳ calls Anthropic API\nwith ANTHROPIC_API_KEY"]
        B1 --> B2 --> B3
    end

    B --> C([📦 *_mellea/\nTyped Mellea pipeline\nPydantic schemas\n@generative slots\nFixtures + validators])

    C --> D

    subgraph D["Step 2 · RUN"]
        D1["mellea-skills run\n--fixture &lt;name&gt;"]
        D2["Optional: --enforce\n(block on Guardian risk)"]
    end

    D --> E([📊 Pipeline output\nStructured JSON response\nAudit trail entries])

    C --> F

    subgraph F["Step 3 · CERTIFY"]
        F1["AI Atlas Nexus\nRisk identification\n(granite3.3:8b via Ollama)"]
        F2["policy_manifest.json\n(risks + governance actions)"]
        F3["Guardian hooks\n(ibm/granite3.3-guardian:8b)"]
        F4["Fixture execution\n+ audit trail"]
        F5["Compliance classification\nAUTOMATED / PARTIAL / MANUAL"]
        F1 --> F2 --> F3 --> F4 --> F5
    end

    F --> G([📄 audit/\npolicy_manifest.json\nPOLICY.md\nCERTIFICATION.md\naudit_trail.jsonl\npipeline_report.json])

    G --> H["Step 4 · EXPORT\n(experimental)"]
    H --> I([🚀 Deploy target\nMCP / LangGraph\nClaude Code])
```

---

## Component Descriptions

| Component | Role | Technology |
|---|---|---|
| `app.py` | FastAPI REST API + single-page dashboard UI | Python / FastAPI |
| `src/skill_runner.py` | Wraps `mellea-skills` CLI; resolves binary from venv; loads `.env`; forwards credentials + PATH to every subprocess | Python |
| `src/output_formatter.py` | Converts `audit/` artifacts to rendered HTML reports | Python |
| `.env` | Credential store — `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`, `OLLAMA_API_URL` | dotenv |
| `input/*/spec.md` | Natural-language skill specifications | Markdown |
| `mellea-skills compile` | Compiles spec.md → `*_mellea/` package by calling the `claude` CLI | Python CLI (project venv) |
| `claude` CLI | Claude Code binary; spawned by `mellea-skills compile`; sends LLM requests to Anthropic API | npm global (`@anthropic-ai/claude-code`) |
| `mellea-skills run` | Executes compiled pipeline against fixtures | Python CLI |
| `mellea-skills certify` | End-to-end governance: risks → hooks → report | Python CLI |
| `AI Atlas Nexus` | Governance knowledge graph, risk taxonomy | IBM Research |
| `Granite Guardian` | Runtime LLM risk detection via Ollama | IBM Granite |
| `NIST AI RMF` | Compliance framework for AI systems | US NIST |
| `Ollama` | Local LLM inference (granite3.3:8b + guardian:8b) | Open-source |

---

## Credential & PATH Flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Dashboard UI
    participant API as FastAPI App
    participant Runner as skill_runner.py
    participant DotEnv as .env file
    participant CLI as mellea-skills (venv)
    participant Claude as claude CLI (npm)
    participant Anthropic as Anthropic API
    participant Ollama as Ollama (local)
    participant FS as File System

    User->>UI: Select skill + click Compile
    UI->>API: POST /api/compile {skill_path, model}
    API->>Runner: compile_skill(path, model)
    Runner->>DotEnv: _load_dotenv()
    DotEnv-->>Runner: {ANTHROPIC_API_KEY, ...}
    Runner->>Runner: _build_env()\n(merge env + .env + venv/bin + /opt/homebrew/bin on PATH)
    Runner->>CLI: subprocess.run([mellea-skills, compile, ...], env=enriched_env)
    CLI->>Claude: spawn claude binary (found via enriched PATH)
    Claude->>Anthropic: POST /v1/messages\n(x-api-key from ANTHROPIC_API_KEY)
    Anthropic-->>Claude: Pydantic schemas + pipeline code
    Claude-->>CLI: JSON emission files
    CLI->>FS: Write *_mellea/ package
    CLI-->>Runner: stdout / returncode 0
    Runner-->>API: {success: true, output: ...}
    API-->>UI: JSON response
    UI->>User: Compile output + "Compiled Packages" updated

    User->>UI: Click Certify
    UI->>API: POST /api/certify
    API->>Runner: certify_skill(compiled_dir, ...)
    Runner->>CLI: subprocess.run([mellea-skills, certify, ...], env=enriched_env)
    CLI->>Ollama: Risk identification (granite3.3:8b)
    Ollama-->>CLI: PolicyManifest
    CLI->>Ollama: Guardian hooks (ibm/granite3.3-guardian:8b)
    Ollama-->>CLI: Risk verdicts
    CLI->>FS: Write audit/ artifacts
    CLI-->>Runner: returncode 0
    Runner->>FS: _read_audit_dir(audit/)
    Runner-->>API: {success: true, audit_artifacts: {...}}
    API-->>UI: JSON response
    UI->>User: Certification report
```

---

## Directory Structure

```markdown
mellea-skills-compiler-test/
├── app.py                       # FastAPI application (entrypoint)
├── requirements.txt             # Python dependencies (FastAPI, uvicorn, pydantic)
├── .env.example                 # Credential template — copy to .env
├── .gitignore                   # Excludes .env, _*/, .playwright-mcp/, venv/
│
├── input/                       # Skill specifications (input — processed recursively)
│   ├── weather/
│   │   └── spec.md              # Weather skill specification (T1)
│   └── security-review/
│       └── spec.md              # Security review skill specification (T1)
│
├── src/                         # Application source modules
│   ├── __init__.py
│   ├── skill_runner.py          # mellea-skills CLI wrapper + env forwarding
│   └── output_formatter.py     # Artifact → HTML report formatter
│
├── output/                      # Timestamped result documents
│
├── Docs/                        # Project documentation
│   ├── Architecture.md          # This file — system + data-flow diagrams
│   └── Quickstart.md            # Step-by-step getting-started guide
│
├── scripts/
│   ├── start.sh                 # Load .env → create venv → launch uvicorn detached
│   ├── stop.sh                  # Graceful SIGTERM shutdown
│   └── github-push.sh           # Git push helper
│
└── README.md                    # Full reference documentation
```
