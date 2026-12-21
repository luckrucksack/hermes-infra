# User preferences & standing directives for this Foundry system

Verbatim record behind the "Standing user rules" section of SKILL.md. These
are directives, not suggestions — they were stated explicitly and dated.

## Visible-screen operation for live play (user directive 2026-09-28)

Verbatim: "I don't want you running foundry where I can't see what's going on.
When you are gming or assistant gming it's going to be with me looking at the
screen so you have to use the screen interface."

During play, operate through the user's VISIBLE screen (browser/desktop
automation on his machine) so he can watch and intervene — not silently
through bridge tools. He asked about the cost tradeoff: screen-driving costs
more per action (screenshots into context, step-wise verification) and is
slower/flakier than the API path, but it is the mandated mode for sessions;
the bridge remains for prep work.

## STANDING CONTENT RULES (verbatim, 2026-09-09)

"Never spin up sample adventures or anything like that. I will always tell you
what to do as far as adventures." / "I don't want you writing bullshit little
mini rulebooks or anything like that." / "In the past I've had agents that
took all kinds of shortcuts that I didn't ask for and it just cluttered things
up."

Translation: no unrequested scaffolding, no filler docs, no invented campaign
content, no "starter" material. Build and improve the infrastructure; wait for
the adventure and the instructions.

## Code quality directive (verbatim, 2026-09-09)

"Whatever you crib, or write yourself, it must be modern, efficient, and
effective code." When you find "chewing gum and duct tape" in existing code,
"always take the time to proactively fix it" — don't paper over it or leave it
for later, and beware copying shitty patterns out of training data.

## Report in learnable terms

Change reports explain the *why* in plain language. A clearly-titled
**TEACHABLE MOMENT** section goes in ONLY when the material is genuinely
complex or high-stakes — a non-obvious design tradeoff, a data-loss/security
risk, a cost or architecture decision. Skip it for simple mechanics (locks,
ports, file paths, service toggles): explaining the obvious reads as padding.
User directive 2026-09-25: "keep the teachable moments to things that are
actually complex, important for me to understand."

## Screenshot visibility

When doing browser-based work with Foundry (or any UI task), share MEDIA:
screenshots inline with responses so the user can visually verify what's
happening. The user is remote via Discord and cannot see your desktop —
screenshots cost little (already captured by browser_vision / computer_use)
and provide essential visual confirmation. Favor `browser_vision` (annotated,
cheaper) over `computer_use(action='capture')` for cost efficiency, but share
whichever capture exists after a state-changing action.

## Anti-rental constraint

This user buys tools and licences once and never pays recurring subscriptions.
Before recommending any service, module, or tool: verify it has a one-time
purchase or free/permanent tier. SaaS modules (monthly/yearly), Patreon-gated
bridges, cloud relays, and per-request billing are rejected on principle.
Familiar (foundryvtt.com module) is the canonical example: well-architected
with 211 AI-DM tools but charges $6/mo — nevertheless, its tool categories ARE
the reference model for what an AI GM needs.

## Password choice

This user explicitly wants a weak local admin password (2222) for convenience —
store it in the ttrpg profile's `.env` as `FOUNDRY_ADMIN_PASSWORD` and honor
the choice. The server actually binds ALL interfaces (`lsof -nP -iTCP:30000`
shows `*:30000`), so it is reachable from LAN and Tailscale — tablets join at
`http://<tailscale-ip>:30000`. World seats may be deliberately passwordless
(see `references/world-users-and-admin-auth.md`); on this private tailnet that
is the user's accepted tradeoff, and the server admin key remains the gate for
server-level actions.

## Scope directive (2026-08-06)

The Foundry/AI-DM work is GAME-SYSTEM-AGNOSTIC. Do not frame the project
around any single system (DCC is merely one of the installed systems, NOT the
target).

## No tables

No-tables rule applies to review artifacts too — use lists.
