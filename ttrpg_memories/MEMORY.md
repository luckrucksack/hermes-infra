TTRPG setup: dossiers = GM-only Foundry journals (authored in campaigns/*/npcs/, pushed by bot/npc-dossiers/push-dossiers.py); GM voices NPCs inline. ~/ttrpg_gm: commit+push always allowed, never ask.
§
Foundry bridge (ttrpg): vendored PATCHED build — ~/ttrpg_gm/bridge/vendor/setup.sh regenerates it (pin inside; re-run on version bump). Gives full journal page reads (FOUNDRY_JOURNAL_TEXT_LIMIT=20000) + delete_journal_entry (stock truncates at 500, no delete).
§
AI GM core: ~/ttrpg_gm/bot/skills/ttrpg-ai-gm.md — identity, doctrine index, feedback ledger. GMing feedback folds into the owning doctrine file + ledger, same pass; sessions read core before narrating.
§
Foundry PC sheet reads (deltagreen): skills in actor.system.skills; bonds/gear/motivations = embedded docs at Data/worlds/deltagreen/data/actors under `!actors.items!<actorId>.<itemId>` (world items collection empty; get_actor_details omits both). Read by copying actors DB dir + Foundry's classic-level. create_actor_item needs source:{type:"inline",item:{...}}. Module text: Data/modules/delta-green-convergence/packs/delta-green-convergence. PC mirror: campaigns/delta-green-convergence/musky-jouse.json, kept current in play; Foundry authoritative.
§
Convergence: ~/ttrpg_gm/campaigns/delta-green-convergence/ (sheet mirror, gm-notes, offscreen-ledger advanced at scene breaks). Offscreen engine v1: ~/ttrpg_gm/worldengine (`python3 -m worldengine`), doctrine ttrpg-campaign-tools.md, skill ttrpg-world-engine. 'Make it so' = full build green light.
§
MarkItDown 0.1.10 = persistent uv tool (~/.local/bin/markitdown, [pdf]) + `pdf2md` wrapper; skill markitdown-automation encodes convert-vs-read rules. OCR is local and free: pdf-ocr (PyMuPDF + Apple Vision) and vision-ocr (single image), built at ~/.local/share/ocr.
§
Skool: Greywing Academy (skool.com/greywing), TTRPG DM group (Michael Van Haney). Login (coonism@gmail.com) in browser vault; sessions drop it — refill via browser_vault action=fill first.
§
Model stance (2026-12-14): DeepSeek via OpenRouter standing; he rejected a glm-5.3 session pin.
§
Fleet structure (2026-12-15): profiles are Hermes's only isolation boundary (own gateway, memory, sessions); 'projects' = code_execution cwd. Chris plays Extremophilia in profile extremophilia-actual-play; system-building in ttrpg. Sync: commit+push after system sessions; before play run scripts/sync-skills.sh --profile extremophilia-actual-play; campaigns/ gitignored, local-only.
§
CozyVTT NOT running here: no container runtime installed at all, only the ~/CozyVTT source tree; port 8080 = SearXNG; bugbear-rodeo profile gone. (ttrpg_gm STATUS.md)