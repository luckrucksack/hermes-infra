#!/usr/bin/env node
import { EventEmitter } from 'node:events';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { mkdirSync, chmodSync } from 'node:fs';
import { join } from 'node:path';
import os from 'node:os';

const [url, profileDir, statePath] = process.argv.slice(2);
if (!url || !profileDir || !statePath) {
  console.error('usage: camofox-headed-login.mjs <url> <profileDir> <statePath>');
  process.exit(2);
}

const REPO = join(os.homedir(), '.hermes', 'camofox-browser');
const req = createRequire(join(REPO, 'package.json'));

const camoufoxMod = await import(pathToFileURL(req.resolve('camoufox-js')).href);
const playwrightMod = await import(pathToFileURL(req.resolve('playwright-core')).href);
const pluginMod = await import(pathToFileURL(join(REPO, 'plugins', 'human-launch', 'index.js')).href);

const launchOptions = camoufoxMod.launchOptions ?? camoufoxMod.default?.launchOptions;
const firefox = playwrightMod.firefox ?? playwrightMod.default?.firefox;
const register = pluginMod.register;
if (!launchOptions || !firefox || !register) {
  console.error('failed to resolve camoufox-js / playwright-core / human-launch');
  process.exit(3);
}

const log = (level, msg, fields = {}) => {
  process.stderr.write(JSON.stringify({ t: new Date().toISOString(), level, msg, ...fields }) + '\n');
};

const events = new EventEmitter();
await register(null, { events, log }, { headless: false });

mkdirSync(profileDir, { recursive: true, mode: 0o700 });

const options = await launchOptions({
  headless: false,
  os: 'macos',
  humanize: true,
  enable_cache: true,
  locale: 'en-US',
});
options.handleSIGTERM = false;
options.handleSIGINT = false;
options.handleSIGHUP = false;
events.emit('browser:launching', { options });

log('info', 'launching headed camoufox', { headless: options.headless, profileDir, url });

const context = await firefox.launchPersistentContext(profileDir, options);
log('info', 'context up', { pages: context.pages().length, pid: context.browser()?.process?.()?.pid ?? null });

const checkpoint = async () => {
  try {
    await context.storageState({ path: statePath });
    chmodSync(statePath, 0o600);
    log('info', 'session checkpointed', { statePath });
  } catch (err) {
    log('error', 'checkpoint failed', { error: err.message });
  }
};
await checkpoint();
setInterval(checkpoint, 15000);

const page = context.pages()[0] ?? (await context.newPage());
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 }).catch((err) => log('warn', 'goto', { error: err.message }));
log('info', 'window up', { url: page.url(), title: await page.title().catch(() => null) });

context.on('close', () => {
  log('info', 'context closed by user or browser exit');
  process.exit(0);
});

await new Promise(() => {});
