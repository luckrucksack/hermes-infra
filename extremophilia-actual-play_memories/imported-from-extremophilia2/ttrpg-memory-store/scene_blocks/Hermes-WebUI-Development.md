-----META-START-----
created: 2026-10-10T15:45:36.136Z
updated: 2026-10-10T15:45:36.136Z
summary: Chris Coon maintains hermes-webui (~/hermes-webui), his own WebUI front-end handling session management and Telegram integration; on 2026-10-10 he fixed duplicate sidebar conversations at the source, tests green, not yet deployed.
heat: 1
-----META-END-----

## Basic Info
- Name: Chris Coon
- Project: hermes-webui — a self-maintained WebUI at ~/hermes-webui
- Functions: session management; Telegram integration
- Key files: api/models.py, api/routes.py; guarded by a large test suite (~3180 tests)

## User Core Traits
Chris builds and maintains the front-end to his own Hermes stack, treating hermes-webui as real infrastructure rather than a toy. He engineers like a disciplined solo developer: traces UI defects back to the data model, fixes them at the source, and treats a green full test suite as the bar before anything ships.

## User Preferences
- Fix at the source (data model / routes), not by patching the UI skin
- Lock behavior in with tests; the full suite must pass before shipping
- Keep session management and Telegram integration inside the one webui project

## Implicit Signals
The defect he chased — duplicate conversations bred from superseded "compression-lineage" segments — implies he runs long-lived, compacted sessions and wants the UI to show one true history, not every historical artifact. Writing tests alongside the fix signals long-horizon engineering over quick hacks. That the fix is "verified yet not deployed" hints at a cautious release instinct: green tests first, live server only when ready — no rush to push.

## Core Narrative
**Trigger**: the default and All-profiles views of hermes-webui were cluttered with duplicate conversations — superseded "compression-lineage" segments leaking into the sidebar. **Action**: rather than hide them at the surface, Chris fixed the source, adding logic to collapse superseded compression-lineage segments out of the sidebar. He touched api/models.py and api/routes.py and wrote new tests to lock the behavior in. **Result**: the duplicates are gone and the full suite reports 3180 passing — yet he deliberately left the running server untouched, holding the deploy for later. It is the work of an engineer who trusts his own pipeline and refuses to let speed outrun correctness.

## Evolution
- [2026-10-10]: hermes-webui established as an actively maintained component of his Hermes stack (session management + Telegram integration), with a bug fixed at the model layer and verified by the suite.

## Open Questions
- Why is the fix verified but not yet deployed — staging, timing, or a pending dependency?
- What the "All-profiles" view spans (default / ttrpg / ssdi) and how compression-lineage ties into session management is not yet detailed.
