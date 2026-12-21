# Models & providers: aliases, pipe switching, fact verification

DeepSeek alias retirement, native ⇄ OpenRouter moves, and how to prove a model/provider claim.
Procedure, price/runway rules and the verification receipt for routing live in the
`hermes-model-routing` skill.

## Model Aliases (DeepSeek)

`deepseek-chat` and `deepseek-reasoner` retired 2026-07-24. Native-API names as of 2026-09-14: only **`deepseek-flash`** and **`deepseek-v4-pro`** are accepted (the API's own 400 text lists them). `deepseek-v4-flash` and `deepseek-v4.1-flash-expires-on-0910` still silently reroute to `deepseek-flash`; bare `deepseek-v4.1-flash` hard-fails. Pin `deepseek-flash` everywhere. Probe model IDs with a max_tokens=2 chat completion — `/models` lists only the accepted set.

**Version-to-ID mapping when moving between pipes.** Native `deepseek-flash` IS DeepSeek-V4.1-Flash,
so its OpenRouter same-version equivalent is `deepseek/deepseek-v4.1-flash` (native `deepseek-v4-pro`
↔ `deepseek/deepseek-v4-pro-0813`). Re-point the alias map and the fallback chain together, and
keep them version-matched — procedure, price/runway rules and the verification receipt live in
`hermes-model-routing`.

### Switching the pipe (native ⇄ OpenRouter) — verified 2026-10-13

- **Edit config with `hermes config set`, never the `patch` tool** — Hermes refuses
  agent writes to a config.yaml ("security-sensitive configuration"). Dotted paths
  work, list indices included: `model.provider`, `model.default`,
  `model.aliases.<alias>`, `fallback_providers.0.provider|model`. Timestamped backup
  of each config first, and remember the profile file may have NO `model:` block at
  all (it inherited the main one) — setting it there pins that profile explicitly.
- **Verify with a one-shot, never a config read**:
  `hermes [-p <profile>] -z "reply OK" --usage-file /tmp/u.json`, then read
  `model` / `provider` / `completed` out of the receipt. A config read proves intent;
  the receipt proves the call left on that provider (and shows if a fallback served it).
- **Same version ≠ same price.** For DeepSeek V4.1-Flash, OpenRouter's flat
  $0.30/$1.20 in/out equals native *peak* rates 24/7; native off-peak is $0.15/$0.60.
  The switch buys a funded pool, not cheaper tokens — present it that way instead of
  implying a saving.
- **Existing sessions keep a stuck model pin.** Changing the profile default does not
  move an already-created chat: its session row stores `model`/`model_provider` and
  restores them on resume. New chats get the new default; a resumed chat needs its
  pin updated. Read the sidecar (`~/.hermes/webui/sessions/<id>.json`) before telling
  the user a chat is on the new provider.
- **The running gateway keeps the old config and the agent cannot restart it.** Both
  routes are blocked by design — the terminal guard ("cannot restart the gateway from
  inside the gateway process") and the cron guard (#30719, SIGTERM-respawn loops).
  Hand the user `hermes gateway restart` from a shell outside the gateway. Fresh
  one-shot processes already read the new config, so verification never needs it.
- **A `${env:NAME}` ref can warn "not set" and still work.** `_env_ref_lookup` reads
  `os.environ` outside a secret scope, so a single-profile CLI run warns even when the
  value lives in that profile's `.env`. Confirm with a real tool call before calling
  the credential broken.

## Verifying model/provider facts (names, prices, routing)

- **Probe the live endpoint, not just the docs.** The authoritative set of
  accepted model names is what the API accepts: `/models` for the list, a
  2-token completion when ambiguous. Docs can describe a model the endpoint
  400s on, and retired names may silently reroute instead of failing — both
  produce wrong advice if you trust prose.
- **Pricing/spec numbers live in HTML tables that markdown extraction drops.**
  The extracted page looks complete with the table simply missing. For any
  cost/limit claim, `curl -s <url> -o /tmp/page.html` and parse the
  `<tr>`/`<td>` rows in python; put the parsed numbers in the answer.
- **Read the local vendored docs source** (`~/.hermes/hermes-agent/website/docs/**`)
  before fetching the rendered site — it's complete and matches the installed
  build, where the web page may be truncated or split.
- **Expect official pages to disagree** (release note: "being retired, calls
  route to Y" vs changelog: "service continues, billing unchanged"). Answer
  with the reconciliation that survives both readings ("the name keeps
  working; requests served by Y at its rates until the successor ships") — a
  hedged correct answer beats over-claiming a retirement that didn't happen.
