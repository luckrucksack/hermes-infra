#!/usr/bin/env python3
"""Live tool-surface footprint for one HERMES_HOME.

Run under the bootstrapped runtime:
  $PY -I -c "import os,sys; sys.path.insert(0,'<checkout>'); import hermes_bootstrap; exec(open('surface_probe.py').read())" desktop --tools

argv: platform (cli|desktop|tui|discord) [--tools]
"""
import json, os, sys, logging

ROOT = os.path.expanduser(os.environ.get("HERMES_CHECKOUT", "~/.hermes/hermes-agent"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
logging.disable(logging.WARNING)

platform = sys.argv[1] if len(sys.argv) > 1 else "cli"
show_tools = "--tools" in sys.argv

from hermes_cli.config import load_config
from agent.system_prompt import build_system_prompt_parts
from run_agent import AIAgent

cfg = load_config()
model = (cfg.get("model") or {}).get("default") or "deepseek/deepseek-v4.1-flash-1017"

if platform in ("desktop", "tui", "gui"):
    import tui_gateway.server as _srv  # rebound helpers: agent_factory alone lacks its globals
    tsets = _srv._load_enabled_toolsets(platform)
else:
    from hermes_cli.tools_config import _get_platform_tools
    tsets = sorted(_get_platform_tools(cfg, platform))

agent = AIAgent(
    model=model, api_key="inspect-only", base_url="https://openrouter.ai/api/v1",
    quiet_mode=True, save_trajectories=False, platform=platform, skip_context_files=True,
    session_id="footprint-probe", enabled_toolsets=tsets,
)
tools = agent.tools or []
blob = json.dumps(tools, sort_keys=True)
name = os.environ.get("HERMES_HOME", "default").rstrip("/").split("/")[-1]
print(f"[{name}/{platform}] tools={len(tools)} schema_chars={len(blob)} est_tok={len(blob)//4} "
      f"prompt_tok={sum(len(v)//4 for v in build_system_prompt_parts(agent).values())}")
print(f"  toolsets={tsets}")
if show_tools:
    for c, n in sorted(((len(json.dumps(t, sort_keys=True)), t["function"]["name"]) for t in tools), reverse=True):
        print(f"    {n:34s} {c:6d} chars {c//4:5d} tok")
    d = next((t["function"]["description"] for t in tools if t["function"]["name"] == "tool_search"), "")
    print(f"  tool_search desc: {len(d)} chars {len(d)//4} tok, {sum(1 for l in d.splitlines() if l.startswith('- '))} catalog entries")
