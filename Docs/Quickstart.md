# Quickstart

Get the Mellea Skills Compiler demo running in under 10 minutes.

---

## Prerequisites

| Requirement | Install |
|------------|---------|
| Python ≥ 3.11 | [python.org](https://www.python.org/downloads/) |
| Node.js / npm | [nodejs.org](https://nodejs.org/) |
| Ollama | [ollama.com](https://ollama.com/) |
| Anthropic API key (with credit balance) | [console.anthropic.com](https://console.anthropic.com) |

---

## Step 1 · Install Claude Code (required for Compile)

The `mellea-skills compile` command internally calls the `claude` binary. Install it globally:

```bash
npm install -g @anthropic-ai/claude-code
claude --version   # e.g. 2.1.187 (Claude Code)
```

---

## Step 2 · Install Mellea Skills Compiler

```bash
git clone https://github.com/generative-computing/mellea-skills-compiler ~/mellea-skills-compiler
```

> The project venv installs it automatically on first launch, but cloning it first means you can also use its bundled example skills.

---

## Step 3 · Configure Credentials

Create a `.env` file from the template:

```bash
cp .env.example .env
```

Open `.env` and set your Anthropic API key:

```ini
# Minimum required
ANTHROPIC_API_KEY=sk-ant-...

# Optional — LiteLLM / custom Anthropic gateway
# ANTHROPIC_BASE_URL=https://your-gateway/
# ANTHROPIC_AUTH_TOKEN=your-token

# Optional — if Ollama is not on localhost:11434
# OLLAMA_API_URL=http://localhost:11434
```

The app reads `.env` automatically at startup and forwards credentials into every subprocess — **no shell export needed**.

---

## Step 4 · Pull Ollama Models (required for Certify)

```bash
ollama pull granite3.3:8b               # Risk identification
ollama pull ibm/granite3.3-guardian:8b  # Runtime risk detection
```

---

## Step 5 · Launch

```bash
chmod +x scripts/start.sh scripts/stop.sh
./scripts/start.sh
```

Expected output:

```
📋 Loading environment from .env...
📦 Installing / updating dependencies...
🚀 Starting Mellea Skills Compiler Demo...

✅ App is running!
   PID : 12345
   URL : http://localhost:8080
   Logs: /path/to/app.log
```

Open **[http://localhost:8080](http://localhost:8080)**.

> On first run, `start.sh` creates `venv/` and installs `mellea-skills-compiler` and all dependencies automatically.

---

## Step 6 · Run the Pipeline

### 6a · Compile a Skill

1. In the sidebar, click **weather** (or **security-review**)
2. Go to tab **1 · Compile**
3. Confirm the path is pre-filled (`input/weather/spec.md`)
4. Select model `claude-sonnet-4-5-20250929` (default)
5. Click **▶ Compile**

The compiled `weather_mellea/` package appears in `input/weather/`. Takes ~1–3 minutes.

### 6b · Run a Fixture

1. Switch to tab **2 · Run**
2. Path is auto-filled after compile (`input/weather/weather_mellea`)
3. Type `rain_check` in **Fixture Name**
4. Click **▶ Run Pipeline**

### 6c · Certify

1. Switch to tab **3 · Certify**
2. Click **✔ Run Certification**

Artifacts written to `input/weather/audit/`.

### 6d · View the Report

1. Switch to tab **4 · Audit**
2. Skill name is pre-filled (`weather`)
3. Click **📊 View Report**

---

## CLI Equivalent

Every dashboard action maps to a `mellea-skills` command. Activate the venv first:

```bash
source venv/bin/activate

mellea-skills compile input/weather/spec.md --model claude-sonnet-4-5-20250929
mellea-skills run input/weather/weather_mellea --fixture rain_check
mellea-skills certify input/weather/weather_mellea \
  --model granite3.3:8b \
  --guardian-model ibm/granite3.3-guardian:8b \
  --inference-engine ollama
```

---

## Stop the App

```bash
./scripts/stop.sh
```

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `No such file or directory: 'claude'` | Run `npm install -g @anthropic-ai/claude-code` |
| `authentication_error` / `invalid x-api-key` | Update `ANTHROPIC_API_KEY` in `.env`; restart the app |
| `Credit balance is too low` | Add credits at [console.anthropic.com/settings/billing](https://console.anthropic.com/settings/billing) |
| `Invalid Claude model provided` | Use a versioned model name, e.g. `claude-sonnet-4-5-20250929` |
| `mellea-skills: command not found` | The venv was not activated; use `./scripts/start.sh` which handles this |
| Dashboard shows "Some dependencies missing" | `claude_code` check warns until `claude` CLI is installed |
| Guardian errors | `ollama pull ibm/granite3.3-guardian:8b` |
| Port 8080 in use | `./scripts/start.sh 9090` |

---

See **[README.md](../README.md)** for the full reference documentation.
