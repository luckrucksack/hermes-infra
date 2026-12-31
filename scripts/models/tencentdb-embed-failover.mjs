// Embedding-key failover for the TencentDB memory gateway (W62).
//
// Why: Google's free-tier embedding quota is counted per Google Cloud project,
// so once the primary key's project is exhausted every request 429s until the
// daily reset and recall silently degrades to keyword-only. GEMINI_API_KEY_2
// lives in a second project and is used only as a fallback.
//
// Rules:
//   - Only HTTP 429 falls through to key 2. 400/403 mean the key itself is bad
//     and must fail loudly instead of being papered over.
//   - Exactly one retry, no loops, no framework. If key 2 also 429s, the
//     gateway's own retry/backoff and keyword fallback behave as before.
//
// Loaded via NODE_OPTIONS=--import from ~/.hermes/scripts/models/start-tencentdb-gateway.sh
// so it stays outside node_modules and survives npm install.

import fs from "node:fs";
import path from "node:path";

const FALLBACK_KEY = (process.env.GEMINI_API_KEY_2 || "").trim();
const TAG = "[embed-failover]";
const originalFetch = globalThis.fetch;

if (FALLBACK_KEY && typeof originalFetch === "function" && !globalThis.__tdaiEmbedFailover) {
  globalThis.__tdaiEmbedFailover = true;
  // Startup proof, in two places on purpose: stderr (for humans tailing the log)
  // and a pid-keyed marker file (for the probe). The marker exists because who
  // captures stderr depends on which start path won — launchd writes the error
  // log, but a plugin-spawned gateway pipes stderr into Hermes's own log, and a
  // guard whose absence can't be detected is not a guard.
  console.warn(`${TAG} active pid=${process.pid} — fetch patched, GEMINI_API_KEY_2 present (len ${FALLBACK_KEY.length})`);
  try {
    const dir = path.join(process.env.HOME || "", ".hermes", "run", "embed-failover");
    fs.mkdirSync(dir, { recursive: true });
    const file = path.join(dir, `${process.pid}.json`);
    fs.writeFileSync(file, JSON.stringify({
      pid: process.pid, started_at: new Date().toISOString(),
      node: process.version, key2_len: FALLBACK_KEY.length,
    }) + "\n", { mode: 0o600 });
    const drop = () => { try { fs.unlinkSync(file); } catch { /* already gone */ } };
    process.on("exit", drop);
    for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(sig, () => { drop(); process.exit(0); });
  } catch { /* marker is diagnostic only; never block startup on it */ }

  globalThis.fetch = async function patchedFetch(input, init) {
    const url = typeof input === "string" ? input : (input && input.url) || "";
    const method = String((init && init.method) || "POST").toUpperCase();
    const headers = init && init.headers;
    const isPlainHeaders =
      headers && typeof headers === "object" && !(headers instanceof Headers) && !Array.isArray(headers);

    // Only OpenAI-compatible embedding calls with a prebuilt string body.
    if (
      method !== "POST" ||
      !url.endsWith("/embeddings") ||
      !isPlainHeaders ||
      typeof init.body !== "string"
    ) {
      return originalFetch.call(this, input, init);
    }

    const first = await originalFetch.call(this, input, init);
    if (first.status !== 429) return first;

    // Drop the exhausted response body so the socket is released.
    try {
      await first.body?.cancel();
    } catch {
      /* nothing to release */
    }

    const authHeader = Object.keys(headers).find((k) => k.toLowerCase() === "authorization");
    if (!authHeader) return first; // not our key to rotate

    console.warn(`${TAG} primary key HTTP 429 — retrying once with GEMINI_API_KEY_2`);
    const retryHeaders = { ...headers, [authHeader]: `Bearer ${FALLBACK_KEY}` };
    const second = await originalFetch.call(this, input, { ...init, headers: retryHeaders });
    console.warn(`${TAG} fallback key result: HTTP ${second.status}`);
    return second;
  };
} else if (!FALLBACK_KEY) {
  console.warn(`${TAG} GEMINI_API_KEY_2 not set — embedding key failover disabled`);
}
