:9119 = dashboard (daily chat surface, admin/2222); :8642 = gateway; Hermex→webui :8787; camofox :9377 (stealth FF, launchd, headless).
§
Web: searxng :8080 (.pth -> searxng-src; delete = silent death); empty results = engines blocked; trafilatura reinstalls post-update.
§
Model: ONE fleet-wide = deepseek/deepseek-v4.1-flash (Sept slug): main, fallbacks, aux; never switch unasked.
§
Gemini: plugin `google`→provider `gemini`; embedding quota is per PROJECT, so KEY_2 adds none; AI Pro credits need a paid key on $5-prepay billing.
§
timeout → bin/timeout (gtimeout); never wrap servers (strips TCC grant).
§
ttrpg ~/ttrpg_gm: Foundry :30000 (node@24, only profile with MCP); SSDI = profile ssdi, case ~/ssdi_case, mem :8420.
§
Cron = LAST resort: fix now, don't poll; recurring needs sign-off.
§
Autonomy gates = credentials + upstream-Nous PRs; host-local: do it, report after; irreversible: ask; failure→halt+surface.
§
Hermes STABLE; update --no-gateway-restart; PATH ~/.hermes/bin.
§
sudo passwordless; TCC blocks root; FDA: gateway python drives Safari/Mail; screencap.sh → computer_use.
§
Disk: disk-guard PANIC 5 GB→ladder, TARGET 8 GB; delete, don't shuttle. state.db free pages: VACUUM needs gateway+dashboard stopped (scripts/reclaim-state-db.sh).
§
config: `hermes config set k v`; provider switch clears base_url/api_mode.
§
Voice: TTS=edge; STT: Mac=whisper.cpp Metal (bin/hermes-voice-stt); box=faster-whisper small.en int8 (~/stt/hermes-stt-linux, stt.provider linux).
§
Conduit: hermex-push off; freezes → Diagnostics trace (skill troubleshooting-external-messaging-apps).
§
`agy` (~/.local/bin, self-updates): headless needs --yolo or tools auto-deny.
§
Retry: 3 attempts, then stop + surface; never re-spend metered quota on a known failure.
§
Code/CI: primary sources; repo-scale → opencode/agy; gh-ci-triage + ci-decide (bin); no repo comments unless necessary.
§
Preferences ≠ specs: no enforcement machinery for a preference.
§
Bot Chat: 20-step budget; overrun stops tools → workstream. A workstream turn dies when a plugin host respawns.
§
ChatGPT Mac app = Codex; bin/ask chatgpt|gemini (paid, stay signed in); ~/.cache/codex-runtimes LIVE, never delete.
§
Spend: disk-guard 900s tick reads OR balance; floor $4 push once/episode, park $2.
§
Fleet (decided 2026-12-24): two independent Hermes homes, never shared, linked by `hermes peer`; box=always-on primary, Mac=client+TTRPG/Foundry; cutover not done; sync=git hermes-infra mirror (skill hermes-peer-fleet).
§
B100 = BOSGAME B100 (N100, 15 GiB RAM, 512 GB SSD) = Hermina: Ubuntu 24.04.5 at 192.168.86.181 (mesh LAN), 2026-12-22, Windows wiped. Admin: ~/.ssh/hermes_b100_ed25519 + passwordless sudo. Hermes v1.0.8; AdGuard Home + Unbound + Tailscale. Fleet shares ONE OpenRouter key.