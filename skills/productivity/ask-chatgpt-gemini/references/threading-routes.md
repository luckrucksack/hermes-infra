# Which threading route each plan backend actually offers

Measured 2026-12-20 with live calls, from the `music` profile, credentials read in place.
The probes ran as `probeA` to `probeH` in that profile's scratch directory, which is pruned
with the run; the tables below are the record.

**The rule: on both plan backends, thread by replaying the transcript. There is no id route.**
The two fallback CLIs do have id routes; the door does not use them, and should not.

## ChatGPT plan backend — `chatgpt.com/backend-api/codex/responses`

Id threading does not exist there, in any configuration:

| sent | answer |
|---|---|
| `previous_response_id` + `store:false` | `400 {"detail":"Unsupported parameter: previous_response_id"}` |
| `conversation` (string or object) | `400 {"detail":"Unsupported parameter: conversation"}` |
| `store:true` + `previous_response_id` | `400 {"detail":"Store must be set to false"}` |

Read rows 1 and 3 together: `store:false` is **mandatory** here, so it is not the thing that
blocks threading, and turning it off does not unlock anything. The public Responses API does
document `previous_response_id` and the Conversations API (durable conversation object, own
id, usable across devices) — this plan backend is a narrower surface that implements neither.

Replaying the transcript in `input` works and is what the door does. Four-turn memory test
(plant a number, a name, a colour; turn 4 asks for all three) → `41, Marisol, teal`, at
26/48/69/104 input tokens, 1.1–2.1 s per turn. `cached_tokens` is 0 throughout: growth is
linear, and the practical ceiling is far away. Where it sits, on synthetic transcripts:
60 turns → 9,028 input tokens in 1.15 s, 160 → 24,028 in 3.17 s, 400 → 60,028 in 3.58 s,
and **900 turns (135,028 input tokens) accepted in 2.75 s**, each answered correctly. A
trim-or-summarise step is for a thread of hundreds of turns, not something to build before
then.

Account history is untouched: the conversation list (`GET chatgpt.com/backend-api/conversations`)
read before and after a `store:false` call is identical.

## The Codex CLI does keep a thread — the door just does not use it

The claim that `codex exec` keeps no thread of its own is wrong. `codex exec …` then
`codex exec resume --last` continues the same thread (id stable across the resume), and the
sessions sit on disk under `~/.codex/sessions/` with `~/.codex/session_index.jsonl`. It carried
context in a live test (resumed turn answered `41`). The cost is why the door replays instead:
13,182 → 26,453 → 39,748 input tokens per turn (90 %+ cached) and 4.4–5.0 s per turn, because
every turn drags the CLI's whole agent harness. The thread is local; the account list does not
move.

Note the flag order: `--json` is an option of `exec`, so it goes before the subcommand
(`codex exec --json … resume --last …`); after `resume` it is a parse error.

## Gemini plan backend — `daily-cloudcode-pa.googleapis.com/v1internal`

Replaying `contents` with `systemInstruction` present on every call works: the same four-turn
test answered `41, Marisol, and teal.` at 53/75/96/131 prompt tokens, 1.0–1.8 s per turn.
Mid-conversation instructions are therefore already available — `systemInstruction` rides each
call.

The response names no thread handle: only a per-response `responseId` and a `traceId`.
Probing the request schema directly (unknown names are rejected, so acceptance is meaningful):

| field | result |
|---|---|
| `request.previousInteractionId` | `400 Unknown name "previousInteractionId"` |
| `request.conversationId` | `400 Unknown name "conversationId"` |
| `request.chatId` | `400 Unknown name "chatId"` |
| body-level `sessionId` | `400 Unknown name "sessionId"` |
| `request.sessionId` | **accepted, HTTP 200** |

`request.sessionId` is a real field and is **inert**. Plant the number 41 in one call and ask
for it back in the next under the same `sessionId`: *"You haven't asked me to remember any
number in this conversation"*, prompt tokens flat at ~44. A different `sessionId` and no
`sessionId` answer identically. Do not spend time on it.

## The Antigravity CLI does keep a thread — the door just does not use it

`agy --continue` and `agy --conversation <ID>` resume a saved conversation; `agy conversations
list|clean|compact` manages them. Resumed turn carried context (*"You asked me to remember
41."*), `cache_read_tokens` 9,882. Cost: ~12,000 input tokens of agent harness per turn and
5.7–6.9 s, and the store is **local** (`~/.gemini/antigravity-cli/conversations/` plus
`conversation_summaries.db`; 29 conversations / 25.8 MB already). It does not touch his Gemini
account. Reach for it only if replaying the transcript is unacceptable.

## Sources

- OpenAI, *Conversation state*: https://developers.openai.com/api/docs/guides/conversation-state
- OpenAI Responses API reference (the `store` parameter):
  https://developers.openai.com/api/reference/python/resources/responses/
- Google, *Interactions API* — server-side state via `previous_interaction_id`, stored by
default, `store=false` for stateless. Metered AI Studio rail, **not** the plan backend:
  https://aistudio.google.com/docs/interactions-overview
- Read on this machine: `codex exec resume --help` (codex-cli 0.179.0-alpha.5.1),
  `agy --help` and `agy conversations list` (agy 1.6.1).
