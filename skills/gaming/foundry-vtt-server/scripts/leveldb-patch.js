#!/usr/bin/env node
/**
 * leveldb-patch.js — patch ONE document in a Foundry LevelDB collection.
 *
 * WORLD MUST BE STOPPED (LevelDB is locked while the world runs).
 * Back up the collection dir first:
 *   cp -R "<collection>" "<collection>.bak-$(date +%Y%m%d-%H%M%S)"
 * Run from a directory with classic-level installed
 * (e.g. ~/.hermes/cache/scratch/foundry-db; `npm i classic-level`).
 *
 * Usage:
 *   node leveldb-patch.js <db-dir> <key> <patch.json> [--dry-run]
 *
 * Example:
 *   node leveldb-patch.js "$D/Data/worlds/deltagreen/data/actors" \
 *        "!actors!ap0mI1aC5BFJDL7O" patch.json
 *   patch.json: {"system":{"health":{"value":14,"max":14}}}
 *
 * Patch semantics: nested objects deep-merge; scalars/arrays replace.
 * After writing it re-reads the doc and prints before/after for the patched
 * paths only. Exits 1 on lock/open errors (world still running?).
 */

const fs = require('fs');
const { ClassicLevel } = require('classic-level');

function deepMerge(base, patch) {
  for (const [k, v] of Object.entries(patch)) {
    if (v && typeof v === 'object' && !Array.isArray(v) &&
        base[k] && typeof base[k] === 'object' && !Array.isArray(base[k])) {
      deepMerge(base[k], v);
    } else {
      base[k] = v;
    }
  }
  return base;
}

function excerpt(doc, patch, out = {}, prefix = '') {
  for (const [k, v] of Object.entries(patch)) {
    const p = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) excerpt(doc?.[k] ?? {}, v, out, p);
    else out[p] = doc?.[k];
  }
  return out;
}

(async () => {
  const args = process.argv.slice(2);
  const dryRun = args.includes('--dry-run');
  const [dbDir, key, patchPath] = args.filter((a) => a !== '--dry-run');
  if (!dbDir || !key || !patchPath) {
    console.error('usage: node leveldb-patch.js <db-dir> <key> <patch.json> [--dry-run]');
    process.exit(2);
  }
  const patch = JSON.parse(fs.readFileSync(patchPath, 'utf8'));

  const db = new ClassicLevel(dbDir, { keyEncoding: 'utf8', valueEncoding: 'utf8' });
  try {
    await db.open();
  } catch (e) {
    console.error('Open failed (world still running / LOCK held?):', e.message);
    process.exit(1);
  }

  const doc = JSON.parse(await db.get(key));
  const updated = deepMerge(JSON.parse(JSON.stringify(doc)), patch);

  if (dryRun) {
    console.log('DRY RUN — no write.');
    console.log('BEFORE:', JSON.stringify(excerpt(doc, patch)));
    console.log('AFTER :', JSON.stringify(excerpt(updated, patch)));
  } else {
    await db.put(key, JSON.stringify(updated));
    const verify = JSON.parse(await db.get(key));
    console.log('WROTE.');
    console.log('BEFORE:', JSON.stringify(excerpt(doc, patch)));
    console.log('AFTER :', JSON.stringify(excerpt(verify, patch)));
  }
  await db.close();
})().catch((e) => {
  console.error('ERR:', e.message);
  process.exit(1);
});
