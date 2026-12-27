# uWSGI + asyncio apps under launchd: the lazy-apps requirement

Verified 2026-08-05 while wrapping SearXNG (uwsgi 2.0.31, Python 3.11, macOS).

## Symptom

Service starts and binds; `/` responds. But every outbound request from the
app hangs or times out — SearXNG reported "engine timeout" for ALL engines
(wikipedia, duckduckgo, google cse, startpage, brave) ~4s in, and the
request eventually died at the uwsgi harakiri limit (connection reset,
curl HTTP 000 with empty body).

## Root cause

uWSGI loads the application in the master process, then `fork()`s workers.
asyncio/httpx state (event loop plumbing, connection pools) inherited
across fork is broken — the forked workers cannot perform outbound I/O.

## Fix

```ini
[uwsgi]
master = true
lazy-apps = true   # load the app in EACH worker AFTER fork
```

The official SearXNG uwsgi template includes `lazy-apps = true` — treat a
uwsgi.ini for any asyncio-based Python app as incomplete without it.

## Isolation technique

When a wrapped service misbehaves, run the app under its own dev server
first (`searxng-run` for SearXNG) — the same app answered in <1s there,
proving the failure was deployment-level (uwsgi), not app-level. This
separates "my config is wrong" from "the software is broken" in one step.
