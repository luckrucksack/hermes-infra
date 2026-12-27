---
name: claw-code
description: Install, configure, and run Claw Code — the autonomous-agent-built Rust Claude Code clone.
version: 1.0.0
author: Hermes Agent
---

# Claw Code

Claw Code is a Rust-based Claude Code clone (~115K lines, 12 crates) originally translated from a leaked Claude Code source map and now maintained entirely by autonomous AI agents (Gajae-Code / LazyCodex). It supports Anthropic, OpenAI-compatible, and xAI providers.

Repo: https://github.com/ultraworkers/claw-code

## Installation

```bash
# 1. Install Rust (if missing)
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
source "$HOME/.cargo/env"

# 2. Clone and build
git clone https://github.com/ultraworkers/claw-code.git
cd claw-code/rust
cargo build --workspace --release

# 3. Add to PATH
ln -sf $(pwd)/target/release/claw ~/.local/bin/claw
```

Binary: `rust/target/release/claw` (~15MB release build).

## Provider Configuration

Claw Code supports multiple providers via environment variables:

| Provider | Env Vars | Default Base URL |
|----------|----------|-----------------|
| Anthropic | `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` | `api.anthropic.com` |
| OpenAI-compat | `OPENAI_API_KEY`, `OPENAI_BASE_URL` | `api.openai.com` |
| xAI | `XAI_API_KEY`, `XAI_BASE_URL` | `api.x.ai` |
| DashScope | `DASHSCOPE_API_KEY`, `DASHSCOPE_BASE_URL` | `dashscope.aliyuncs.com` |

### Critical: Provider Prefix Routing

Model names must be in `provider/model` format (e.g., `anthropic/claude-opus-4-7`). The prefix determines transport routing AND whether it's stripped from the wire request:

| Prefix | Stripped when | Notes |
|--------|--------------|-------|
| `openai/` | **Only** when `OPENAI_BASE_URL` matches `api.openai.com` or is a local URL | **DOES NOT strip for custom gateways like DeepSeek** |
| `local/` | **Always** stripped | Use for any non-OpenAI gateway that speaks the OpenAI wire format |
| `xai/`, `grok/`, `qwen/`, `kimi/` | Always stripped | Provider-specific gateways |

**Key rule: for custom OpenAI-compatible gateways (DeepSeek, OpenRouter, local servers), use `local/` prefix.** The `local/` prefix routes through OpenAI-compatible transport and is always stripped regardless of `OPENAI_BASE_URL`.

### DeepSeek Setup

```bash
export OPENAI_BASE_URL="https://api.deepseek.com/v1"
export OPENAI_API_KEY="sk-..."
claw --model "local/deepseek-v4-pro"
```

Valid DeepSeek models: `deepseek-v4-pro`, `deepseek-v4-flash`.

### OpenRouter Setup

```bash
export OPENAI_BASE_URL="https://openrouter.ai/api/v1"
export OPENAI_API_KEY="sk-or-..."
claw --model "local/anthropic/claude-sonnet-4"
```

## Permissions Config

Config file: `~/.claw.json`

### Permission Modes (Base Level)

| Mode | Allows | Use When |
|------|--------|----------|
| `read-only` | read_file, glob_search, grep_search, web_fetch | Auditing, code review |
| `workspace-write` | Above + write_file, edit_file (workspace only) | Daily coding work |
| `danger-full-access` | Everything including bash | Debugging, system work |

CLI flags: `--dangerously-skip-permissions` (skip all prompts), `--permission-mode MODE`, `--allow-broad-cwd`.

### Fine-Grained Permission Rules

Beyond the base mode, claw supports per-tool allow/deny/ask rules with input matching. Evaluation order:

1. **`deniedTools`** → unconditional kill (e.g., `"bash"` — no shell, ever)
2. **`deny` rules** → pattern-based blocks (e.g., `"write_file(path: /etc/*)"`)
3. **`ask` rules** → interactive prompts (e.g., `"web_fetch"` — prompt before network)
4. **Allow rules + mode check** → fall through to baseline if no rule triggered

Rule syntax supports tool-input matching:
```
"bash"                              → all bash calls
"bash(command: sudo:*)"             → only sudo commands
"write_file(path: ~/.ssh/*)"        → writes to specific paths
```

### Recommended Balanced Config

```json
{
  "model": "local/deepseek-v4-pro",
  "permissionMode": "workspace-write",
  "dangerouslySkipPermissions": false,
  "permissions": {
    "deniedTools": ["bash"],
    "deny": [
      "write_file(path: /etc/*)",
      "write_file(path: ~/.ssh/*)",
      "write_file(path: ~/.aws/*)"
    ],
    "ask": ["web_fetch", "web_search"],
    "allow": []
  }
}
```

Runtime switching: `/permissions read-only` to lock down mid-session, `/permissions danger-full-access` to temporarily open up.

## Pitfalls

- **`openai/` prefix not stripped for custom gateways**: The `wire_model_for_base_url` function in `openai_compat.rs:1055-1063` only strips `openai/` when the base URL matches OpenAI's default (`api.openai.com`) or is a local URL. For DeepSeek, OpenRouter, or other gateways, the raw `openai/model` string is sent to the API — causing 400 errors. Use `local/` instead.
- **Model syntax validation**: Claw validates models strictly — must be `provider/model` format. Exceptions: bare `claude-*` or `gpt-*` models, or models with `:` or `.` when `OPENAI_BASE_URL` is set.
- **`claw login` removed**: Use `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` instead.
- **Broad CWD rejection**: Claw refuses to run from `~` or `/`. Use `--allow-broad-cwd` or run from a project directory.
- **Build takes ~2 minutes** on first compile (115K lines of Rust across 12 crates).
