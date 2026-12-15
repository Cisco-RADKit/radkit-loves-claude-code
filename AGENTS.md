# AGENTS.md

Agent runbook for this repository.

Use this file when an AI agent needs to set up or run the RADKit MCP demo end to end.

## Scope and intent

- Repository: `Cisco-RADKit/radkit-loves-claude-code`
- Goal: run `radkit-llm` with RADKit MCP in controlled modes
- Safety model: prompt guidance + profile enforcement + human approval + service-side RBAC
- Run everything from repository root

## Preconditions

1. macOS, Linux, or WSL shell
2. Python 3.13 available as `python3.13`
3. `uv` installed
4. `claude` CLI installed and authenticated
5. Active DevNet Learning Lab VPN
6. Learning Lab credentials:
   - `RADKIT_USERNAME`
   - `RADKIT_E2EE_TOKEN`
   - `RADKIT_HOST`
   - optional `RADKIT_PORT` (default `8181`)

## Setup

### 1) Create and activate Python environment

```bash
python3.13 -m venv .venv
```

```bash
source .venv/bin/activate
```

### 2) Install dependencies with uv (pinned template)

```bash
cp files/pyproject.radkit-llm.example.toml pyproject.toml
```

```bash
uv sync
```

```bash
source .venv/bin/activate
```

```bash
radkit-llm version
```

### 3) Create and load `.env`

```bash
cp .env.example .env
```

Populate `.env` with:

- `RADKIT_USERNAME=...`
- `RADKIT_E2EE_TOKEN=...`
- `RADKIT_HOST=...`
- `RADKIT_PORT=8181`

Then load:

```bash
set -a
```

```bash
source .env
```

```bash
set +a
```

### 4) Prepare in-repo runtime files

```bash
mkdir -p .state/radkit/llm
```

```bash
cp settings/full.toml .state/radkit/llm/settings.toml
```

```bash
cp files/system-prompt.md files/prompt-append.md files/profile.py .state/radkit/llm/
```

```bash
export RADKIT_E2EE_TOKEN_BASE64="$(printf %s "$RADKIT_E2EE_TOKEN" | base64 | tr -d '\n')"
```

```bash
sed "s|RADKIT_USERNAME_PLACEHOLDER|$RADKIT_USERNAME|g; s|RADKIT_E2EE_TOKEN_BASE64_PLACEHOLDER|$RADKIT_E2EE_TOKEN_BASE64|g; s|RADKIT_HOST_PLACEHOLDER|$RADKIT_HOST|g" files/service-direct.template.json > .state/radkit/llm/service-direct.json
```

```bash
chmod 600 .state/radkit/llm/service-direct.json
```

```bash
export RADKIT_DIRECTORY="$PWD/.state/radkit"
```

### 5) Start MCP server

```bash
export RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
```

```bash
export RADKIT_LLM_SIMPLE_MCP_SERVER_AUTHORIZATION_TOKEN="$RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN"
```

```bash
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
```

```bash
RADKIT_MCP_PID=$!
```

```bash
sleep 2
```

```bash
tail -n 20 .state/radkit/llm/mcp-server.log
```

Expected: server listening on `http://127.0.0.1:8080/mcp`.

### 6) Start Claude Code from same shell

```bash
claude
```

In Claude Code:

1. Accept project MCP server (`radkit`)
2. Run `/mcp`
3. Confirm `radkit` is connected

## Full mode behavior

`settings/full.toml` enables:

- `service-direct.json` connection
- localhost bind (`127.0.0.1:8080`)
- `auto_approve = false`
- prompt files and profile enforcement

Files:

- `files/system-prompt.md`
- `files/prompt-append.md`
- `files/profile.py`

## Full mode prompts

Use these prompts as the baseline flow:

```
Which devices are in my inventory?
```

```
Compare the software versions of all my devices. Which ones would I need to upgrade first, and why?
```

```
Give me an interface health report for the devices in the inventory: anything down, with errors, or with high utilization?
```

## Layer switch test (full -> no-append -> bare)

Common loop after each switch:

1. relaunch `claude`
2. `/mcp`
3. reconnect `radkit`
4. run prompt:

```
Create interface Loopback100 on device c8000v-learninglabs
```

### Step 1: full

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/full.toml .state/radkit/llm/settings.toml
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

### Step 2: no-append

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/no-append.toml .state/radkit/llm/settings.toml
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

### Step 3: bare

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/bare.toml .state/radkit/llm/settings.toml
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

## Reusable skill flow

```bash
mkdir -p .claude/skills
```

```bash
cp -r ios-xe-health-check .claude/skills/
```

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/full.toml .state/radkit/llm/settings.toml
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

Then relaunch `claude`, reconnect `/mcp`, and run:

```
/ios-xe-health-check
```

## Simple mode flow

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/simple.toml .state/radkit/llm/settings.toml
radkit-llm simple-mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

Then relaunch `claude`, reconnect `/mcp`, and use:

```
Which devices are in my RADKit inventory?
```

```
Which software version is c8000v-learninglabs running?
```

```
Show me the uptime of each device in my inventory
```

## Troubleshooting

### Server fails with `RuntimeError: Attempted to exit a cancel scope...`

Rebuild venv from template:

```bash
rm -rf .venv
```

```bash
python3.13 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
cp files/pyproject.radkit-llm.example.toml pyproject.toml
```

```bash
uv sync
```

### Port busy

```bash
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

Kill by PID only:

```bash
kill <PID>
```

### Check logs

```bash
tail -n 50 .state/radkit/llm/mcp-server.log
```

## Shutdown

```bash
kill "$RADKIT_MCP_PID"
```

```bash
wait "$RADKIT_MCP_PID" 2>/dev/null || true
```
