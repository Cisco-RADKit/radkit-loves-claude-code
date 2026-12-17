# AGENTS.md

Interactive setup guide for AI agents working in this repository.

When a user opens this repo and asks you to "set it up", "get started", or "run the demo", follow this document **in order**: explain the repo, run the questionnaire, let the user pick a mode, then deploy the `radkit-llm` MCP server in that mode.

Rules for the agent:

- Run everything from the repository root.
- Ask questions with the `AskUserQuestion` tool when available (use free-text "Other" answers for values); otherwise ask in plain chat. Ask one phase at a time and wait for answers.
- Never print, log, or commit the user's token. Never put credentials in command lines that are echoed back more than necessary, and never write them anywhere outside `.env` and `.state/` (both git-ignored).
- Stop and report on any failed step instead of improvising around it.
- Only kill processes you started (by PID).

---

## Phase 1 - Explain the repo to the user

Start by telling the user, in your own words and briefly:

**What this repo is.** A demo of how `radkit-llm` (Cisco RADKit's LLM/MCP bridge) lets Claude Code operate real network devices through a RADKit Service **safely**. Claude Code talks MCP to a server running on the user's laptop; that server talks to the RADKit Service, which talks to the devices.

```
You -> Claude Code -> radkit-llm MCP server (127.0.0.1:8080) -> RADKit Service -> Devices
```

**Layered safety model** (each layer can be switched on or off by choosing a mode):

| Layer | What it does |
|---|---|
| Prompts (`files/system-prompt.md`, `files/prompt-append.md`) | Advise the model to stay read-only and how to use RADKit efficiently |
| Profile (`files/profile.py`) | Deterministic filter: only `show`, `ping`, `traceroute` pass |
| Approval forms | The human approves each script before it runs (`auto_approve = false`) |
| RADKit Service RBAC | Server-side permissions of the RADKit user; always applies |

**Repo map:**

| Path | What it is |
|---|---|
| `.mcp.json` | Tells Claude Code where the MCP server is |
| `settings/` | One `settings.toml` per mode |
| `files/` | Prompts, profile, `pyproject` template, service connection template |
| `ios-xe-health-check/` | Example Claude Code skill (optional, see "Optional: health-check skill") |
| `.env.example` | Template for the RADKit connection values |

Then check the prerequisites below before asking anything.

### Preconditions (verify, don't assume)

Run these checks and report any that fail:

```bash
python3.13 --version
uv --version
claude --version
```

- macOS, Linux, or WSL shell
- Python 3.13 available as `python3.13`
- `uv` installed
- `claude` CLI installed and authenticated
- Network reachability to the RADKit Service (for the DevNet Learning Lab: an active DevNet VPN)

---

## Phase 2 - Questionnaire: RADKit service details

Before asking, check whether `.env` already exists and has values. If it does, show which keys are set (**never the token value**) and ask whether to reuse or replace them.

Ask the user for each value below. For each one, **explain what it is and where to get it** using the text given here.

### `RADKIT_HOST`

- **What it is:** hostname or IP address of the RADKit Service the MCP server will connect to directly (RADKit "direct" connection, over the RPC port).
- **Where to get it:**
  - DevNet Learning Lab: shown in the lab's credentials/connection panel.
  - Your own RADKit Service: the address of the machine running the Service (the host where the RADKit Service is installed and reachable from this laptop).

### `RADKIT_USERNAME`

- **What it is:** the *remote user* that this MCP server authenticates as against the RADKit Service. This user's permissions (RBAC) are the final guardrail on what can be done to devices.
- **Where to get it:**
  - DevNet Learning Lab: shown in the lab's credentials panel.
  - Your own RADKit Service: the Service admin creates remote users in the Service web UI (**Remote Users**) and can restrict which devices and commands each one may access.

### `RADKIT_E2EE_TOKEN`

- **What it is:** the end-to-end-encryption (E2EE) token/password of that remote user. It is a secret: it is stored only in the git-ignored `.env` and `.state/` files, base64-encoded in the generated connection file.
- **Where to get it:**
  - DevNet Learning Lab: shown in the lab's credentials panel.
  - Your own RADKit Service: set on the remote user in the Service web UI (**Remote Users**), or provided by the Service admin.
- **Handling:** offer the user two options: (a) paste it in chat, or (b) edit `.env` themselves and tell you when done (preferred, keeps it out of the conversation). Never repeat it back.

### `RADKIT_PORT`

- **What it is:** the RPC port the RADKit Service listens on for direct connections.
- **Default:** `8181`. Only change it if the lab or the Service admin says otherwise.

### Write and validate the configuration

1. Create `.env` from `.env.example` if missing, then write the four values:

   ```
   RADKIT_USERNAME=...
   RADKIT_E2EE_TOKEN=...
   RADKIT_HOST=...
   RADKIT_PORT=8181
   ```

2. Confirm back to the user (token masked): `Host: ...  User: ...  Port: ...  Token: ********`.
3. Quick reachability check (does not use the token):

   ```bash
   set -a; source .env; set +a
   nc -z -w 5 "$RADKIT_HOST" "${RADKIT_PORT:-8181}" && echo reachable || echo unreachable
   ```

   If unreachable, tell the user (VPN not connected? wrong host/port? firewall?) and let them fix it before continuing.

---

## Phase 3 - Choose a mode

Present the three modes, explain each, and ask the user to pick one. Recommend **Full with prompts** for a first run.

| # | Mode | Settings file | Server command | What it is |
|---|---|---|---|---|
| 1 | **Full, with prompts** | `settings/full.toml` | `radkit-llm mcp-server` | All layers on: system prompt + appended prompt + read-only profile + approval form for every script + RBAC. The model is told the rules and also blocked if it breaks them. Best for safe, guided operation and the baseline demo. |
| 2 | **Full, no prompts** | `settings/profile-only.toml` | `radkit-llm mcp-server` | Same MCP server with the read-only profile and approval forms, but **no prompts**. The model gets no advice, so it may try a forbidden action and hit `BLOCKED by profile`: enforcement is deterministic, not advisory. Useful to see what the guardrails do on their own. |
| 3 | **Simple** | `settings/simple.toml` | `radkit-llm simple-mcp-server` | Two plain tools, **no approval forms, no profile, no prompts**. RADKit Service RBAC is the only guardrail. Fastest and simplest; use it only with a remote user whose permissions are already restricted. |

Extra variants (offer only if the user asks for them):

- `settings/no-append.toml`: full minus the appended tool prompt (profile and approvals stay).
- `settings/bare.toml`: nothing but approval forms and RBAC (no prompts, no profile).

Mode 2 is `profile-only.toml` (profile enforcement kept, prompts removed). If the user wants it *even barer*, point them to `bare.toml`.

Note the chosen settings file and server command; the next phase uses them as `$SETTINGS_FILE` and `$SERVER_CMD`.

---

## Phase 4 - Deploy `radkit-llm` in the chosen mode

Run each block from the repository root. Shell state does not persist between tool calls, so combine steps that depend on each other (environment variables, `source`) in the same command, or re-source `.venv` and `.env` each time.

### 1) Python environment and dependencies

Skip any step whose result already exists (`.venv/`, `pyproject.toml`) unless it is broken.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
cp files/pyproject.radkit-llm.example.toml pyproject.toml
uv sync
source .venv/bin/activate
radkit-llm version
```

### 2) Runtime folder with the chosen mode

Replace `<SETTINGS_FILE>` with the file from Phase 3.

```bash
mkdir -p .state/radkit/llm
cp <SETTINGS_FILE> .state/radkit/llm/settings.toml
cp files/system-prompt.md files/prompt-append.md files/profile.py .state/radkit/llm/
```

(The prompt/profile files are copied in every mode; settings that do not reference them simply ignore them.)

### 3) Generate the service connection file

This reads the values from `.env`, base64-encodes the token, fills the template, and applies the chosen port (the template defaults to `8181`).

```bash
set -a; source .env; set +a
RADKIT_E2EE_TOKEN_BASE64="$(printf %s "$RADKIT_E2EE_TOKEN" | base64 | tr -d '\n')"
sed "s|RADKIT_USERNAME_PLACEHOLDER|$RADKIT_USERNAME|g; s|RADKIT_E2EE_TOKEN_BASE64_PLACEHOLDER|$RADKIT_E2EE_TOKEN_BASE64|g; s|RADKIT_HOST_PLACEHOLDER|$RADKIT_HOST|g; s|\"rpc_port\": 8181|\"rpc_port\": ${RADKIT_PORT:-8181}|" files/service-direct.template.json > .state/radkit/llm/service-direct.json
chmod 600 .state/radkit/llm/service-direct.json
```

### 4) Bearer token, port check, and start the server

If port 8080 is busy, see Troubleshooting before continuing.

```bash
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

Generate the bearer token and store it in a `600` file so the user can reuse it when launching Claude Code:

```bash
umask 077
python3 -c 'import secrets; print(secrets.token_urlsafe(32))' > .state/radkit/llm/mcp-token
```

Start the server in the background (use `run_in_background` if available, so you can track it), with `<SERVER_CMD>` from Phase 3 and the working directory exported:

```bash
source .venv/bin/activate
export RADKIT_DIRECTORY="$PWD/.state/radkit"
export RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN="$(cat .state/radkit/llm/mcp-token)"
export RADKIT_LLM_SIMPLE_MCP_SERVER_AUTHORIZATION_TOKEN="$RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN"
nohup <SERVER_CMD> > .state/radkit/llm/mcp-server.log 2>&1 &
echo $! > .state/radkit/llm/mcp-server.pid
sleep 3
tail -n 20 .state/radkit/llm/mcp-server.log
```

Expected: the log shows the server listening on `http://127.0.0.1:8080/mcp`. If not, read the log, diagnose with Troubleshooting, and report to the user.

### 5) Connect Claude Code

The `.mcp.json` entry reads `RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN` from the environment of the process that launched `claude`. A Claude Code session that is **already running** does not have it, so the user must start a new one. Tell the user (and print the exact commands, without showing the token itself):

```bash
cd <repo root>
export RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN="$(cat .state/radkit/llm/mcp-token)"
claude
```

Then, in Claude Code:

1. Accept the project MCP server `radkit`
2. Run `/mcp`
3. Confirm `radkit` is connected (reconnect if needed)

### 6) Suggest a first prompt for the chosen mode

| Mode | Try this |
|---|---|
| Full, with prompts | `Which devices are in my inventory?` then `Compare the software versions of all my devices. Which ones would I need to upgrade first, and why?` then `Give me an interface health report for the devices in the inventory: anything down, with errors, or with high utilization?` |
| Full, no prompts | `Create interface Loopback100 on device c8000v-learninglabs` (expect `BLOCKED by profile`) |
| Simple | `Which devices are in my RADKit inventory?`, `Which software version is c8000v-learninglabs running?`, `Show me the uptime of each device in my inventory` |

(Device names above are from the DevNet Learning Lab; adapt them to the user's inventory.)

---

## Switching mode later

Offer this when the user wants to compare modes. Repeat Phase 3, then:

```bash
kill "$(cat .state/radkit/llm/mcp-server.pid)"
cp <SETTINGS_FILE> .state/radkit/llm/settings.toml
```

Restart the server exactly as in Phase 4 step 4 with the new `<SERVER_CMD>` (the same token file is reused), relaunch `claude` from a shell that exports the token, run `/mcp`, and reconnect `radkit`.

## Optional: health-check skill

Offer after the server is running in mode 1 or 2:

```bash
mkdir -p .claude/skills
cp -r ios-xe-health-check .claude/skills/
```

Relaunch `claude`, reconnect `/mcp`, and run `/ios-xe-health-check`. (`.claude/skills/` is git-ignored.)

---

## Troubleshooting

### Server fails with `RuntimeError: Attempted to exit a cancel scope...`

Rebuild the venv from the template:

```bash
rm -rf .venv
python3.13 -m venv .venv
source .venv/bin/activate
cp files/pyproject.radkit-llm.example.toml pyproject.toml
uv sync
```

### Port 8080 busy

```bash
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

If the process is not one you started, show it to the user and ask before killing. Kill by PID only:

```bash
kill <PID>
```

### `radkit` not connecting in `/mcp`

- Claude Code was launched without `RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN`, or with a different token than the server: relaunch it using step 5.
- Server not running: check the PID file and log.

### Cannot connect to the RADKit Service

Re-check `RADKIT_HOST`, `RADKIT_PORT`, `RADKIT_USERNAME`, the token, and VPN access. Regenerate `service-direct.json` (Phase 4 step 3) after fixing `.env`, then restart the server.

### Check logs

```bash
tail -n 50 .state/radkit/llm/mcp-server.log
```

## Shutdown

```bash
kill "$(cat .state/radkit/llm/mcp-server.pid)"
rm -f .state/radkit/llm/mcp-server.pid
```
