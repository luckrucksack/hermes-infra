Extremophilia-actual-play profile deltas (all other infra facts in default MEMORY.md):
§
Campaign: Delta Green Extremophilia, live folder ~/ttrpg_gm/campaigns/extremophilia2/ (dossier, maps, scenario, play-state.json). Foundry world deltagreen on :30000. Dossiers = GM-only journals; GM voices NPCs inline. Module ground truth = campaigns/extremophilia2/research/module/ (27 files). Kit = loadout.md + combat-options.md, mirrored to a GM-only journal.
§
Doctrine in ~/ttrpg_gm/bot/skills (ttrpg-ai-gm.md, ttrpg-prep.md, ttrpg-vtt-table.md); skills.external_dirs points there and every ttrpg skill symlinks into it: edit repo, never profile copy. GMing feedback → owning doctrine file + ledger same pass.
§
Foundry reads (deltagreen): health system.health, willpower system.wp, sanity system.sanity, attributes system.statistics.<str|con|dex|int|pow|cha>.value: HP=(STR+CON)/2, WP=POW, SAN=POW*5. Bonds/gear/motivations = embedded docs (!actors.items!<actorId>.<itemId>) in Data/worlds/<world>/data/actors, read via DB copy + Foundry classic-level. Module text: Data/modules/<module>/packs/<pack>. Foundry authoritative; sheet mirrors not.
§
MCP cache lies both ways: successful write ≠ world changed, failed read ≠ absence. read-actor.cjs vs LevelDB = ground truth. Adventure packs with locked: true make importAll() return empty success; unlock first.
§
Canvas via ~/ttrpg_gm/bridge/vtt.py: scene list|create|rename|patch|activate, token add, draw circle|arrow|line|rect, ping, chat, unpause, burn. Coords = fractions of image; Foundry v14 keeps map image on Scene Level. No text drawings; labels → chat. Gamemaster seat = one click, no password.
§
~/ttrpg_gm commits/pushes to origin/main pre-authorized; campaigns/* gitignored → campaign edits never committed or reported as pushed.
§
Musky Jouse: actor ap0mI1aC5BFJDL7O, HP 10/14 (Spivey wound), WP 15/15, SAN 75, STR14 CON14 DEX14 INT16 POW15 CHA16. Anika "Anu" X Munchi-Wonki: actor XA7NfBGnfUjjMDWE, HP 10/10 WP 14/14 SAN 70 (BP 56), unarmed_combat 80, STR10 CON11 DEX12 INT17 POW14 CHA13. Update vitals in Foundry after any scene that changes them.
§
Repo pipeline (ttrpg_gm): `adventurekit/` = the one PDF→VTT path (source→extract→enrich→render, per-VTT backends; `pipeline/*` are shims). Ingest auto-generates Big Five voice cards per named NPC; `scripts/sync-skills.sh` installs `bot/skills/references/` alongside the skills; `sync-skills.sh --check` verifies.
