# Which conversation to resume (live tip vs pre-compression twin)

Answering "which chat do I get back into?" is a state question, not a summary question.

Answering "which chat do I get back into?" is a state question, not a summary question:

- **Index the WebUI store, not the DB, for anything cross-profile.**
  `~/.hermes/webui/sessions/*.json` holds one file per session for EVERY profile in one directory —
  `profile`, `title`, `updated_at`, `message_count`, `archived`, `pinned`,
  `pre_compression_snapshot`. Filter by `profile`, sort by `updated_at`: that is the sidebar the user
  actually sees. `state.db` carries the same rows but leaves the compression ancestors unfiltered.
- **The same title twice is ONE conversation.** A compaction split leaves a frozen snapshot
  (`pre_compression_snapshot: true`) and a live tip that inherits its name (`parent_session_id`
  points back at the snapshot). Hand the user the live tip (the newer `updated_at`); when both
  entries show in the sidebar, the top one is the tip.
- **Auto-generated titles are evidence, not noise.** A mangled label is still the row the user must
  click — match it against the transcript instead of dismissing the chat as a typo.
- **Re-read the file when you answer.** A live chat rewrites its own sidecar while the user is in
  it, so a transcript sampled minutes earlier can already be short of the current state. Check
  `message_count` and the last turn at answer time, and say plainly when it has moved past what you
  saw.

Management operations (find by topic, rename, archive, prune) belong to `session-librarian`, which
is user-owned — read it for those, do not edit it.
