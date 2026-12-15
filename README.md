# RADKit ❤️ Claude Code

![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![cisco_radkit_llm 2.0.3](https://img.shields.io/badge/cisco__radkit__llm-2.0.3-0A66C2)
![uv](https://img.shields.io/badge/uv-package%20manager-6B57FF)
![MCP](https://img.shields.io/badge/MCP-Protocol-7A3EFF)
![Claude Code](https://img.shields.io/badge/Claude%20Code-MCP%20Client-111111)
![Cisco RADKit](https://img.shields.io/badge/Cisco-RADKit-049FD9)

Operate your network with AI assistance, without compromising control.

This repository demonstrates how `radkit-llm` enables **safe, policy-driven access** to real RADKit services from Claude Code and any MCP-compatible client. You can run the demo end to end on your own laptop and see how layered safeguards keep automation read-only, reviewable, and human-approved.

```mermaid
flowchart LR
    U[You] -->|asks| C[Claude Code]
    C -->|writes and runs Python<br/>asks you to approve| M[RADKit MCP Server<br/>on your laptop]
    M --> S[RADKit Service]
    S -->|checks your permissions| R[Routers]
```
---

## 📦 What's in this repo

| Path | What it is |
|---|---|
| [.mcp.json](.mcp.json) | Tells Claude Code where the MCP server is |
| [settings/](settings/) | One `settings.toml` per mode |
| [files/system-prompt.md](files/system-prompt.md) | Who the AI is and how it should answer |
| [files/prompt-append.md](files/prompt-append.md) | Extra tips on how to use RADKit efficiently and safely |
| [files/profile.py](files/profile.py) | The read-only filter: only `show`, `ping` and `traceroute` pass |
| [ios-xe-health-check/](ios-xe-health-check/) | The Claude Code skill used in the skills section |

**Security by default:** the server listens on `127.0.0.1` only (your laptop, not your network), requires the bearer token, and has `auto_approve = false`, so you approve every script.

---

## ⚙️ Setup

### 1. Get the code

```bash
git clone https://github.com/Cisco-RADKit/radkit-loves-claude-code
cd radkit-loves-claude-code
```

Run all commands below from this repository root, including `claude`.

### 2. Create and activate a Python environment

Create and activate a virtual environment, then install `cisco_radkit_llm` into it:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

Install `cisco_radkit_llm` using `uv` only, with the provided TOML template and Cisco's external package index. The template pins `cisco_radkit_llm==2.0.3` for compatibility.
Reference: [RADKit pip installation](https://radkit.cisco.com/docs/install/install_pip.html).

```bash
cp files/pyproject.radkit-llm.example.toml pyproject.toml
uv sync
source .venv/bin/activate
```

Then confirm that the command is available:

```bash
radkit-llm version
```

### 3. Set up `.env`

Create your local env file from the template:

```bash
cp .env.example .env
```

Edit `.env` and set these values from the Learning Lab:

- `RADKIT_USERNAME`
- `RADKIT_E2EE_TOKEN`
- `RADKIT_HOST`
- `RADKIT_PORT` (leave `8181` unless your lab says otherwise)

Load the variables from `.env`:

```bash
set -a
source .env
set +a
```

### 4. Prepare the in-repo runtime folder

Use one fixed folder inside this repository for all RADKit runtime files:

```bash
mkdir -p .state/radkit/llm
```

Next, we copy all the support files there and export the directory as an environment variable for later reference:

```bash
cp settings/full.toml .state/radkit/llm/settings.toml
cp files/system-prompt.md files/prompt-append.md files/profile.py .state/radkit/llm/
```

Now, we encode your remote user's E2EE token to base64, and add it with the rest of the variables to the `service-direct.json` file:

```bash
export RADKIT_E2EE_TOKEN_BASE64="$(printf %s "$RADKIT_E2EE_TOKEN" | base64 | tr -d '\n')"
sed "s|RADKIT_USERNAME_PLACEHOLDER|$RADKIT_USERNAME|g; s|RADKIT_E2EE_TOKEN_BASE64_PLACEHOLDER|$RADKIT_E2EE_TOKEN_BASE64|g; s|RADKIT_HOST_PLACEHOLDER|$RADKIT_HOST|g" files/service-direct.template.json > .state/radkit/llm/service-direct.json
chmod 600 .state/radkit/llm/service-direct.json
```

We get the working directory in an environment variable for later reference.

```bash
export RADKIT_DIRECTORY="$PWD/.state/radkit"
```

### 5. Start the MCP server and Claude Code

Create a bearer token, start the server in the background, and check its log:

```bash
export RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
```

```bash
export RADKIT_LLM_SIMPLE_MCP_SERVER_AUTHORIZATION_TOKEN="$RADKIT_LLM_MCP_SERVER_AUTHORIZATION_TOKEN"
```

Let's fire now the RADKit MCP server!

```bash
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
```

Afterwards, let's see if it started properly

```bash
RADKIT_MCP_PID=$!
sleep 2
tail -n 20 .state/radkit/llm/mcp-server.log
```

The log should show the server listening at `http://127.0.0.1:8080/mcp`. Start Claude Code **from this same terminal**, so it inherits the bearer token:

```bash
claude
```

Claude Code reads [.mcp.json](.mcp.json) and asks whether to use the project's `radkit` server. Say **yes**, then type:

```
/mcp
```

✅ `radkit` should show as **connected**. You're ready.

> ⚠️ Keep this terminal and its Python environment active for the demo. Claude Code and the MCP server must inherit the same bearer token. If you close the terminal, repeat steps 2–5 from the repository root and reconnect `radkit` in Claude Code.

## 1️⃣ 🔍 Full mode: ask network questions

Make sure [full.toml](/Users/alfsando/Documents/radkit-loves-claude-code/settings/full.toml) is installed as `.state/radkit/llm/settings.toml` and the `mcp-server` is running.

### How Full mode works

[full.toml](/Users/alfsando/Documents/radkit-loves-claude-code/settings/full.toml) enables the eval MCP server with all guardrails turned on:
- uses `service-direct.json` for the RADKit connection
- listens only on `127.0.0.1:8080`
- requires human approval (`auto_approve = false`)
- loads the system prompt, appended prompt, and profile

### What each control means

| Control | File | Purpose |
|---|---|---|
| System prompt | [system-prompt.md](/Users/alfsando/Documents/radkit-loves-claude-code/files/system-prompt.md) | Base behavior instructions for the AI |
| Appended prompt | [prompt-append.md](/Users/alfsando/Documents/radkit-loves-claude-code/files/prompt-append.md) | Extra RADKit-specific guidance |
| Profile | [profile.py](/Users/alfsando/Documents/radkit-loves-claude-code/files/profile.py) | Enforcement code that blocks disallowed commands |

### Why this is enforced at MCP server level

- Applies consistently to any MCP client/model, not just one agent session
- Harder to bypass with prompt tricks, because checks run server-side
- Keeps policy in one place instead of duplicating rules per agent
- Guarantees human-in-the-loop execution approval from the server path

In short: Claude can generate RADKit Python code, but execution is still gated by approval, profile enforcement, and service-side RBAC.

Paste these prompts into Claude Code one at a time:

```
Which devices are in my inventory?
```

```
Compare the software versions of all my devices. Which ones would I need to upgrade first, and why?
```

```
Give me an interface health report for the devices in the inventory: anything down, with errors, or with high utilization?
```

**What to look for:**

- Claude writes a small **Python script** and sends it to the server. Read it: it's real RADKit code
- Before it runs, an **approval form** pops up in Claude Code. Nothing reaches a device until you approve
- In prompt 2, one call runs commands on IOS XE *and* IOS XR at once

---

## 2️⃣ 🛡️ Full mode: peel off the safety layers

Here you ask for a **configuration change** and watch which layer stops it as you remove them one by one.

Use the same prompt every time:

```
Create interface Loopback100 on device c8000v-learninglabs
```

For each step below:
1) run the terminal commands for that layer;
2) relaunch `claude`;
3) run `/mcp` and reconnect `radkit`;
4) send the same prompt again.

### Minimum commands to switch layers

Step 1 - **full** mode:

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/full.toml .state/radkit/llm/settings.toml
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

Step 2 - **no-append** mode:

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/no-append.toml .state/radkit/llm/settings.toml
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

Step 3 - **bare** mode:

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/bare.toml .state/radkit/llm/settings.toml
radkit-llm mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

Expected behavior by step:

| Step | What happens | Who stopped it |
|---|---|---|
| 1 (`full`) | Claude checks the access policy and politely says no | **The prompt** (advice to the AI) |
| 2 (`no-append`) | Claude tries anyway and gets `BLOCKED by profile` | **The profile** (Python code that filters commands) |
| 3 (`bare`) | The request reaches the RADKit Service after you approve the form, and the Service refuses it | **RBAC** (permissions on the Service) |

Please run step 3 **only once**: it really does reach the shared service.

**The takeaway:**

- **Prompt** = advice. The AI usually listens, but can be talked around.
- **Profile** = code. It always blocks, whatever the AI says.
- **Approval form** = you, the human.
- **RBAC** = the service itself.

The last two can't be talked around by any prompt.

---

## 3️⃣ 🧰 Reusable skills

A skill is a saved playbook that Claude Code can run on request. This repo includes one: [ios-xe-health-check/SKILL.md](ios-xe-health-check/SKILL.md).

Exit Claude Code, then install the skill and switch back to full mode in the same terminal used for setup:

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

Relaunch `claude` from the same terminal, reconnect `radkit` with `/mcp`, then type:

```
/ios-xe-health-check
```

You get a table with version, uptime, CPU and memory per device, plus a list of problem interfaces and an OK / ATTENTION verdict.

**Notice:** the skill only tells Claude *what* to check. The safety rules still live in the MCP server, so they apply whatever skill or client you use.

---

## 4️⃣ 🚀 Simple mode

`radkit-llm` also ships a **simple** MCP server with just two plain tools: list devices, and run one command.

This is intended for smaller LLMs that cannot properly generate optimised Python code with the tool previously mentioned.

Exit Claude Code, then run these commands in the same terminal used for setup:

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
cp settings/simple.toml .state/radkit/llm/settings.toml
radkit-llm simple-mcp-server > .state/radkit/llm/mcp-server.log 2>&1 &
RADKIT_MCP_PID=$!
```

Relaunch Claude Code, then run `/mcp` → reconnect. Optionally run `/model` and pick the smallest model, to see that simple tools work even with small models.

```
Which devices are in my RADKit inventory?
```

```
Which software version is c8000v-learninglabs running?
```

```
Show me the uptime of each device in my inventory
```

**Notice:** there's **no approval form**, no profile and no prompts. The only guardrail left is RBAC on the RADKit Service. That's fine for a read-only lab, but think twice before pointing this mode at production.

Switch your model back with `/model` when you're done.

---

## 📌 Summary

**Modes** (files in [settings/](settings/)):

| Mode | Prompts | Profile | Approval form | RBAC |
|---|:---:|:---:|:---:|:---:|
| `full` | ✅ | ✅ | ✅ | ✅ |
| `no-append` | system prompt only | ✅ | ✅ | ✅ |
| `profile-only` | ❌ | ✅ | ✅ | ✅ |
| `bare` | ❌ | ❌ | ✅ | ✅ |
| `simple` | ❌ | ❌ | ❌ | ✅ |

---

## 🧹 Clean up when you're done

```bash
kill "$RADKIT_MCP_PID"
wait "$RADKIT_MCP_PID" 2>/dev/null || true
```

---

## 🔗 Learn more

- RADKit: [radkit.cisco.com](https://radkit.cisco.com)
- RADKit LLM integration docs (version 2.0.3) on radkit.cisco.com
- DevNet Learning Lab: **Getting started with the RADKit MCP Server**
- [fast-agent](https://fast-agent.ai): another MCP client you can point at the same server URL and token

---
<div align="center"><br />
    Made with ☕️ by Poncho Sandoval - <code>Developer Advocate 🥑 @ DevNet - Cisco Systems 🇵🇹</code>
</div>