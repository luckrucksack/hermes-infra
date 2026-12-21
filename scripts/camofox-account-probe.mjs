#!/usr/bin/env node
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';
import os from 'node:os';

const REPO = join(os.homedir(), '.hermes', 'camofox-browser');
const req = createRequire(join(REPO, 'package.json'));
const camoufoxMod = await import(pathToFileURL(req.resolve('camoufox-js')).href);
const playwrightMod = await import(pathToFileURL(req.resolve('playwright-core')).href);
const launchOptions = camoufoxMod.launchOptions ?? camoufoxMod.default?.launchOptions;
const firefox = playwrightMod.firefox ?? playwrightMod.default?.firefox;

const options = await launchOptions({ headless: true, os: 'macos', humanize: true, locale: 'en-US' });
options.handleSIGTERM = false;
const context = await firefox.launchPersistentContext(join(os.homedir(), '.hermes', 'camofox-profiles', 'library-fetch'), options);
const page = context.pages()[0] ?? (await context.newPage());

await page.goto('https://chatgpt.com/', { waitUntil: 'domcontentloaded', timeout: 90000 }).catch(() => {});
await page.waitForTimeout(6000);

const me = await page.evaluate(async () => {
  const out = {};
  const r = await fetch('/api/auth/session', { credentials: 'include' });
  out.sessionStatus = r.status;
  const s = await r.json().catch(() => null);
  if (s) {
    out.hasAccessToken = Boolean(s.accessToken);
    out.expires = s.expires ?? null;
    out.user = s.user ? { email: s.user.email ?? null, name: s.user.name ?? null, id: s.user.id ?? null, plan: s.account?.planType ?? null } : null;
    out.account = s.account ? { planType: s.account.planType ?? null, isDefault: s.account.isDefault ?? null } : null;
  }
  const m = await fetch('/backend-api/me', { credentials: 'include' });
  out.meStatus = m.status;
  const j = await m.json().catch(() => null);
  if (j) out.me = { id: j.id ?? null, email: j.email ?? null, region: j.region ?? null, created: j.created ?? null };
  return out;
});

console.log(JSON.stringify({ finalUrl: page.url(), title: await page.title().catch(() => null), me }, null, 2));
await context.close().catch(() => {});
process.exit(0);
