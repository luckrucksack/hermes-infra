Music profile deltas (all other infra facts in default MEMORY.md):
§
Router timing: 60s reserve; deepseek 400s without reasoning_content on tool-call turns — router shapes it.
§
Vision model: gemini-3-flash-preview.
§
Host gotcha: Python 3.14's openssl cert.pem dangles → HTTPS fails CERTIFICATE_VERIFY_FAILED; fix = point it at the user-site certifi cacert.pem.
§
Routing (2026-12-20 22:08, W111, authority = aux-rail-policy.json + the hermes-model-routing rail section; fleet-rules.md/SOUL.md carry no routing rule): primary openrouter/deepseek-v4.1-flash in the main model and all 14 aux slots; five free fallback legs, one provider each (nous solar-mini-4-5:free, gemini-3.1-flash-lite, nvidia nemotron-3.5-lightning-30b-a3b, openrouter nemotron-3.5-lightning:free, groq gpt-oss-120b). NVIDIA sanctioned again, GLM out of every chain. Conformance = `fleet-check --only rail` (event-driven from arch-watch.sh, no cron); the memory router's own chain (start-llm-router.sh:43) has no machine check.
§
"Flare" = Chris's typo for "flavor" (presets). Read flavor-request messages when he says flare entries.
§
djset taste: pool = 60s exotica/ping-pong/lounge/library (Esquivel, Light, Ferrante, Denny, Lyman, Baxter, Perrey & Kingsley, Kirchin, KPM) vs hip hop/rap beds; kid-show covers in scope; loves unlikely cross-genre. Refs: Lobsterdust, mashuptown, Party Ben. Stem surgery: knock instruments down, isolate percussion, max fidelity, escalation ladder; remaster module. Texture law: leads fail over percussive beds by ARTICULATION not timbre — beat-synced onset energy measure (keepers ≥0.479). Source ceiling: 30s Apple Music free previews = his decision, sources limit not aesthetic (MP3s destroyed) → pipeline preview-native, arranger main event. Verdicts in ~/.local/share/djset/taste/ledger.jsonl; anti-overfit: ~20 verdicts before weight-fitting, thresholds are dials, failing metric → different method. Standing: ≥1 catchy/groovy/notable per pairing. Naming: vs. not 'over'; codes LEAD4[-VAR].
§
Last.fm: luckyrucksack. API keys Pro-gated and he won't subscribe → keyless reads via mainstream.ghan.nl proxy.php (strip PHP-warning prefix); data in ~/.local/share/djset/lastfm/ (never in the public repo). 44,036 plays / 6,506 tracks / 2,465 artists / 221 loved; MP3 collection GONE 2026-12-08 → scrobbles are now the acquisition list.
§
Music sourcing (2026-12-20, standing): a track Chris names for YouTube is a request — pull it, never come back asking. Ask-first applies only to speculative or bulk candidate pulls I propose. Sources are YouTube, not Apple previews only. ('rownloaf' = his typo for download.)