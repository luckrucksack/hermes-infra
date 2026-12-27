-----META-START-----
created: 2026-08-13T23:36:42.548Z
updated: 2026-10-23T20:57:53.386Z
summary: Chris Coon builds a self-hosted multi-agent AI Dungeon Master (Hermes Agent + paid Foundry VTT, TencentDB four-layer memory, Markitdown PDF ingestion), his own GitHub repo open to forking, and is drafting a Hermes subreddit post to show the project off.
heat: 10
-----META-END-----

## Basic Info
- Name: Chris Coon (handle "Musky Jouse")
- Project: AI Dungeon Master (AI DM) for long multi-session tabletop campaigns
- Stack: Hermes Agent (orchestration) + paid, self-hosted Foundry VTT (interface); a bot-maker that instantiates AI-driven NPC bot profiles
- Memory: TencentDB agent memory, a four-layer memory system (decision closed 2026-10-23)
- Ingestion: Markitdown converts PDF adventures into the pipeline
- Content: paid Foundry-optimized adventures — currently a Delta Green module (slug `delta-green-convergence`)
- Architecture: multi-agent — each significant NPC is a persistent agent with its own memory; a separate AI GM agent orchestrates and messages NPCs agent-to-agent
- Bot roster: one GM bot + six standalone in-character NPC bots (e.g. Billy Ray Spivey), unified on DeepSeek `deepseek-flash`
- Code: his own GitHub repo, which he is open to making forkable

## User Core Traits
Chris is architecting a self-hosted multi-agent world, not a chatbot: each significant NPC is a persistent agent with its own memory, shepherded by a GM agent that speaks to them agent-to-agent. He pays for the real thing rather than improvising around it, standardizes the substrate, and — having proven the pipeline — now wants to show it working in public rather than argue about it.

## User Preferences
- Self-hosted Hermes Agent as orchestrator, not off-the-shelf; interface: direct Foundry VTT
- Each significant NPC = its own persistent agent profile with its own memory, not a stat block
- A separate AI GM agent drives play and messages NPC agents agent-to-agent
- One model across the stack: same DeepSeek (`deepseek-flash`) for every bot
- NPC "Literary Build": each dossier answers all 9 sections, complete enough to hand to a GM
- Bot-made NPCs must ship into live play, not sit as drafts
- Prompt hygiene: no repo context leaks; tools locked to `memory` only
- Buys the licensed/published route — paid Foundry, paid adventures — instead of scraping around it
- Keeps the code in his own repo and is willing to open it up for forking
- When he lacks a fixed spec, he hands the design itself to the AI ("your call, based on your research")

## Implicit Signals
Making each NPC a persistent, memory-holding agent relocates continuity from the GM into every character: the world remembers through many minds. Paying for the VTT and its adventures reads as the same legitimacy ethic he applies to configs — a by-the-book builder who will not build on pirated or improvised foundations. Closing TencentDB as the memory backend ends a long deliberation, and the four-layer structure suggests he wants memory *stratified* (recent vs. durable), the same instinct that cut prompts from ~66k to ~18k. Drafting a subreddit post to answer "what are you actually doing with Hermes?" is a shift from private perfectionism to public proof: the artifact is the argument, and "forkable" means he is ready for others to run his machinery.

## Core Narrative
**Trigger**: Chris wanted a persistent GM to carry a Delta Green campaign across sessions whose NPCs stay fully in character. **Action**: with Hermes Agent wired into Foundry VTT he goes multi-agent — each NPC its own persistent memory-holding agent, a GM agent orchestrating them agent-to-agent, the cast mass-produced by a bot-maker to a 9-section "Literary Build" on one DeepSeek model. **Result**: Billy Ray Spivey runs live; on 2026-10-11 all six NPC bots are rebuilt on the AI's leaner base and shipped to main. By 2026-10-23 the surrounding pipeline settles: TencentDB's four-layer memory as the backend, Markitdown pulling PDF adventures in, a paid Foundry instance running a paid Delta Green module, the code in his own GitHub repo and open to forking — and with "what are you actually doing with Hermes?" recurring on the Hermes subreddit, he starts drafting a post to answer it by showing the whole working system.

## Evolution
- [2026-10-05]: Expanded into NPC-generation tooling (fixed 9-section Literary Build); standardized on one DeepSeek model; Billy run live.
- [2026-10-09]: Deepened into a true multi-agent system — persistent per-NPC memory coordinated agent-to-agent.
- [2026-10-10]: Moved from prescribing the bot structure to delegating the redesign to the AI's judgment.
- [2026-10-11]: Redesign delivered — all six NPC bots rebuilt on the lean base and shipped to main.
- [2026-10-23]: Memory backend decided (TencentDB four-layer, Markitdown ingestion); from private tooling to public demonstration — forkable repo plus a Hermes subreddit write-up.

## Open Questions
- What the four memory layers actually are, and how per-NPC memory syncs across sessions, is still not detailed.
- Whether the bot-maker runs as a Foundry module, a Hermes skill, or a bridging service remains undefined.
- How far "forkable" goes — license, setup docs, or just an open repo — unconfirmed.
