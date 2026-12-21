#!/usr/bin/env node
// Read a Foundry (v12+) LevelDB collection WITHOUT touching the live world:
//   cp -R "<dataDir>/worlds/<world>/data/<collection>" /some/copy
//   node read-leveldb-dump.js /some/copy
// Dependency: classic-level (npm i classic-level in the directory where this lives).
// Prints one JSON line per document; for actor documents also shows the
// chargen-relevant fields (statistics, health, wp, sanity).

const { ClassicLevel } = require('classic-level');

(async () => {
  const path = process.argv[2];
  if (!path) {
    console.error('usage: node read-leveldb-dump.js <path-to-copied-db-dir>');
    process.exit(1);
  }
  const db = new ClassicLevel(path, { keyEncoding: 'utf8', valueEncoding: 'utf8' });
  await db.open();
  let n = 0;
  for await (const [k, v] of db.iterator()) {
    n++;
    let d;
    try {
      d = JSON.parse(v);
    } catch {
      console.log('RAW', k, String(v).slice(0, 120));
      continue;
    }
    const out = { key: k, name: d.name, type: d.type };
    const s = d.system;
    if (s && s.statistics) {
      out.statistics = Object.fromEntries(
        Object.entries(s.statistics).map(([stat, o]) => [stat, o && o.value]),
      );
      out.health = s.health;
      out.wp = s.wp;
      if (s.sanity) out.sanity = { value: s.sanity.value, bp: s.sanity.currentBreakingPoint };
    }
    console.log(JSON.stringify(out));
  }
  console.log('TOTAL KEYS:', n);
  await db.close();
})().catch((e) => {
  console.error('ERR:', e.message);
  process.exit(1);
});
