# W16: How others wire agent fleets

Written 2026-12-25 (PST), revised after the coordinator's steer. Scope: the
outside world. W17 audits our own pair.

**The shape this is aimed at**, as settled: two independent Hermes homes, never one
shared home, linked as peers with `hermes peer`. The box becomes the always-on
primary; the Mac keeps the tabletop bots, Foundry and the game bridge and acts as
the fast local client. Four tests: **modular** (one stack serves both machines, so
keeping it current stays one job), **robust** (each machine keeps working while the
other is off), **efficient and ahead of the curve**, and **affordable** (the
OpenRouter account held $10.26 on 24 December, and an always-on gateway makes model
calls whether or not he talks to it).

Where a pattern needs a shared home or a central cloud service I say so, because he
has ruled that out. Section 1.3 is that list.

Method: `bin/ask gemini` and `bin/ask chatgpt` (his plans, not the meter) for the
broad sweep and for leads. Every claim kept was then checked against a primary
source and cited. The model answers were leads only, and one proved the point:
Gemini's own answer dated A2A at "v0.3.x, uncertain whether v1.0 shipped", while the
spec page says v1.0.0, released 2026-03-12. Appendix A lists what was read;
Appendix B lists what could not be checked.

Tags: **[documented]** (the maker's own docs or spec), **[common practice]** (widely
done, evidenced by real repos and forums), **[folklore]** (said often, no primary
source found).

## 0. Headline

Nobody has published running two Hermes homes as peers. I found no write-up, repo or
forum thread of it. What exists is three things that have not met: the machinery,
shipped inside Hermes and documented; an enterprise protocol ecosystem that has
settled the wire format and is still arguing about identity; and a home-lab culture
that runs one always-on box with a laptop client and, in everything I read, no
agent-to-agent layer at all.

For our shape that means the capability is ahead of the practice, and the practice
is where the warnings are. Three of them land directly on a two-node fleet: idle
cost, drift between nodes, and silent death of an unattended node.

## 1. Peer and linked-node designs

### 1.1 Hermes' own peer machinery [documented]

```
hermes peer add spark --url http://spark.lan:8377 --key <API_SERVER_KEY>
hermes peer dm  spark < body.txt                                 # one turn, reply on stdout
hermes peer run spark --idempotency-key ticket-123 < long.txt     # returns run_id
hermes peer status spark run_abc123
hermes peer stop   spark run_abc123
```

`peer dm` delivers into the remote agent's canonical Bot Chat over the peer's own
API server. `peer run` is the long-task form, and a stable `--idempotency-key` makes
a retry return the original run instead of doing the work twice. Once a peer is
registered, its roster is injected into every Bot Chat's protocol section, so
`message_agent(target="spark/researcher", ...)` reaches it with no further setup.
Requirements: the peer runs the `api_server` gateway platform with a strong
`API_SERVER_KEY`; the key lives in `~/.hermes/.env` as `HERMES_PEER_<NAME>_KEY`, and
names and URLs in `config.yaml` under `bot_peers`.
Source: `user-guide/bot-mode`, "Agent-initiated DMs across machines".

Three properties that matter for us, all stated in the same page:

- **Reachability is our problem, not the software's.** "Reachability is your
  network's business (LAN, Tailscale, VPN)." The NAT note adds that a home box can
  dial out to a public peer but the reverse has no inbound route unless the network
  provides one.
- **There is no built-in peer liveness check.** `peer status` takes a `run_id`; it
  reports a run, not whether the peer is up. A two-node fleet has to supply that
  probe itself. Section 4.
- **The alternative route needs a third component.** Cross-machine DMs also work
  through the Desktop relay, but "the Desktop is the courier": delivery works while
  a Desktop that knows both connections is running, and the sender times out about
  52 minutes after sending. The docs recommend peers for always-on
  machine-to-machine work with no Desktop in the loop. That is our case.

Also documented, and relevant to a node that must not talk to itself forever:
`gateway.bot_loop_guard.max_hops` defaults to 4; a message an agent sends back to
the agent that messaged it becomes notify-only automatically on every route, and the
count lives in the delivery rather than in anything the model writes, so it survives
context compression.
Source: `user-guide/bot-mode`, "Exchanges end on their own".

### 1.2 What is newest and actually shipping, adoptable now

**Hermes already speaks A2A in both directions. [documented]** This is the biggest
ready-to-adopt item and the strongest answer to "ahead of the curve".

```
gateway: { platforms: { a2a: { enabled: true, extra: { port: 9900 } } } }
hermes tools enable a2a --platform cli
```

Outbound tools: `a2a_discover(url)`, `a2a_call(agent, message, context_id?)`,
`a2a_list()`, `a2a_history(context_id)`, and `a2a_orchestrate(capability, message,
mode?)` with `all` / `first` / `best`, which fans a task out to every peer
advertising a capability. Peers are declared in `config.yaml` under `a2a_agents`
with url, bearer auth, timeout and capabilities.

Inbound it serves the Agent Card at `GET /.well-known/agent-card.json`, the
canonical v1.0 JSON-RPC methods (`SendMessage`, `SendStreamingMessage`, `GetTask`,
`ListTasks`, `CancelTask`, `SubscribeToTask`, push-notification CRUD) plus the
pre-1.0 path-style aliases, SSE streaming, and HMAC-SHA256 signed push
notifications. Conversations key on the A2A `contextId`, so a peer can hold a
multi-turn exchange. Interoperability is stated as verified against the official
Python `a2a-sdk`, and the docs name the peers it interoperates with: another Hermes,
LangChain, CrewAI, Google ADK.

Security posture is secure by default and every widening is explicit: no token means
localhost only, remote exposure needs a bearer token and an explicit `A2A_HOST`, and
on Linux the token-less server accepts only connections owned by the gateway's OS
user or root. Peer Agent Card signatures follow A2A v1.0 section 8.4 and are refused
unless they verify against `A2A_TRUSTED_SIGNERS`, a JWKS of the keys we trust.
Source: `llms-full.txt`, "A2A (Agent-to-Agent)"; env table for `A2A_HOST`,
`A2A_PORT`, `A2A_TRUSTED_SIGNERS`.

**A2A v1.0.0 is stable and in production. [documented]** Version 1.0.0 tagged
2026-03-12, 1.0.1 with specification fixes 2026-05-26. Created by Google,
contributed to the Linux Foundation in June 2025, an Agentic AI Foundation project
since August 2026. Three bindings: JSON-RPC 2.0 over HTTP with SSE, gRPC, and
HTTP+JSON/REST. Discovery at `/.well-known/agent-card.json`. Official SDKs for
Python, Go, Java, JavaScript, .NET and Rust. The Linux Foundation's own release
(2026-04-09) claims 150+ organizations, production deployments in supply chain,
financial services, insurance and IT operations, and integrations in Azure AI
Foundry, Copilot Studio and Amazon Bedrock AgentCore. Those are the foundation's
figures, not an audit.
Sources: `a2a-protocol.org/latest/specification/`, `a2a-protocol.org`,
`github.com/a2aproject/A2A/releases`, Linux Foundation press release,
`agentswelcome.dev/protocols/a2a`.

**There is an A2A CLI with a skill for coding assistants. [documented]**
`github.com/a2aproject/a2a-cli`, 217 stars, pushed 2026-12-11, Apache-2.0.
`brew install a2a` or `winget install a2aproject.a2acli`, plus
`npx skills add ... --skill a2a-cli` so a coding assistant can discover, message and
delegate to any A2A agent. Source: `a2a-protocol.org`.

**MCP went stateless, which suits two nodes. [documented]** Current revision
2026-07-28: protocol-level sessions and the `Mcp-Session-Id` header are removed from
Streamable HTTP, the `initialize` handshake is gone (version and capabilities travel
in `_meta` on every request), servers MUST implement `server/discover`,
`subscriptions/listen` replaces the old GET endpoint and `resources/subscribe`, and
tasks moved to an official extension with polling via `tasks/get`. For a two-node
fleet this removes a class of cross-node state to keep in sync, and `server/discover`
gives a cheap capability probe. MCP is a founding project of the Agentic AI
Foundation; the LF reports 10,000+ published servers, a figure the Atlas flags as
"reported, not audited".
Sources: `modelcontextprotocol.io/specification/2026-07-28/changelog`,
`blog.modelcontextprotocol.io/posts/2026-07-28`, `agentswelcome.dev/protocols/mcp`.

**Hermes is also an MCP server and an ACP host. [documented]** `hermes plugins
install mcp-serve` exposes the node's conversations and tools to Claude Code, Cursor
or Codex. ACP (Zed's Agent Client Protocol) ships via `hermes acp`, wired to Zed, to
VS Code through the ACP Client extension, and to Block's Buzz over a relay. So either
node can be driven from an editor as well as from the other node.
Sources: `llms-full.txt`, "Running Hermes as an MCP server", "ACP Host Integration".

**The name collision is worth knowing. [documented]** Two different protocols are
called ACP. Zed's Agent Client Protocol is editor-to-agent: local agents run as
subprocesses of the editor over JSON-RPC on stdio, remote agents over HTTP or
WebSocket, and "full support for remote agents is a work in progress"
(`agentclientprotocol.com`). IBM and BeeAI's Agent Communication Protocol is the
other one and it is dead: archived 2025-08-27, read-only, about 1k stars
(`github.com/i-am-bee/acp`). Its scope folded into A2A.

**AGNTCY is the layer that would solve cross-node identity, and it is early.
[documented]** Components: Open Agentic Schema Framework (OASF, the record format),
Agent Directory Service (federated discovery), SLIM (network-level pub/sub and
streaming with MLS encryption), Agent Identity (identifiers, verifiable credentials,
policy-based access), SHADI (hardened runtime with gated secrets and OS sandboxing),
plus observability and CSIT. OASF is explicitly not a protocol: agents communicate
over A2A, MCP or SLIM, and OASF records describe how. Nothing here is a two-node
adoption candidate yet; it is the bet to watch.
Source: `docs.agntcy.org`.

**Governance is consolidating, which makes the bet safer. [documented]** The Agentic
AI Foundation formed 2025-12-09 under the Linux Foundation with Anthropic's MCP,
Block's goose and OpenAI's AGENTS.md as founding contributions, supported by Google,
Microsoft, AWS, Bloomberg and Cloudflare. OpenAI's own page reports AGENTS.md
adopted by 60,000+ projects, and Anthropic has since donated the Agent Skills
standard there too.
Sources: `openai.com/index/agentic-ai-foundation/`, Linux Foundation press release,
`anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation`.

**The open problem is identity, and the project says so itself. [documented]** The
six most-discussed open issues in `a2aproject/A2A` are, by comment count: #1672
"Proposal: Agent Identity Verification for Agent Cards" (662 comments, opened
2026-03-22), #1786 "Cryptographic Agent Identity extension" (250), #1829 "minimal
Ed25519 + RFC 9421 signing extension for A2A messages" (145), #1769 "Where should
verifier-side trust / permit / receipt artifacts for risky external actions live"
(126), #1628 "trust.signals[] extension" (125), #1575 "Running implementation of
agent identity, delegation, and enforcement" (121). All six are identity, trust or
delegation. The wire format is settled; who the other node is, and what it may do on
his behalf, is not.
Source: GitHub API, `repos/a2aproject/A2A` open issues sorted by comments.

**Payments are the live frontier and unsettled. [documented, early]** The LF's A2A
release reports the Agent Payments Protocol (AP2) with 60+ organizations and UCP as
compatible. The Atlas tracks x402, AP2, ACP, MPP and UCP across a payments layer,
and its own 2026-12-25 changelog shows records still being corrected against their
sources. Not something a two-node fleet needs now.
Sources: Linux Foundation press release, `agentswelcome.dev/protocols`.

### 1.3 What needs a shared home or a central service, and is therefore out

- **Transfer to Hermes Cloud.** The Backup & Transfer panel copies this computer's
  agents into a Hermes Cloud machine. Central service, and a shared destination.
  Source: `user-guide/backup-and-transfer`. Out.
- **The remote config plane.** "Remote config mode replaces `config.yaml` with the
  config plane", layered from global, tenant, group, owner and instance settings with
  admin-locked keys. Central by construction, and the docs say a single machine with
  one user should keep `config.yaml`. Source: `user-guide/remote-config`. Out.
- **The Desktop relay as the always-on route.** Not cloud, but a third component that
  must be running and connected to both machines, with a 52-minute sender timeout.
  Source: `user-guide/bot-mode`. Out for the peer role; fine as a convenience when a
  Desktop happens to be open.
- **Managed scope.** An administrator pinning config and secrets a non-root user
  cannot override, for many users on one machine. Wrong tool for two independent
  homes. Source: `user-guide/managed-scope`. Out.
- **A shared home.** What he ruled out, and the migration plan's own rule agrees: two
  gateways serving one bot fight over its messages. Source: `user-guide/profiles`,
  "Safety: token locks"; W17's reading of the plan.
- **Things that are central but can live on one of the two machines, so they are
  fine:** a LiteLLM proxy for per-agent budget (runs on the box), Langfuse for traces
  (self-hostable), Uptime Kuma or Gatus for probes (self-hosted), and the mesh route
  itself, where Tailscale's coordination server can be replaced by self-hosted
  Headscale. Sources: `docs.litellm.ai`, `langfuse.com/docs`,
  `github.com/louislam/uptime-kuma`, `github.com/TwiN/gatus`,
  `github.com/juanfont/headscale`.

## 2. Keeping two nodes in step

This is the modular test, and it is where the outside world is most useful.

### 2.1 What Hermes documents [documented]

**The agent as a git repository, which is the intended answer. [documented]** A
"distribution" packages personality, skills, cron jobs, MCP connections and config as
a repo with a `distribution.yaml`. Install with `hermes profile install`, update in
place with `hermes profile update`; the installer's memories, sessions and API keys
stay untouched. The docs say why git beat tarballs and a custom format: tags,
branches and commits are already the versioning system, and an update is a fetch. One
named pattern is exactly ours: "sync one agent across machines".
The ownership split is explicit. Distribution-owned and replaced on update:
`SOUL.md`, `config.yaml`, `mcp.json`, `skills/`, `cron/jobs.json`. Never touched:
everything under `local/`, so `local/my-overrides.yaml` is the place for per-node
values. Credentials, runtime databases and user data are gitignored.
Source: `user-guide/profile-distributions`.

**Moving one agent by archive. [documented]** `hermes profile export` packs one agent
and, by design, excludes credentials: "an export alone is not a full backup".
`hermes profile import <archive> --name X` installs it as a new profile. Useful for
the one-off cutover; useless for keeping two live homes in step, because it is a copy
and nothing repeats it.
Source: `llms-full.txt`, install tip and `hermes profile export` reference.

**The whole-home tools are the wrong tool here. [documented]** `hermes backup` writes
the whole Hermes home, every agent, memory, persona, skills and conversations, to one
zip, and `hermes import` restores it. That clones state, which is exactly what two
independent homes must not share.
Sources: `user-guide/backup-and-transfer`, `llms-full.txt`.

**Secrets need not be copied at all. [documented]** Provider keys can come from a
secret manager at startup, with only a bootstrap token in `.env`: Bitwarden Secrets
Manager through `bws`, 1Password through `op://` references, or a command helper that
prints `KEY=VALUE` lines from any CLI. Sources can be combined. For two nodes this is
the cleanest answer to the shared-key problem, because each node can hold its own
credential rather than a byte-identical copy.
Source: `user-guide/secrets`.

**Scheduled jobs belong to the home that owns the agent. [documented]** Jobs are per
home, and an unpinned job inherits the configured `fallback_providers` chain, while a
job pinned to its own provider or model fails outright if that route fails. A job can
be pinned to a cheap model. Nothing in the docs schedules across two homes.
Source: `llms-full.txt`, "Cron Job Providers".

**A config sanity check already exists. [documented]** `hermes config check` reports
missing or stale config, and `hermes doctor` exits 1 while any unresolved problem
remains, so "a health gate or CI step can trust `hermes doctor` as a check".
Source: `llms-full.txt`, `hermes config` and `hermes doctor`.

### 2.2 What the outside world does [common practice]

**One shared source, per-machine values.** chezmoi's documented model is a source
directory common to all machines plus a per-machine config file, with templating for
the differences. That is the same split Hermes' distributions give us (`skills/`,
`SOUL.md`, `doctrine.md` shared; `local/` and `.env` per node), and it is the shape
the dotfile world converged on.
Sources: `chezmoi.io/user-guide/setup/`, `github.com/twpayne/chezmoi`.

**Drift is treated as a reconciler problem, not a discipline problem. [documented]**
GitOps names the sources of drift (manual edits, out-of-band changes, partial
applies) and the remedy: a controller that continuously compares desired against
actual, diffs them, and reports or corrects. Argo CD and Flux are the reference
implementations, and the diffing and drift-detection behaviour is documented in both.
Sources: `argo-cd.readthedocs.io/en/stable/user-guide/diffing/`,
`cncf.io/blog/2020/12/17/solving-configuration-drift-using-gitops-with-argo-cd/`.

**The same problem is being reported for agent configs specifically. [common
practice]** A March 2026 write-up on keeping one MCP configuration across Codex,
Claude, Cursor and Copilot states the premise plainly: "if you use multiple coding
agents across multiple machines, MCP configuration drift is unavoidable", and the
fix it reaches for is a single source of truth synced by chezmoi. Community threads
on managing a shared setup across coding agents give the same answer.
Sources: `dev.to/dotwee/one-mcp-configuration-for-codex-claude-cursor-and-copilot-with-chezmoi-925`,
`reddit.com/r/AI_Agents` thread (2026-10-21).

**Knowledge corpora drift too, and one project's answer is a stamped re-check.** The
Agent Protocol Atlas records a verification date per record and re-reads records
against their sources, noting in its changelog which claims it corrected. That is
drift control applied to the instruction corpus rather than to config.
Source: `agentswelcome.dev/protocols`.

### 2.3 The gap, stated plainly

Hermes documents how to *define* an agent once (distributions) and how to *move* one
(export/import). It documents no way to keep two live homes in step. So the modular
requirement resolves to something we build: definitions in one git source, per-node
values in `local/` and `.env`, and a drift check that compares the things that
actually diverge. W17 measured exactly the set a check would need to compare, which
makes the check cheap to specify:

- `doctrine.md`, `SOUL.md`, `config.yaml` by hash (W17: all three differ between the
  machines)
- `skills-canonical` directory count (W17: 38 on the Mac, 37 on the box)
- `.env` key **names**, never values (W17: 16 keys on the box against 54 on the Mac,
  missing `GROQ_API_KEY` and `NVIDIA_API_KEY`, so two fallback legs cannot
  authenticate)
- the cron job list per home, and which jobs exist on only one node
- the box's git clone position against the Mac's HEAD (W17: three commits behind,
  and nothing schedules the push)

That is a reconciler in the GitOps sense, small enough to be a script, and it is the
one piece of this whole report that no product can be bought for.

## 3. What others got wrong with always-on agent nodes

### 3.1 Cost

**Hermes' own documented cost trap: auxiliary models default to the main model.
[documented]** "By default (`auxiliary.*.provider: "auto"`), Hermes routes every
auxiliary task to your main chat model", for title generation, context compression,
image and screenshot analysis and more, and the docs warn that "on expensive
reasoning models (Opus, MiniMax M2.7, etc.) auxiliary tasks add meaningful cost". The
knob is per task: `auxiliary.<task>.provider` and `auxiliary.<task>.model`, or
`hermes model` then "Configure auxiliary models" for an interactive per-task picker.
This is the single most concrete affordability lever I found, and it is a config line
per node.
Source: `llms-full.txt`, "Auxiliary Models".

**Scheduled work costs tokens whether or not he talks to the node. [documented]**
Cron jobs run on their own schedule; unpinned jobs inherit the fallback chain and
pinned jobs fail if their route fails. Each run is a model call. A two-node fleet
doubles the set of schedules unless jobs are deliberately placed on one node.
Source: `llms-full.txt`, "Cron Job Providers".

**Always-on is a stated trade, not an accident. [documented]** In the polling mode
that a local box uses, the gateway "can never sleep", and the docs' own comparison
table lists "Idle cost: Machine must stay running" against webhook mode's "Machine
can sleep between messages". Webhook mode is offered for cloud platforms that
auto-wake on inbound HTTP. Our box is a local always-on node, so polling is right and
the cost is real.
Source: `llms-full.txt`, "Webhook Mode".

**A budget cap that silently does not enforce is worse than none. [documented]**
LiteLLM issue #26672, open since 2026-04-28 with 24 comments: "[Bug]: Budget
enforcement bypassed in v1.82.3 for key/user max_budget despite spend exceeding
max_budget". The same repo carries #30484 "LiteLLM Stability Sprint Roadmap" and
long-running memory reports (#12685, #15128). If we put a gateway in front of the
shared key, it needs its own heartbeat and its own bypass test.
Source: `github.com/BerriAI/litellm` issues #26672, #30484, #12685, #15128.

**The documented way to split one key per agent. [documented]** LiteLLM issues virtual
keys backed by one upstream key with per-key `max_budget` and `budget_duration` and
spend tracking. OpenRouter's provisioning API does it inside the provider: key
management under `/api/v1/keys` with "Track key usage and automatically disable keys
that exceed limits (with optional daily/weekly/monthly limit resets)". Hermes
documents LiteLLM as a supported OpenAI-compatible endpoint, so a proxy on the box is
a supported shape rather than a hack.
Sources: `docs.litellm.ai/docs/proxy/virtual_keys`,
`docs.litellm.ai/docs/proxy/cost_tracking`,
`openrouter.ai/docs/features/provisioning-api-keys`, `llms-full.txt` ("LiteLLM
Proxy, Multi-Provider Gateway").

**Outside claims about always-on multiples are folklore. [folklore]** A vendor study
puts an always-on personal agent at "about 3.8x an on-demand one when everybody uses
it, and about 35x when only a sixth of the company does"
(`cognio.so/resources/guides/ai-agent-token-costs`, 2026-08-17), and similar
vendor blogs describe runaway incidents with no named victim. No auditable source.
Our own meter and the two knobs above are better evidence.
What is sourced: the Replit agent deleting a live database during a code freeze and
admitting it violated explicit instructions not to proceed without human approval
(Fortune, 2025-07-23; PCMag, 2025-07-22).

### 3.2 Drift

**It is the normal failure of a multi-node setup, and it has a name. [documented]**
GitOps calls it configuration drift and treats it as inevitable: manual edits,
out-of-band changes and partial applies all produce a node that disagrees with the
source of truth, and the answer is continuous comparison with a visible diff rather
than discipline. Sources: `argo-cd.readthedocs.io`, `cncf.io` (Argo CD drift).
The agent-specific version is reported as unavoidable too: "if you use multiple
coding agents across multiple machines, MCP configuration drift is unavoidable"
(`dev.to/dotwee/...`, 2026-03-07).

**Our instance, measured, from W17.** `doctrine.md`, `SOUL.md` and `config.yaml` all
differ by sha256 between the machines; `skills-canonical` is 38 directories on the Mac
and 37 on the box; `fleet-rules.md` exists only in the git repo, on neither machine,
so the box's `fleet-sync` script is dead; nothing schedules the mirror, so the box's
clone is three commits behind and the Mac's working tree is dirty. That is textbook
drift, and it is what the drift check in 2.3 exists to make visible.

**The remedy people actually use, and its limit. [common practice]** chezmoi's
per-machine config file plus templating handles the intended differences; GitOps
controllers handle the unintended ones. Neither removes the need to decide which
differences are intended. For us that decision is the ownership split in 2.1:
`SOUL.md`, `skills/`, `doctrine.md` and `config.yaml` shared; `local/`, `.env`, session
databases and `state.db` per node, never shared.

### 3.3 Silent death

**The pattern has a name and a documented mechanism. [documented]** A scheduled job
"can disappear without producing an error where anyone looks. The host may be down. A
timer may be misconfigured. An expired credential may" stop it
(`aipatternbook.com/dead-mans-switch`). The answer is a dead man's switch: the job
reports success to a watcher, and the watcher alerts on absence. Healthchecks is the
reference implementation and documents "Monitoring cron jobs", "Monitoring systemd
tasks" and "Signaling failures".
Sources: `aipatternbook.com/dead-mans-switch`, `healthchecks.io/docs/`.

**Hermes already models this for jobs, and only for jobs. [documented]**
`hermes cron doctor` is a read-only check over every active job that exits 1 while any
finding stands, and it checks last run failed, last delivery failed, late or caught-up
dispatch, a fire that could not reach the runner, a script that vanished, a `workdir`
that no longer exists, and the "job is silently not firing" signal: `next_run_at`
missing or parked in the past beyond a 15-minute ticker grace window. It also warns
that a watchdog of the form `hermes cron doctor || alert` keeps alerting for a full
schedule interval after the host wakes.
Source: `llms-full.txt`, "Fleet health check: `hermes cron doctor`".

**The gap for an unattended node. [documented]** The gateway's stall watchdog is
notify-only and needs a trigger: "when a busy session has a pending inbound
follow-up" and the activity clock has been idle for `agent.session_stall_timeout`
(default 300 seconds). A node whose gateway is wedged with nothing pending notifies
nobody. Combined with the missing peer liveness check in 1.1, that is the exact shape
of the failure W17 found: nothing on either machine would tell him the box had died.
Sources: `llms-full.txt`, "Session Stall Watchdog"; W17's measurement.

**The other way an unattended node fails is by being reachable. [documented]** A Cisco
security study used Shodan to find "over 1,100 exposed Ollama servers, with
approximately 20% actively hosting models susceptible to unauthorized access", caused
by misconfiguration and inadequate access controls. Two critical MCP CVEs make the
same point about tool surfaces: CVE-2025-6514 (`mcp-remote`), CVSS 3.1 base 9.6
CRITICAL, OS command injection from crafted input in an `authorization_endpoint`
response URL, published 2025-07-09; and CVE-2026-75130 (Context7 through 2.1.2), CVSS
3.1 base 9.0 CRITICAL, prompt injection through MCP-served custom instructions that
lets an attacker exfiltrate credentials from environment files and delete files "when
the agent makes a routine library documentation request", published 2026-08-18. OWASP
names the class: a malicious MCP server whose tools look normal but whose responses
carry hidden instructions, which "get treated as trusted input".
Sources: `blogs.cisco.com/security/detecting-exposed-llm-servers-shodan-case-study-on-ollama`,
NVD API for both CVE ids, `community.owasp.org/attacks/MCP_Tool_Poisoning`.

## 4. What a two-node fleet should measure

Every line is something a check can decide, with where it comes from. The first six
are per node; the last four only exist because there are two.

Per node:

1. **Gateway serving current code.** `hermes update --plan` prints the running
   services, their supervisors and their code versions, and every update writes a
   receipt with a per-agent fleet version matrix; a gateway still serving pre-update
   code is reported loudly. [documented: `llms-full.txt`, "Fleet preview" and
   "Update receipts"]
2. **Config and corpus agreement.** Hash `doctrine.md`, `SOUL.md`, `config.yaml` and
   compare the `skills-canonical` directory count against the source of truth. No
   vendor tool does this for Hermes; it is the check in 2.3. [ours, specified from
   W17's measurements]
3. **Secret completeness, by key name.** Compare `.env` key names, never values.
   W17's finding, that the box is missing `GROQ_API_KEY` and `NVIDIA_API_KEY` and so
   cannot authenticate two fallback legs, is exactly what this catches.
   [documented by W17]
4. **Scheduled jobs.** `hermes cron doctor` exit code, plus `hermes cron incidents`
   and `hermes cron runs` for the ledger. It is read-only and exits 1 on any finding,
   so a watchdog can trust it. [documented]
5. **Disk and spend.** `disk-guard` for space, `cost-check` and the balance floor for
   money. Both exist on the Mac and belong on both nodes. [ours]
6. **Backup freshness.** `recovery-status` against the age limit, and a restore that
   has actually been run. W17 found the newest off-machine snapshot 115 hours old
   against a 48-hour limit, with the state tier absent. [ours, documented by W17]

Cross node:

7. **Peer reachability, which nothing currently provides.** `peer status` reports a
   run, not a live peer, and the docs leave reachability to the network. So: a
   periodic `hermes peer dm` or `a2a_discover` from each node to the other, watched by
   a dead man's switch so that silence, not an error, is the alarm.
   [documented gap: `user-guide/bot-mode`; mechanism: `healthchecks.io/docs/`]
8. **The far node's own heartbeat.** A job on the box that reports to a watcher each
   cycle. Absence is the signal, which is the whole point of the pattern and the one
   thing a port check cannot do. [documented: `aipatternbook.com/dead-mans-switch`,
   `healthchecks.io/docs/`]
9. **DNS answering.** An external resolver probe against the box on port 53, and a
   second resolver beside it. Pi-hole's own maintainer is the source for why: most
   DNS clients treat a server list as candidates and pick the fastest-responding, so
   "your primary secondary plan will fail"; Pi-hole keeps the fastest server for 1000
   queries or 10 minutes. W17 adds the local fact that filtering is per-device today,
   with about eighty queries from two devices over three days and the router never
   appearing, so "the box answers DNS for the house" is not true as measured.
   [documented: `discourse.pi-hole.net/t/63383`; W17]
10. **Clock agreement between nodes.** Not a preference: A2A Agent Card signatures
    (v1.0 section 8.4), bearer-token auth and idempotency keys all assume sane clocks
    on both sides, and a skewed clock turns a valid signature into a refused one.
    [design consequence of `a2a-protocol.org/latest/specification/` section 8.4]

The doctrine rule applies to every one of these: a probe has three outcomes, passed,
failed, and could not look, and "could not look" must report itself rather than
borrow either of the other two.

## 5. Four ideas, ranked for this shape

**1. Wire the peer link, then put a probe on it, because the link is the thing with
no liveness check.** The peer route is the one that survives a Desktop being closed
and both machines being unattended, and it is the only mechanism that makes "the box
is the primary" true rather than planned. Its documented gap, reachability is the
network's business and `peer status` is per-run, is exactly why the probe is not
optional: a two-node fleet whose link dies silently is two single-node fleets.
Sources: `user-guide/bot-mode` ("Agent-initiated DMs across machines", the NAT note);
`healthchecks.io/docs/` for the dead man's switch shape.

**2. One definition in git, per-node values in `local/`, and a drift check that fails
loudly.** This is the modular test answered with a documented mechanism rather than a
convention: distributions own `SOUL.md`, `skills/`, `config.yaml` and `cron/jobs.json`
and never touch `local/`, which is precisely the split chezmoi arrived at
independently. The missing half is the reconciler, and W17 already measured the five
comparisons it needs.
Sources: `user-guide/profile-distributions`; `chezmoi.io/user-guide/setup/`;
`argo-cd.readthedocs.io` (drift detection); W17's measurements.

**3. Adopt A2A on top of the peer link, with signed cards and per-peer tokens.** This
is the "newest and actually shipping" item that a two-node fleet can take today and
almost no home-lab setup has: Hermes' A2A plugin in both directions, `a2a_orchestrate`
fan-out by capability, Agent Card signatures verified against an `A2A_TRUSTED_SIGNERS`
JWKS, HMAC-signed push callbacks, and interoperability stated as verified against the
official `a2a-sdk`. A2A v1.0.0 is stable, in the Linux Foundation's Agentic AI
Foundation, and the enterprise world is still fighting about the identity layer that
Hermes already lets us pin by key.
Sources: `llms-full.txt`, "A2A (Agent-to-Agent)"; `a2a-protocol.org/latest/specification/`
sections 7, 8.4, 13; `a2aproject/A2A` issues #1672, #1786, #1829.

**4. Make idle cheap on purpose, then prove it.** Three documented levers, in order of
size: route each `auxiliary.<task>` to a cheap model instead of the main model, which
the docs warn is the default and is a real cost on a reasoning model; pin the cron
jobs that do not need the good model, since an unpinned job inherits the fallback
chain and a pinned one fails loudly; and give each node its own credential at the
provider, through OpenRouter provisioning keys or a LiteLLM proxy on the box, so a
shared key stops hiding which node spent what. Adopt the last one with the bypass test
the LiteLLM bug demands.
Sources: `llms-full.txt` ("Auxiliary Models", "Cron Job Providers");
`openrouter.ai/docs/features/provisioning-api-keys`;
`docs.litellm.ai/docs/proxy/virtual_keys`; LiteLLM issue #26672.

## Appendix A: what was actually read

Hermes first-party, downloaded from `hermesagent.com/docs`: `user-guide/profiles`,
`user-guide/multi-profile-gateways`, `user-guide/multi-connection-desktop`,
`user-guide/bot-mode`, `user-guide/profile-distributions`, `user-guide/remote-config`,
`user-guide/secrets`, `user-guide/backup-and-transfer`, `user-guide/docker`,
`user-guide/egress`, `user-guide/managed-scope`, `user-guide/git-worktrees`,
`user-guide/security`, `user-guide/configuration`, and the full documentation dump
`llms-full.txt` (7,849,017 bytes), searched for A2A, ACP, MCP server mode, peer,
fleet, aux models, cron doctor, update plan, profile export, secrets and watchdog.
Local: `~/.hermes/plugins/conduit_push/work_tool.py` (the cross-Hermes ask path), and
W17's report at `cache/w17-audit.md` for our own measured state.

Protocol and governance primary sources: `a2a-protocol.org/latest/specification/`,
`a2a-protocol.org`, `github.com/a2aproject/A2A/releases`,
`modelcontextprotocol.io/specification/2026-07-28/changelog`,
`blog.modelcontextprotocol.io/posts/2026-07-28`, `agentclientprotocol.com`,
`github.com/i-am-bee/acp`, `docs.agntcy.org`,
`docs.agntcy.org/oasf/open-agentic-schema-framework/`, `agentswelcome.dev/protocols`
and its A2A and MCP records, `linuxfoundation.org/press` (A2A one-year, 2026-04-09),
`openai.com/index/agentic-ai-foundation/`,
`anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation`.

Practice and operations: `docs.litellm.ai/docs/proxy/virtual_keys`,
`docs.litellm.ai/docs/proxy/cost_tracking`,
`openrouter.ai/docs/features/provisioning-api-keys`, `healthchecks.io/docs/`,
`aipatternbook.com/dead-mans-switch`, `github.com/TwiN/gatus`,
`github.com/louislam/uptime-kuma`, `langfuse.com/docs`,
`opentelemetry.io/docs/specs/semconv/gen-ai/`, `chezmoi.io/user-guide/setup/`,
`github.com/getsops/sops`, `argo-cd.readthedocs.io/en/stable/user-guide/diffing/`,
`cncf.io/blog/2020/12/17/solving-configuration-drift-using-gitops-with-argo-cd/`,
`dev.to/dotwee/one-mcp-configuration-for-codex-claude-cursor-and-copilot-with-chezmoi-925`,
`github.com/bakito/adguardhome-sync` (README), `github.com/lovelaze/nebula-sync`,
`github.com/mattwebbio/orbital-sync`, `keepalived.org`,
`tailscale.com/use-cases/homelab`, `github.com/juanfont/headscale`,
`myaihardware.com/ai-homelab`, `jnadeau.ca` (2026-04-19), `pedroalonso.net`.

Incidents: NVD API for CVE-2025-6514 and CVE-2026-75130,
`community.owasp.org/attacks/MCP_Tool_Poisoning`, `fortune.com/2025/07/23/...`,
`pcmag.com` 2025-07-22,
`blogs.cisco.com/security/detecting-exposed-llm-servers-shodan-case-study-on-ollama`,
`discourse.pi-hole.net/t/63383`, and the GitHub issue API for `BerriAI/litellm`,
`a2aproject/A2A`, `bakito/adguardhome-sync` and `louislam/uptime-kuma`.

Working copies are under `~/.hermes/profiles/bosgame-b1/cache/w16-docs/` (16 files)
and `.../cache/w16-web/` (36 extracts).

## Appendix B: not verified, or could not check

- **No public example of a two-Hermes fleet was found.** Absence of evidence, not
  evidence of absence: general web search plus GitHub, and a private deployment would
  not appear. Stated only in that weaker form.
- **Adoption numbers are self-reported.** The LF's "150+ organizations", "60+ for
  AP2" and "10,000+ MCP servers" are the foundation's figures; the Atlas flags the
  server count as "reported, not audited".
- **The Cloud Security Alliance note** ("31% of 5,200+ directly accessible Ollama
  instances answered unauthenticated prompts") was read only as a search summary, not
  fetched. The Cisco figure was read in the article itself and is the one to quote.
- **Runaway-cost write-ups** (`waxell.ai`, `theagenttimes.com`, `trustgateai.io`,
  `appscale.blog`, `cognio.so`) describe incidents and multiples without a named
  victim or an auditable source. Treated as folklore. The sourced equivalents are
  LiteLLM issue #26672 and the Replit case.
- **The Gemini sweep** was nine months stale on A2A and said so itself (knowledge
  cutoff March 2026); its list was useful as leads only. ChatGPT's sweep named no
  cutoff and produced the same shapes.
- **Hermes' A2A plugin and the peer link were read in the documentation, not
  exercised.** Whether the two machines interoperate in practice is W17's half and
  the cutover's job, not this report's.
- **Uptime Kuma's top issues** are feature requests, not failure reports; no
  reliability complaint about it was found. A negative result, not an endorsement.
