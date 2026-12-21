#!/usr/bin/env node
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { mkdirSync, writeFileSync, existsSync, readFileSync, chmodSync } from 'node:fs';
import { join, dirname } from 'node:path';
import os from 'node:os';

const [url, statePath, outPath, metaPath] = process.argv.slice(2);
if (!url || !outPath || !metaPath) {
  console.error('usage: camofox-library-fetch.mjs <url> <statePath|-> <outPath> <metaPath>');
  process.exit(2);
}

const REPO = join(os.homedir(), '.hermes', 'camofox-browser');
const req = createRequire(join(REPO, 'package.json'));
const camoufoxMod = await import(pathToFileURL(req.resolve('camoufox-js')).href);
const playwrightMod = await import(pathToFileURL(req.resolve('playwright-core')).href);
const launchOptions = camoufoxMod.launchOptions ?? camoufoxMod.default?.launchOptions;
const firefox = playwrightMod.firefox ?? playwrightMod.default?.firefox;

const meta = { url, startedAt: new Date().toISOString() };
const writeMeta = () => {
  mkdirSync(dirname(metaPath), { recursive: true });
  writeFileSync(metaPath, JSON.stringify(meta, null, 2));
  chmodSync(metaPath, 0o600);
};

const options = await launchOptions({ headless: true, os: 'macos', humanize: true, enable_cache: true, locale: 'en-US' });
options.handleSIGTERM = false;

const context = await firefox.launchPersistentContext(join(os.homedir(), '.hermes', 'camofox-profiles', 'library-fetch'), options);
const page = context.pages()[0] ?? (await context.newPage());

if (statePath && statePath !== '-' && existsSync(statePath)) {
  const state = JSON.parse(readFileSync(statePath, 'utf8'));
  const cookies = (state.cookies ?? []).filter((c) => /chatgpt\.com|openai\.com|oaistatic\.com|oaiusercontent\.com/.test(c.domain ?? ''));
  if (cookies.length) await context.addCookies(cookies);
  meta.cookiesInjected = cookies.length;
}

const responses = [];
const blobs = [];
page.on('response', (r) => {
  const u = r.url();
  if (/chatgpt\.com\/backend-api|chatgpt\.com\/api|oaistatic|oaiusercontent/.test(u)) responses.push({ status: r.status(), url: u.slice(0, 220) });
  if (r.status() === 200 && /backend-api\/estuary\/content|backend-api\/files\/library\/files\/[^/]+\/content/.test(u)) {
    r.body()
      .then((b) => blobs.push({ url: u.slice(0, 160), bytes: b.length, body: b }))
      .catch((e) => blobs.push({ url: u.slice(0, 160), bytes: -1, error: e.message }));
  }
});

await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 }).catch((e) => { meta.gotoError = e.message; });
await page.waitForTimeout(15000);
await page.waitForLoadState('networkidle', { timeout: 30000 }).catch(() => {});

meta.finalUrl = page.url();
meta.title = await page.title().catch(() => null);
meta.needsAuth = /\/auth\/|\/login/.test(page.url());

const bodyText = await page.evaluate(() => document.body?.innerText ?? '').catch(() => '');
meta.bodyChars = bodyText.length;

mkdirSync(dirname(outPath), { recursive: true });
writeFileSync(outPath + '.body.txt', bodyText);
meta.bodyPreview = bodyText.slice(0, 600);
meta.controls = await page.evaluate(() =>
  Array.from(document.querySelectorAll('a,button,[role="button"]'))
    .map((e) => (e.innerText || e.getAttribute('aria-label') || e.getAttribute('href') || '').trim())
    .filter(Boolean)
    .slice(0, 50)
).catch(() => []);
await page.screenshot({ path: outPath + '.png', fullPage: false }).catch((e) => { meta.screenshotError = e.message; });

const resources = await page.evaluate(() => performance.getEntriesByType('resource').map((r) => r.name)).catch(() => []);
meta.apiCalls = [...new Set(resources)].filter((u) => /chatgpt\.com\/(backend-api|api)\//.test(u)).slice(0, 40);
meta.responses = responses.slice(-40);

let apiText = null;
await page.waitForTimeout(3000);
meta.blobs = blobs.map((b) => ({ url: b.url, bytes: b.bytes, error: b.error }));
const bestBlob = blobs.filter((b) => b.bytes > 0).sort((a, b) => b.bytes - a.bytes)[0];
if (!meta.needsAuth && bestBlob) {
  const text = bestBlob.body.toString('utf8');
  writeFileSync(outPath, text);
  apiText = text;
  meta.savedVia = 'response-capture';
  meta.textSavedBytes = Buffer.byteLength(text);
  meta.textSavedLines = text.split('\n').length;
  meta.headings = text.split('\n').filter((l) => /^#{1,6}\s/.test(l.trim())).slice(0, 40);
}

const libId = (url.match(/libfile_[0-9a-f]+/i) || [])[0];
if (!meta.needsAuth && libId) {
  meta.apiAttempt = libId;
  const got = await page.evaluate(async (id) => {
    const out = {};
    const r = await fetch(`/backend-api/files/library/files/${id}/content_url`, { credentials: 'include' });
    out.metaStatus = r.status;
    if (!r.ok) { out.metaBody = (await r.text()).slice(0, 200); return out; }
    const j = await r.json();
    out.metaKeys = Object.keys(j);
    const u = j.content_url || j.url || j.download_url || j.signed_url;
    if (!u) { out.metaBody = JSON.stringify(j).slice(0, 300); return out; }
    const f = await fetch(u, { credentials: 'include' });
    out.contentStatus = f.status;
    if (!f.ok) return out;
    out.text = await f.text();
    return out;
  }, libId).catch((e) => ({ evalError: e.message }));
  meta.apiResult = {
    metaStatus: got.metaStatus,
    contentStatus: got.contentStatus,
    metaKeys: got.metaKeys,
    metaBody: got.metaBody,
    evalError: got.evalError,
    bytes: got.text ? Buffer.byteLength(got.text) : 0,
  };
  if (got.text) {
    writeFileSync(outPath, got.text);
    apiText = got.text;
    meta.savedVia = 'library-content-url';
    meta.textSavedBytes = Buffer.byteLength(got.text);
    meta.textSavedLines = got.text.split('\n').length;
    meta.headings = got.text.split('\n').filter((l) => /^#{1,6}\s/.test(l.trim())).slice(0, 40);
  }
}

let downloadPath = null;
const downloadables = await page.$$('a[download], a[href*="/backend-api/files/"], button:has-text("Download"), a:has-text("Download")').catch(() => []);
meta.downloadControls = downloadables.length;

if (!meta.needsAuth && downloadables.length) {
  try {
    const [download] = await Promise.all([
      page.waitForEvent('download', { timeout: 45000 }),
      downloadables[0].click(),
    ]);
    downloadPath = join(dirname(outPath), download.suggestedFilename());
    await download.saveAs(downloadPath);
    meta.downloadedAs = downloadPath;
    meta.downloadBytes = readFileSync(downloadPath).length;
  } catch (e) {
    meta.downloadError = e.message;
  }
}

if (!meta.needsAuth && !downloadPath && !apiText) {
  const text = await page.evaluate(() => {
    const pick = document.querySelector('main') ?? document.querySelector('[class*="markdown"]') ?? document.body;
    return pick?.innerText ?? '';
  }).catch(() => '');
  if (text && text.length > 200) {
    mkdirSync(dirname(outPath), { recursive: true });
    writeFileSync(outPath, text);
    meta.textSavedBytes = Buffer.byteLength(text);
    meta.textSavedLines = text.split('\n').length;
    meta.headings = text.split('\n').filter((l) => /^#{1,6}\s/.test(l.trim())).slice(0, 40);
  }
}

meta.finishedAt = new Date().toISOString();
writeMeta();
await context.close().catch(() => {});
process.exit(0);
