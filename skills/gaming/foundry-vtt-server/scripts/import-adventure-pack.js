#!/usr/bin/env node
// import-adventure-pack.js — DB-to-DB adventure import for Foundry v14.
// Reads an installed module's Adventure pack (LevelDB) and writes its embedded
// documents into a world's collection LevelDBs, preserving IDs and references.
// The world MUST BE STOPPED (writes need the LevelDB lock; the running server
// holds it). Verified against v14.365 + deltagreen (2026-11-06).
//
// Why this exists: Foundry's in-UI "Import Adventure" is gated on pack
// ownership (premium modules restrict import to ASSISTANT; GM clicks silently
// write only the folder shell). This script performs the import datastore
// directly, which the UI path blocks.
//
// usage:
//   node import-adventure-pack.js <moduleId> <worldName> [--dry-run] [--cleanup-junk-folders]

const { ClassicLevel } = require('classic-level');
const fs = require('fs');
const path = require('path');

const DATA_DIR = path.join(process.env.HOME, 'Library/Application Support/FoundryVTT/Data');

async function openDb(dir) {
  const db = new ClassicLevel(dir, { keyEncoding: 'utf8', valueEncoding: 'utf8' });
  await db.open();
  return db;
}

// Collections inside an Adventure doc that map to world-top-level collections.
const TOP_COLLECTIONS = ['actors', 'items', 'journal', 'scenes', 'folders', 'tables', 'playlists', 'cards', 'combats', 'macros'];

// Embedded arrays inside a doc that get their own LevelDB keys
// `!<top>.<embed>!<parentId>.<embedId>` (observed in v14.365 world storage:
// the parent's JSON keeps the arrays AND flattened keys exist alongside).
// `exportSource`/`_stats` user refs are inert metadata — left as-is.
const EMBEDDED_ARRAYS = [
  ['actors', 'items'], ['actors', 'effects'], ['actors', 'bonds'],
  ['items', 'effects'],
  ['journal', 'pages'], ['journal', 'categories'],
  ['scenes', 'drawings'], ['scenes', 'tokens'], ['scenes', 'lights'],
  ['scenes', 'notes'], ['scenes', 'sounds'], ['scenes', 'regions'],
  ['scenes', 'tiles'], ['scenes', 'walls'], ['scenes', 'levels'],
  ['scenes', 'playlist'],
  ['tables', 'results'],
  ['cards', 'faces'],
  ['playlists', 'sounds'],
  ['combats', 'combatants'],
];

(async () => {
  const [moduleId, world] = process.argv.slice(2);
  const dryRun = process.argv.includes('--dry-run');
  const cleanupJunk = process.argv.includes('--cleanup-junk-folders');
  if (!moduleId || !world) {
    console.error('usage: node import-adventure-pack.js <moduleId> <worldName> [--dry-run] [--cleanup-junk-folders]');
    process.exit(1);
  }

  // 1. Locate the module's Adventure pack (module.json → packs[] with type "Adventure").
  const moduleDir = path.join(DATA_DIR, 'modules', moduleId);
  const moduleJson = JSON.parse(fs.readFileSync(path.join(moduleDir, 'module.json'), 'utf8'));
  const packs = (moduleJson.packs || []).filter(p => p.type === 'Adventure');
  if (!packs.length) { console.error(`Module ${moduleId} has no Adventure pack`); process.exit(1); }

  const worldDataDir = path.join(DATA_DIR, 'worlds', world, 'data');
  if (!fs.existsSync(worldDataDir)) { console.error(`World data dir not found: ${worldDataDir}`); process.exit(1); }

  // 2. Read every Adventure doc from the pack DB.
  const packDocs = [];
  for (const pack of packs) {
    const packDb = await openDb(path.join(moduleDir, pack.path));
    for await (const [k, v] of packDb.iterator({ keys: true, values: true })) {
      if (k.startsWith('!adventures!')) {
        try { packDocs.push({ pack: pack.name, doc: JSON.parse(v) }); }
        catch (e) { console.error(`Bad JSON for ${k} in ${pack.name}:`, e.message); }
      }
    }
    await packDb.close();
  }
  if (!packDocs.length) { console.error('No adventure documents found in pack'); process.exit(1); }

  // 3. Stage writes: { collectionDir, key, value } — parents first, embeds after.
  const writes = [];
  let skipped = 0;

  for (const { pack, doc } of packDocs) {
    for (const col of TOP_COLLECTIONS) {
      const arr = doc[col];
      if (!Array.isArray(arr) || !arr.length) continue;
      const colDir = path.join(worldDataDir, col);
      if (!fs.existsSync(colDir)) { console.warn(`SKIP missing world collection dir: ${col}`); continue; }

      for (const d of arr) {
        if (!d._id) {
          console.warn(`SKIP ${col} doc without _id: ${d.name || 'unnamed'}`);
          continue;
        }
        writes.push({ col, dir: colDir, key: `!${col}!${d._id}`, value: JSON.stringify(d) });

        // flatten embedded arrays
        for (const [topCol, embedCol] of EMBEDDED_ARRAYS) {
          if (topCol !== col) continue;
          const embeds = d[embedCol];
          if (!Array.isArray(embeds)) continue;
          for (const e of embeds) {
            if (!e._id) { console.warn(`SKIP ${embedCol} doc without _id inside ${col} ${d._id}`); continue; }
            writes.push({
              col: `${col}.${embedCol}`,
              dir: colDir,
              key: `!${col}.${embedCol}!${d._id}.${e._id}`,
              value: JSON.stringify(e),
            });
          }
        }
      }
    }
  }

  // 4. Junk-folder cleanup — remove empty top-level folders of type "Adventure"
  //    (shells written by failed UI imports).
  let junkRemoved = 0;
  if (cleanupJunk) {
    const foldersDir = path.join(worldDataDir, 'folders');
    if (fs.existsSync(foldersDir)) {
      const fdb = await openDb(foldersDir);
      const junk = [];
      for await (const [k, v] of fdb.iterator({ keys: true, values: true })) {
        if (!k.startsWith('!folders!') || k.includes('.')) continue;
        try {
          const d = JSON.parse(v);
          if (d.type === 'Adventure' && !d.folder) junk.push(k);
        } catch { /* skip */ }
      }
      if (!dryRun) {
        for (const k of junk) { await fdb.del(k); junkRemoved++; }
      } else {
        junkRemoved = junk.length;
      }
      await fdb.close();
    }
  }

  // 5. Apply (or report).
  if (dryRun) {
    console.log(`DRY-RUN: ${writes.length} staged writes across ${moduleId} → ${world} (${skipped} skipped)`);
    console.log(`  top-level: ${new Set(writes.map(w => w.key.split('!')[1])).size || 0} collection prefixes`);
    for (const w of writes) console.log(`  WRITE ${w.col.padEnd(16)} ${w.key}`);
    if (cleanupJunk) console.log(`  CLEANUP ${junkRemoved} junk Adventure folders`);
    return;
  }

  const byCol = new Map();
  for (const w of writes) {
    if (!byCol.has(w.col)) byCol.set(w.col, []);
    byCol.get(w.col).push(w);
  }

  let total = 0;
  for (const [col, ws] of byCol) {
    const db = await openDb(ws[0].dir);
    for (const w of ws) {
      // classic-level get() RESOLVES with null/undefined for a missing key
      // rather than rejecting — test the value, not the promise state.
      const existing = await db.get(w.key).catch((e) => {
        if (e && e.code === 'LEVEL_NOT_FOUND') return null;
        throw e;
      });
      if (existing != null) { skipped++; continue; }
      await db.put(w.key, w.value);
      total++;
    }
    await db.close();
  }

  console.log(`Done. Wrote ${total} docs (${skipped} existing skipped) into world '${world}'.`);
  if (cleanupJunk) console.log(`Removed ${junkRemoved} junk Adventure folder shell(s).`);
  console.log(`Restart Foundry and relaunch the world to load them.`);
})().catch(e => { console.error('FATAL:', e); process.exit(1); });
