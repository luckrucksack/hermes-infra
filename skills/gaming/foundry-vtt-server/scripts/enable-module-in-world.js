#!/usr/bin/env node
// Enable/disable a Foundry v14 module for one world by editing the world's
// `core.moduleConfiguration` setting — the ONLY thing v14 consults when
// deciding which module scripts to serve clients. The `"modules"` array in
// world.json is NOT read at boot for activation.
//
// The world MUST be stopped first (LevelDBs lock while the world runs):
//   POST /join {"action":"shutdown","adminPassword":"<pw>"}
//
// Usage:
//   node enable-module-in-world.js <world-dir | data/settings dir> <module-id> [--disable]
// Example:
//   node enable-module-in-world.js \
//     "$HOME/Library/Application Support/FoundryVTT/Data/worlds/deltagreen" \
//     delta-green-agent-wizard
//
// Run from a directory with `classic-level` installed. After it succeeds,
// relaunch the world, then re-read a FRESH copy of the settings DB to confirm
// the boot kept the entry.

const fs = require('fs');
const path = require('path');
const { ClassicLevel } = require('classic-level');

const [dirArg, moduleId, flag] = process.argv.slice(2);
if (!dirArg || !moduleId) {
  console.error('usage: node enable-module-in-world.js <world-dir|settings-dir> <module-id> [--disable]');
  process.exit(1);
}
const disable = flag === '--disable';
let settingsDir = dirArg;
if (fs.existsSync(path.join(dirArg, 'data', 'settings'))) {
  settingsDir = path.join(dirArg, 'data', 'settings');
}
if (!fs.existsSync(path.join(settingsDir, 'CURRENT'))) {
  console.error(`not a settings LevelDB dir: ${settingsDir}`);
  process.exit(1);
}

(async () => {
  const db = new ClassicLevel(settingsDir, { keyEncoding: 'utf8', valueEncoding: 'utf8' });
  try {
    await db.open();
  } catch (e) {
    console.error(`open failed — world still running? DBs lock while live. (${e.message})`);
    process.exit(1);
  }

  // Phase 1: drain BEFORE any put — never write while the iterator is live.
  const rows = [];
  for await (const [k, v] of db.iterator()) rows.push([k, v]);

  let hit = null;
  for (const [k, v] of rows) {
    let d;
    try { d = JSON.parse(v); } catch { continue; }
    if (d.key === 'core.moduleConfiguration') { hit = [k, d]; break; }
  }
  if (!hit) {
    console.error('no core.moduleConfiguration doc found — wrong world/data dir?');
    await db.close();
    process.exit(1);
  }

  const [key, doc] = hit;
  const before = doc.value || '{}';
  let conf;
  try { conf = JSON.parse(before); } catch {
    console.error(`core.moduleConfiguration value is not JSON: ${before}`);
    await db.close();
    process.exit(1);
  }

  if (disable) {
    if (!(moduleId in conf)) {
      console.log(`already disabled (absent). value: ${before}`);
      await db.close();
      process.exit(0);
    }
    delete conf[moduleId];
  } else {
    conf[moduleId] = true;
  }
  doc.value = JSON.stringify(conf);

  // Phase 2: write the single changed doc; verify by re-read.
  await db.put(key, JSON.stringify(doc));
  const back = JSON.parse(await db.get(key));
  await db.close();

  console.log('BEFORE:', before);
  console.log('AFTER :', back.value);
  const ok = disable ? !(moduleId in JSON.parse(back.value)) : JSON.parse(back.value)[moduleId] === true;
  if (!ok) { console.error('VERIFY FAILED'); process.exit(1); }
  console.log(`${disable ? 'disabled' : 'enabled'} "${moduleId}" — relaunch the world, then re-check a fresh copy after boot.`);
})().catch(e => { console.error('ERR:', e.message); process.exit(1); });
