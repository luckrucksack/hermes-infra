Hermex→webui :8787 (launchd ai.hermes.webui); daily chat :9119 (Webapp).
§
Browser: camofox (stealth FF :9377, launchd), headless default; health-check first.
§
Output: no tables; TLDR first, TEACHABLE MOMENT last; rank picks, never a menu; rewrites: ai-writing-tells.
§
Web: searxng :8080 (.pth → ~/.hermes/searxng-src; delete → silent death); ddgs fallback; trafilatura reinstalls into installs/*/environments/*/venv after an update; launchd 78 + empty logs = bad path.
§
Model chain + router :8430: see ARCHITECTURE.md (generated live). 1017 out of every config. Routing lessons live in skill hermes-model-routing.
§
Gemini: provider `gemini` (bundled google plugin) takes an API key; free-tier keys refused (20 req/day/model). AI Pro grants $10/mo Gemini API credits, claimed in AI Studio ($5 Prepay deposit). Out of chat+aux chains since 2026-12-14.
§
timeout → ~/.hermes/bin/timeout (gtimeout); never wrap servers; wrapping strips TCC grant.
§
ttrpg ~/ttrpg_gm: Foundry :30000 (node@24, setup.sh build); MCP only in ttrpg.
§
SSDI = profile ssdi (advocate SOUL+skill); case ~/ssdi_case; mem :8420.
§
Cron = LAST resort: fix now, don't poll; recurring needs sign-off.
§
Autonomy: gates = credentials + upstream-Nous PRs; host-local: do it, report after; irreversible/cross-system: ask; failure→halt+surface.
§
Hermes STABLE; update --no-gateway-restart; PATH ~/.hermes/bin.
§
sudo passwordless; TCC blocks root; FDA: gateway python drives Safari/Mail, /usr/bin/python3 blocked; screencap.sh blocked → computer_use.
§
Disk: delete dead weight, don't shuttle; iCloud ok for reused.
§
~/.hermes/config.yaml: patch/write_file refuse → `hermes config set k v`; provider switch clears base_url/api_mode.
§
CI: gh-ci-triage + ci-decide (~/.hermes/bin); model = evidence, action in code.
§
Voice: TTS=edge free; STT=faster-whisper medium + domain prompt, 600s idle unload. HF cache: du -shL (du on models-- lies).
§
Conduit: hermex-push off (double-notified); Conduit collapses per chat.
§
`agy` (~/.local/bin, self-updates): headless ok (-p --output-format json); `agy models` = entitlement test; `agy usage` = buckets.
§
Retry rule: 3 genuine attempts on one mechanism, then stop, state proof, change assumption or surface wall; never re-spend metered quota on a known failure.
§
Draft rule: nothing the user types may ever vanish, any surface, any length of absence; procedure in skill hermes-chat-draft-durability.
