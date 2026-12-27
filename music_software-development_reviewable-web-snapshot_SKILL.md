---
name: reviewable-web-snapshot
description: Use when a local web app needs a file-based review snapshot.
version: 1.0.0
author: music
license: MIT
metadata:
  hermes:
    tags: [review, snapshot, frontend, browser]
    related_skills: [hermes-desktop-plugins, gui-harness-speed]
---

# Reviewable snapshots of a served page

## When to Use

- A review card or hand-off needs a page as a **file**, not a URL, and the page fetches JSON from
  its own API.
- The user should mark a design or draft that must still render after the dev server stops.
- A served mockup has to be shown outside the machine that serves it.

A review card needs **files**, not a URL: the user marks a page that keeps existing after the
dev server is gone. For a front end that fetches JSON from its own API, the page is dead weight
once the server stops.

## The recipe

1. **Inline the assets.** Replace `<link rel="stylesheet" href="x.css">` with `<style>` and
   `<script type="module" src="x.js"></script>` with an inline `<script type="module">`. The
   page then carries its own look and behaviour.
2. **Embed the API payloads.** Dump each response the page fetches at rest (`/api/bundle`, and
   the peaks/summary rows for whatever is selected on first paint) into a `<script>` in `<head>`
   as `window.__DATA__ = {...};` with `json.dumps(...)` — `ensure_ascii=True` keeps it ASCII and
   safe inside a script tag.
3. **Shim `fetch`** in the same script, before the module runs:
   `window.fetch = async (u, o) => { ... match on the URL, return new Response(JSON.stringify(...)) ... return realFetch(u, o); }`.
   Use `indexOf`/`split`, not regex literals — backslashes are the one thing that reliably gets
   mangled when the generator is written through a string-heavy tool.
4. **Keep a `<base href="http://127.0.0.1:PORT/">`** so media (`<audio>`, images) still resolve
   against the live server while it is up. The page then looks right either way: data from the
   embed, audio from the server if it is running.
5. **Name the tradeoff on the page or in the report** — a snapshot is data frozen at one moment;
   interactions that write back do nothing.

## Verifying it

- Serve the snapshot directory with `python3 -m http.server <free port>` — `file://` is often
  blocked in the browser tool.
- **Do not trust `typeof window.__DATA__` from the browser console.** In this setup the console
  evaluates in an isolated world: DOM queries work, page-defined globals read as `undefined`, and
  a working shim looks broken. Write a marker onto the DOM instead
  (`document.documentElement.dataset.shim = '1'`) and query that; the DOM is shared.
- The real proof is a server log: serve the snapshot, load it, and confirm the only requests are
  for the snapshot itself — no `/api/...` hits. That is the shim doing its job.

## Pitfalls

- Inlining a module script keeps `import` working only if every import is inline too; a page with
  real imports needs its modules concatenated or the imports left as relative paths next to the
  snapshot file.
- A shim that silently fails leaves the page fetching the live server, so it *looks* correct and
  is not. Always check for the marker or the log.
