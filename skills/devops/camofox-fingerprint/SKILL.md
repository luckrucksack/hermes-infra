---
name: camofox-fingerprint
description: Use when tuning camofox to look human or beat bot detects.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [browser, anti-detect, camofox, camoufox, fingerprint]
    related_skills: [camofox, hermes-maintenance]
---

# Tuning camofox for human-like fingerprints

## Probe the runtime before reading the source that builds it

The decisive test takes one call, not an afternoon of source archaeology:

```js
// in ~/.hermes/camofox-browser
import { launchOptions } from 'camoufox-js';
const o = await launchOptions({ headless: true });
console.log(JSON.stringify(o, null, 2));
```

That single output answers all three questions at once: *do plugin args work?* (no, the fingerprint is already serialized into `CAMOU_CONFIG_*`), *what must I patch?* (that JSON), and *which keys are legal?* (cross-check against the binary's `Resources/properties.json`).

Two traps when probing:

- **Each run regenerates a random fingerprint.** Run it once and read carefully; a second run tells you nothing new and can mislead you into thinking values are stable.
- **Determine the hook's position relative to the transform it feeds before touching anything else.** Hook before the transform means you pass arguments; hook after means you rewrite serialized state. That one fact decides the entire design.

## When to Use

- A site blocks, captchas, or challenges the camofox browser.
- The user wants the browser to look like a real person, not a bot.
- The fingerprint needs to match the actual machine (screen, cores, locale, timezone).
- Camoufox needs reinstalling after its binary cache was deleted.

Not for: writing new camofox API routes, or changing operational settings like timeouts and memory thresholds (those are in `lib/config.js` and are unrelated to detection).

## The rule that saves the most time

**Environment variables do not affect detection.** `lib/config.js` is almost entirely operational, timeouts, memory ceilings, proxy, paths, tracing, auth. Changing `BROWSER_IDLE_TIMEOUT_MS` has zero effect on whether a site thinks you are a bot. Stealth lives in the launch options, and those are hardcoded in `server.js`.

## Where the fingerprint is actually set

`server.js` (~line 1057) calls `launchOptions({...})` from `camoufox-js`:

```js
const options = await launchOptions({
  headless: useVirtualDisplay ? false : true,   // TRUE on macOS — no xvfb on darwin
  os: hostOS, humanize: true, enable_cache: true,
  proxy: launchProxy, geoip: !!launchProxy,
  virtual_display: vdDisplay, exclude_addons: ...,
});
```

Then, two lines later, the supported extension point:

```js
await pluginEvents.emitAsync('browser:launching', { options });
```

`firefox.launch(options)` runs immediately after, so a plugin can mutate `options` in place. `browser:launching` is one of the four **awaited** mutating hooks (`browser:launching`, `session:creating`, `session:created`, `session:destroyed`).

### Two default problems

1. **`headless: true` on macOS.** `vdDisplay` is only created when `os.platform() === 'linux'`, so the ternary always picks headless on a Mac.
2. **The screen is randomized per launch.** Camoufox's fingerprint generator picks a fresh display each time: observed 3440×1440 with the window at x=1722, and 2560×1600 with `colorDepth: 30` (impossible). A display that changes between visits is a louder tell than headless.

## Gotcha: the hook fires AFTER the fingerprint is baked

By the time `browser:launching` fires, `launchOptions()` has already serialized everything into `CAMOU_CONFIG_<n>` environment variables. Passing `screen:` or `locale:` to the plugin is **silently ignored**.

To change them:

1. Parse the `CAMOU_CONFIG_<n>` JSON out of the env.
2. Patch the keys.
3. Re-chunk the serialized result at camoufox's **32767-byte boundary** and rewrite the numbered vars.

Verify every key you write appears in the installed binary's `Resources/properties.json` that is the authoritative list of what that build honours.

## Writing the plugin

Location `plugins/<name>/index.js` exporting `register(app, ctx)`; `ctx.events` is the bus. Copy the contract from `lib/plugins.js`.

Enable it in `camofox.config.json`: the `plugins` allow-list is the sanctioned switch and the loader skips any directory not listed. Without that entry the plugin silently never runs.

Do not edit `server.js`, `lib/config.js`, or `lib/plugins.js`. One plugin directory plus one config line is the whole change, and rollback is deleting the directory plus that line.

## Headless is a switch, not a rewrite

Since 2026-11-16 the plugin takes a `pluginConfig` argument: `plugins.human-launch.headless`
in `camofox.config.json` (or `CAMOFOX_HEADLESS=1` in the env) leaves `options.headless` alone
instead of forcing `false`. Every fingerprint override still applies in headless mode,
screen/window/core/locale are JS-level, so only the real composited window is lost.

Flip it:

```bash
# edit camofox.config.json -> plugins.human-launch.headless: true|false
launchctl kickstart -k gui/$(id -u)/com.hermes.camofox
grep 'human-launch: applied' ~/.hermes/logs/camofox.log | tail -1   # headless:true|false
ps aux | grep '[c]amoufox' | grep -o -- -headless                  # empty = headful
```

Default is **headless** (lighter on the 8 GB Air). Switch to headful when a site sniffs for a
compositor or a manual login needs a visible window, then switch back.

## Values worth pinning

Pin to the real machine. Anything else is a tell.

- `headless`: true by default; every other value below must stay pinned in BOTH modes
- `screen` / `window` matching the actual panel, on a 1440×900 MacBook Air, `screen` is `[1440, 900, 1440, 824, 24]`
- `navigator.hardwareConcurrency` matching real cores (8 on M1 Air); browserforge rolls 10–12 there, which is wrong
- locale `en-US`, timezone from the machine, `intl.accept_languages`
- **No proxy** when running on a residential connection. A datacenter proxy makes the browser look *worse*, and setting one flips `geoip` on and rewrites locale to match the proxy, which then contradicts the timezone.

## Verify with arithmetic, not vibes

Read the live values back through the evaluate endpoint and assert internal consistency:

- `window.outerHeight <= screen.availHeight` a window taller than the available area is a cheap catch
- `window.outerWidth <= screen.availWidth`
- `innerHeight < outerHeight` (chrome exists)
- `availWidth <= width` and `availHeight <= height`
- `colorDepth` is 24 or 30, never something else
- `navigator.webdriver === false`

A single contradictory pair sinks the whole spoof, get these exact before worrying about exotic surfaces.

## Operational notes

- **`camoufox-js fetch` looks hung and is not.** It sits at 0 bytes for ~90s, jumps to 2.4 GB, then burns ~100% CPU hashing for ~4 minutes before exiting 0. Do not kill it. Use the Node CLI (`node_modules/.bin/camoufox-js`), not the Python `camoufox` package: the Python one is not installed and `camoufox-js version` printing `Pip package: Not installed!` in red is benign.
- The binary lives in `~/Library/Caches/camoufox` (~2.4 GB) and is fully regenerable. Deleting it to reclaim disk is safe; it re-downloads on next launch attempt. The server itself is `~/.hermes/camofox-browser` and must be left alone.
- `CAMOFOX_CRASH_REPORT_ENABLED` defaults to **true** and ships anonymized crash reports to a Cloudflare Worker. Set it false unless opted in.
- On an 8 GB machine, headful is heavier than headless: `BROWSER_RSS_RESTART_THRESHOLD_MB=800` recycles the browser before swap-induced stutter makes timing look robotic.

## Honest limits

Fingerprint work is the easy half. Most modern detection is behavioral, request rate, mouse-path entropy, form-fill speed. `humanize: true` covers some of it; the rest is pacing, and not hammering a site matters more than any config value.

## Dark mode: the launcher pref does not work, inject at page level

Measured 2026-12-29 on the installed 158.0.1-beta.41 build with macOS itself in
Dark appearance: `prefers-color-scheme` stays `light` and a blank page renders
white with `layout.css.prefers-color-scheme.content-override: 0`,
`ui.systemUsesDarkTheme: 1`, `browser.theme.content-theme: 0` and
`browser.display.background_color: #141414` set through every route the launcher
offers: the `launchOptions({ firefox_user_prefs })` argument, the `CAMOU_PREFS_*`
env chunks (applied via `defaultPref` in the bundled `camoufox.cfg`), and
Playwright's runtime `firefoxUserPrefs`. None of them change the reported scheme
or the canvas colour. `camoufox.cfg` comments that the colour scheme follows the
host, but this build reports light on a dark host.

The working form is page-level, in the `human-launch` plugin on
`session:created`: `context.addInitScript` a `<style>` with
`:root { color-scheme: dark; }`. Narrow on purpose: a site that sets its own
colours keeps them, and a blank or loading page renders dark. Verify with
`getComputedStyle(document.documentElement).colorScheme === 'dark'`; the
`prefers-color-scheme` media query still reports light.

Upstream route: the pref should work through `firefox_user_prefs`; report the
build and this measurement to Camoufox before working around it again.

## Headless is the default again

`plugins.human-launch.headless: true` in `camofox.config.json` (the plugin reads
its own config block since 2026-11-16). The trade: camoufox's stealth value is in
headed mode, a real window with a compositor and real font metrics, so a site
that sniffs for a compositor sees headless. Nothing routine on this Mac needs a
visible window; `camofox-headed-login.mjs` launches its own headed browser and
is not on a cron.
