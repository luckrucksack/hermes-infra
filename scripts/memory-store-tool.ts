#!/usr/bin/env tsx
/**
 * memory-store-tool — unified CLI for the TencentDB memory store.
 *
 * Usage:
 *   memory-store-tool coverage              — records/vectors/orphans (L1 + L0)
 *   memory-store-tool verify                — dims, distinctness, embedding_meta consistency
 *   memory-store-tool delete-orphans        — remove l1_vec rows pointing at missing records
 *   memory-store-tool reindex               — full re-embed (L1 + L0) via VectorStore.reindexAll
 *   memory-store-tool semantic-test <q…> — vector-only search proving embeddings work
 *   memory-store-tool purge-junk          — hard-delete classified junk L1 records (3-table sync)
 *   memory-store-tool purge-sessions <k…> — delete L0 rows for dead session keys (3-table sync)
 *
 * Deps: node:sqlite + sqlite-vec + GEMINI_API_KEY (reindex/semantic-test).
 * Embeddings go to the same model the store is configured with
 * (tdai-gateway.yaml memory.embedding: gemini-embedding-001, 2048 dims) — a
 * different model would write vectors into a different space.
 * Run from anywhere; db path is fixed to the main store.
 */
import { createRequire } from "module";
const require = createRequire(import.meta.url);

const DB_PATH = process.env.MEMORY_STORE_DB ?? "/Users/chriscoon/.memory-tencentdb/memory-tdai/vectors.db";
const MODEL = "gemini-embedding-001";
const DIMS = 2048;
const API = "https://generativelanguage.googleapis.com/v1beta/openai/embeddings";
const sqliteVec = require("/Users/chriscoon/.memory-tencentdb/node_modules/sqlite-vec");

async function openDb(writable = false) {
  const { DatabaseSync } = await import("node:sqlite");
  const db = new DatabaseSync(DB_PATH, { allowExtension: true });
  sqliteVec.load(db);
  db.exec("PRAGMA busy_timeout = 5000");
  if (writable) db.exec("PRAGMA journal_mode = WAL");
  return db;
}

async function embedOne(text: string, key: string): Promise<Float32Array> {
  for (let attempt = 0; attempt < 6; attempt++) {
    const res = await fetch(API, {
      method: "POST",
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
      body: JSON.stringify({ model: MODEL, input: text, dimensions: DIMS }),
    });
    if (res.ok) {
      const data: any = await res.json();
      const vec = new Float32Array(data.data[0].embedding);
      if (vec.length !== DIMS) throw new Error(`unexpected dims ${vec.length} (expected ${DIMS})`);
      return vec;
    }
    if (res.status === 429 || res.status >= 500) {
      const wait = 1000 * Math.pow(2, attempt) + Math.random() * 400;
      console.log(`  HTTP ${res.status} — backoff ${Math.round(wait)}ms`);
      await new Promise((r) => setTimeout(r, wait));
      continue;
    }
    throw new Error(`HTTP ${res.status}: ${(await res.text()).slice(0, 200)}`);
  }
  throw new Error("too many retries");
}

async function cmdCoverage(db: any) {
  const q = (sql: string) => db.prepare(sql).get().c;
  const l1Rec = q("SELECT COUNT(*) c FROM l1_records");
  const l1Vec = q("SELECT COUNT(*) c FROM l1_vec");
  const l1Orp = q("SELECT COUNT(*) c FROM l1_vec v LEFT JOIN l1_records r ON v.record_id = r.record_id WHERE r.record_id IS NULL");
  const l1Fts = q("SELECT COUNT(*) c FROM l1_fts");
  const l0Rec = q("SELECT COUNT(*) c FROM l0_conversations");
  const l0Vec = q("SELECT COUNT(*) c FROM l0_vec_rowids");
  const l0Orp = q("SELECT COUNT(*) c FROM l0_vec_rowids vr LEFT JOIN l0_conversations c ON vr.id = c.record_id WHERE c.record_id IS NULL");
  console.log(`L1: records=${l1Rec} vectors=${l1Vec} orphans=${l1Orp} fts=${l1Fts}`);
  console.log(`L0: conversations=${l0Rec} vectors=${l0Vec} orphans=${l0Orp}`);
}

async function cmdVerify(db: any) {
  const rows = db.prepare("SELECT record_id, embedding FROM l1_vec LIMIT 3").all() as any[];
  for (const r of rows) {
    const dims = (r.embedding as Buffer).byteLength / 4;
    console.log(`${r.record_id}: ${dims} dims (${(r.embedding as Buffer).byteLength} bytes)`);
  }
  const distinct = db.prepare("SELECT COUNT(DISTINCT substr(embedding,1,128)) c FROM l1_vec").get().c;
  console.log(`distinct vector prefixes: ${distinct} (must be > 1)`);
  const meta = db.prepare("SELECT * FROM embedding_meta LIMIT 1").get() as any;
  console.log(`embedding_meta: ${JSON.stringify(meta)}`);
  const zero = db.prepare("SELECT COUNT(*) c FROM l1_vec WHERE length(embedding) != ?").get(DIMS * 4)?.c;
  console.log(`rows with wrong byte length: ${zero ?? "n/a"}`);
}

async function cmdDeleteOrphans(db: any) {
  const orphans = db.prepare(
    "SELECT v.record_id FROM l1_vec v LEFT JOIN l1_records r ON v.record_id = r.record_id WHERE r.record_id IS NULL"
  ).all() as any[];
  console.log(`orphan vectors: ${orphans.length}`);
  const del = db.prepare("DELETE FROM l1_vec WHERE record_id = ?");
  for (const o of orphans) { del.run(o.record_id); console.log(`  deleted ${o.record_id}`); }
}

async function cmdReindex(db: any, key: string) {
  const { VectorStore } = await import(
    "/Users/chriscoon/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb/src/core/store/sqlite.ts"
  );
  const store = new VectorStore(DB_PATH, DIMS);
  const init = store.init({ provider: "openrouter", model: MODEL, dimensions: DIMS });
  console.log("init:", JSON.stringify(init));
  if (init.needsReindex) console.warn("NOTE: config mismatch — vector tables were reset; full re-embed expected.");

  // 2 in flight, 429/5xx backoff
  let inFlight = 0;
  const queue: (() => void)[] = [];
  const acquire = () => new Promise<void>((res) => { queue.push(res); pump(); });
  const pump = () => { while (inFlight < 2 && queue.length) { inFlight++; queue.shift()!(); } };
  const release = () => { inFlight--; pump(); };
  const embed = async (text: string) => {
    await acquire();
    try { return await embedOne(text, key); } finally { release(); }
  };

  const t0 = Date.now();
  const result = await store.reindexAll(embed, (done, total, layer) => {
    if (done === total || done % 100 === 0) console.log(`  ${layer}: ${done}/${total} (${Math.round((Date.now() - t0) / 1000)}s)`);
  });
  console.log(`reindex result: L1=${result.l1Count} L0=${result.l0Count} in ${Math.round((Date.now() - t0) / 1000)}s`);
  await cmdCoverage(db);
}

async function cmdSemanticTest(db: any, query: string, key: string) {
  const qv = await embedOne(query, key);
  const buf = Buffer.from(qv.buffer);
  const rows = db.prepare("SELECT record_id, distance FROM l1_vec WHERE embedding MATCH ? AND k = 5 ORDER BY distance").all(buf) as any[];
  console.log(`query: "${query}"`);
  if (!rows.length) { console.log("no vector results (FAIL)"); return; }
  for (const r of rows) {
    const rec = db.prepare("SELECT content FROM l1_records WHERE record_id = ?").get(r.record_id) as any;
    console.log(`  dist=${r.distance.toFixed(4)} ${(rec?.content ?? "(missing)").slice(0, 100)}`);
  }
}

// Junk classification — 2026-08-03. Prefixes resolved against l1_records,
// deleted from l1_records + l1_vec + l1_fts in one transaction.
const JUNK: Record<string, string[]> = {
  DM: ["m_1784667310629_84f22b40", "m_1784667310629_662bc059", "m_1784667310629_baf08f2d",
       "m_1784281476377_72f4ebf1", "m_1784281476377_d4894f4c", "m_1784523936734_ad86950f",
       "m_1784720970442_c6227fd0"],
  PAL: ["m_1782990131158_95f3729a", "m_1783033969621_9701a0c7", "m_1783033969621_42fe2ceb",
        "m_1783033969621_1ab9c6d3", "m_1783058618871_67057ac8", "m_1783058618871_14c92126",
        "m_1783058624400_b0db9656", "m_1783307339347_91fd8f7b", "m_1783307339347_ffec8dc9",
        "m_1783315229287_38d88b0d", "m_1783315792264_53f2bb5e", "m_1783316300378_5abc348d",
        "m_1783319377074_b3d52046", "m_1783393687653_cc8dd5d9", "m_1783393849435_5e593cd4",
        "m_1783393849435_a41057a4", "m_1783393849435_9105eea4", "m_1783393849435_565a3efb",
        "m_1783394473200_d06a6c37", "m_1783395526477_161f8b18"],
  RESEARCH: ["m_1783394473200_fcfaba17", "m_1783394473200_f153e869", "m_1783394936545_b7abc331",
             "m_1783394936545_660669cc", "m_1783394936545_7d82f326", "m_1783394936545_8af37f59",
             "m_1784012943156_d23a35e3", "m_1784012943156_aa7baea4", "m_1784667310629_72898566",
             "m_1784012943156_8a38f8cc", "m_1784284579103_3941db2c", "m_1784664961465_25ea9e39",
             "m_1783844204390_aaa2b030"],
  RESOLVED: ["m_1783317500447_32ae7ab4", "m_1783318174985_5602e727", "m_1783318174985_d7e147fd",
             "m_1783318174985_715b4c7b", "m_1783714489782_35548c3d", "m_1783714489782_2d6ae848",
             "m_1783722741223_5c0669b7", "m_1783725762018_0a76150f", "m_1783725762018_8bfb6a85",
             "m_1783725762018_44308d45", "m_1783725762018_902c4e2c", "m_1783726738916_5e8243d8",
             "m_1784282150353_4474422f", "m_1784544081474_340f0d2e", "m_1783844204390_ef7c0785",
             "m_1784020989099_a8782a4c", "m_1784020989099_c99dbbf9", "m_1784667310629_ce60acdc",
             "m_1784167574725_78a45c87", "m_1784215974933_c2fab7e6", "m_1784657255515_9df66c7a",
             "m_1784665908600_f8325d60", "m_1785194408879_0aa5f95c", "m_1785134708548_b418f996",
             "m_1785192830001_bed37701", "m_1785140129370_8de238d0", "m_1784535822704_b4ac3490",
             "m_1784535822704_84adab8b", "m_1784535822704_b9ebc8b2", "m_1784530626292_092bbd89",
             "m_1784531124627_222d2057", "m_1784180685537_73fd2693", "m_1784665908600_30ac5e17",
             "m_1784881455264_f9198982", "m_1784881455264_14685115", "m_1783725762018_1968a445"],
  STALE: ["m_1782988804465_f1d5f6e4", "m_1785130188591_3581744e", "m_1784544081474_119d47fb",
          "m_1785746548780_2d9ced30", "m_1785096228240_9d446288", "m_1785237305537_1c04cc5c",
          "m_1782988804464_30c46fa4", "m_1784544081474_3db17188", "m_1784544081474_435166aa",
          "m_1784020989099_69a30359"],
  DUP: ["m_1783036802299_651be651", "m_1783307339347_99254e6b", "m_1784012943156_d920e304"],
  OBSOLETE: ["m_1783389558064_4f262567", "m_1784542808834_7f293a51"],
};

async function cmdPurgeJunk(db: any) {
  const resolveStmt = db.prepare("SELECT record_id FROM l1_records WHERE record_id LIKE ?");
  const delFts = db.prepare("DELETE FROM l1_fts WHERE record_id = ?");
  const delVec = db.prepare("DELETE FROM l1_vec WHERE record_id = ?");
  const delRec = db.prepare("DELETE FROM l1_records WHERE record_id = ?");
  let total = 0;
  db.exec("BEGIN");
  try {
    for (const [group, prefixes] of Object.entries(JUNK)) {
      const ids = new Set<string>();
      for (const p of prefixes) for (const r of resolveStmt.all(p + "%") as any[]) ids.add(r.record_id as string);
      for (const id of ids) {
        delFts.run(id); delVec.run(id); delRec.run(id);
      }
      console.log(`  ${group}: deleted ${ids.size}`);
      total += ids.size;
    }
    db.exec("COMMIT");
  } catch (e) {
    db.exec("ROLLBACK");
    throw e;
  }
  console.log(`\nDONE — deleted ${total} junk records`);
  await cmdCoverage(db);
}

async function cmdPurgeSessions(db: any, keys: string[]) {
  if (!keys.length) { console.error("usage: purge-sessions <session_key> [...]"); process.exit(2); }
  const delVec = db.prepare("DELETE FROM l0_vec_rowids WHERE id IN (SELECT record_id FROM l0_conversations WHERE session_key = ?)");
  const delFts = db.prepare("DELETE FROM l0_fts WHERE record_id IN (SELECT record_id FROM l0_conversations WHERE session_key = ?)");
  const delRec = db.prepare("DELETE FROM l0_conversations WHERE session_key = ?");
  db.exec("BEGIN");
  try {
    for (const k of keys) {
      const before = db.prepare("SELECT COUNT(*) c FROM l0_conversations WHERE session_key = ?").get(k).c;
      delVec.run(k); delFts.run(k); delRec.run(k);
      console.log(`  ${k}: deleted ${before}`);
    }
    db.exec("COMMIT");
  } catch (e) {
    db.exec("ROLLBACK");
    throw e;
  }
  console.log(`DONE — purged ${keys.length} sessions`);
  await cmdCoverage(db);
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const key = process.env.GEMINI_API_KEY ?? "";
  const db = await openDb(cmd === "delete-orphans" || cmd === "reindex" || cmd === "purge-sessions" || cmd === "purge-junk");
  switch (cmd) {
    case "coverage": await cmdCoverage(db); break;
    case "verify": await cmdVerify(db); break;
    case "delete-orphans": await cmdDeleteOrphans(db); break;
    case "reindex":
      if (!key) { console.error("GEMINI_API_KEY not set"); process.exit(2); }
      await cmdReindex(db, key); break;
    case "semantic-test":
      if (!key) { console.error("GEMINI_API_KEY not set"); process.exit(2); }
      await cmdSemanticTest(db, rest.join(" ") || "long-term memory", key); break;
    case "purge-junk": await cmdPurgeJunk(db); break;
    case "purge-sessions": await cmdPurgeSessions(db, rest); break;
    default:
      console.log("usage: memory-store-tool <coverage|verify|delete-orphans|reindex|semantic-test|purge-junk|purge-sessions>");
      process.exit(1);
  }
  db.close();
}
main().catch((e) => { console.error("FATAL:", e); process.exit(1); });
