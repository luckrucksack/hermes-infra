Daily-briefing profile deltas (all other infra facts in default MEMORY.md):
§
Web: searxng :8080 (venv .pth → ~/.hermes/searxng-src; delete → silent death); ddgs fallback; web_extract=trafilatura — after update uv pip install into EVERY installs/*/environments/*/venv, never tools/lib (doctor reads active env); env hashes rotate on update → never pin absolute installs/... paths in configs (briefing config pinned edge-tts, died exit 3; speak.py now globs newest); launchd 78 + empty logs = bad path.
§
Conduit is PER-PROFILE: calls = ~/.hermes/profiles/<p>/conduit-calls.json — the phone toggle writes the DEFAULT profile's file, so each bot needs its own. Calendar/phone data = conduit-phone.sqlite3; absent = phone never granted sharing (one tap per bot, Conduit > bot > Calendar & phone).
§
Briefing contract (2026-12-05): 25-35s target / 45s hard cap, max 3 items (cap removed 2026-12-04), most important news first (no greeting or date preamble), each item an instruction or fact-with-consequence, no sign-off questions, one short source clause at the end. Honesty rules: report only what sources say, name uncertainty aloud, never turn 'no record of an outcome' into 'you missed it', alarm words only when a source literally states them. Verified by 4 real runs at exit 0 (2026-12-05).
§
Briefing list intelligence (2026-12-05): every list in the daily to-do project checked with intelligent judgment (never dumb pattern matching) before each call, only what Chris genuinely needs that day, no filler. Pattern-matching verify.py deleted; replaced by judge.py (LLM judge wired into brief.py).
§
7am standing call (2026-12-05, re-confirmed 2026-12-07/08/10): verbal phone call to iPhone, Google-Home-style, audio file fallback when call cannot connect. Sources: Google Calendar, Hermes agent conversations, Gemini, Apple Messages.
