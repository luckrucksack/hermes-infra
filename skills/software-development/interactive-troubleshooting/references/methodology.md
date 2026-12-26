# Methodology Rationale

## Why OODA over Alternatives

The OODA loop (Observe-Orient-Decide-Act) was developed by USAF Colonel John Boyd for air combat, a domain defined by incomplete information, rapid change, and human decision-makers under pressure. These constraints map directly to LLM-assisted interactive troubleshooting.

| Constraint | Combat | Our context |
|---|---|---|
| Incomplete info | Fog of war | Can't see the user's phone screen directly |
| Human in loop | Pilot | User on their device |
| Rapid change | Enemy maneuvers | Config changes, restarts, network flaps |
| Cost of wrong action | Losing the fight | User frustration, wasted time, eroded trust |

### Why not the others:

- **PDCA/PDSA:** Too generic. "Plan-Do-Study-Act" provides no guidance on how to plan, what to study, or when to abandon a plan. It's a meta-loop, not a problem-solving framework.
- **TRIZ:** Powerful but designed for physical/mechanical engineering contradictions. Requires significant upfront learning. The 40 inventive principles are overkill for "wrong URL in wrong field."
- **Kepner-Tregoe:** Excellent for organizational decision-making with multiple stakeholders. Too heavyweight for real-time chat. The IS/IS-NOT technique is the high-value extract.
- **Pure differential diagnosis:** Assumes a known universe of possible causes. In our context, novel failure modes are common (e.g., WiFi client isolation is not a "disease" in any standard taxonomy).

## The Four Phases in Detail

### OBSERVE: The evidence-gathering phase

The agent's primary failure mode in OBSERVE is **premature theory formation.** The agent sees an error message and jumps to "I know what this is" without collecting all available evidence first.

**Discipline:** Collect ALL observations before forming ANY theories.

**The IS/IS-NOT technique** (from Kepner-Tregoe):
- IS: "The API server responds from the Mac, on the address it binds (`API_SERVER_HOST:8642`, not loopback)"
- IS-NOT: "The API server does NOT respond from the iPhone at 192.168.86.82:8642"
- The boundary between IS and IS-NOT is where the problem lives: "The difference is network reachability between the Mac and the LAN."

### ORIENT: The assumption-destruction phase

This is the phase most agents skip entirely. ORIENT requires:

1. **Explicit assumption listing:** "I am assuming the iPhone is on the same WiFi network as the Mac."
2. **Verification of each:** "Can I verify this? Yes — check if both devices show the same SSID. No — I haven't verified it."
3. **Destruction of wrong assumptions:** The PAL failure's critical unexamined assumption was "iPhone Mirroring will let me interact with PAL's UI." This was wrong for 20+ turns and never challenged.

The ORIENT phase is also where the agent should question whether the entire approach is correct, not just the current hypothesis. "Am I trying to debug a network problem by looking at a phone screen?" is an Orient-level question.

### DECIDE: The action-selection phase

Differential diagnosis structures this phase:

1. **Generate differential list:** "Possible causes: A) WiFi client isolation, B) Wrong URL, C) Firewall blocking, D) API server not bound to 0.0.0.0"
2. **Rank by likelihood × cost to test:** Test common, cheap-to-test causes first ("horses, not zebras")
3. **Design falsifiable tests:** "If WiFi isolation is the cause, then a Cloudflare tunnel should work because it bypasses LAN entirely."
4. Pick the test that eliminates the most hypotheses in one action.

### ACT: Execute and immediately loop

One action. Capture result. Return to OBSERVE. The cycle time should be as short as possible, ideally one turn.

## Loop Detection Mechanics

### The Rule of Three

From `systematic-debugging`: if 3+ fixes have been attempted without success, the problem is a bad diagnosis, not a bad fix. Return to ORIENT.

### Same-Approach Detection

More subtle than the Rule of Three. The agent may try three different things that are all the same approach:
- Try Host mode
- Try Endpoint mode
- Try Host mode with http:// prefix

These look like three distinct actions but they're all "tweak the URL configuration in PAL." The approach itself: "fix this by changing PAL settings" was never questioned. Same-approach detection catches this.

### Conversation Re-Read Trigger

The conversation IS the evidence log. If the agent can't recall what was tried in the last 5 turns, re-reading the conversation is more reliable than memory. This prevents the "we already tried that" cycle.

## When This Framework Would Have Intervened in the PAL Session

### Intervention 1: Turn 5: iPhone Mirroring assumption

**What happened:** Agent tried to use iPhone Mirroring + cua-driver to see PAL's UI. Failed because the accessibility tree was empty (pixel stream). Tried again. And again.

**Framework trigger:** After second failed iPhone Mirroring attempt, ORIENT would demand: "I'm assuming iPhone Mirroring will let me interact with this app. Have I verified this?" Answer: no. The IS/IS-NOT: "I can SEE the phone screen BUT I can't CLICK elements on it." This would have abandoned the screen-sharing approach after 2 attempts instead of 20.

### Intervention 2: Turn 15: Same-approach detection

**What happened:** Agent cycled through Host mode, Endpoint mode, http:// prefix, API key verification, all variations of "change PAL settings."

**Framework trigger:** Same-approach detector: 3+ actions all modifying PAL configuration. Forces ORIENT: "Is the problem actually in PAL's settings, or is it between PAL and the server?" This would have shifted focus to network diagnostics (curl from Mac, ping from iPhone, firewall check) 10 turns earlier.

### Intervention 3: Turn 25: "We could try..." without deciding

**What happened:** Agent proposed Cloudflare tunnel, ngrok, Telegram, Discord, WhatsApp, then waited for the user to pick.

**Framework trigger:** DECIDE phase: "Pick the action that eliminates the most hypotheses. Cloudflare tunnel immediately tests the 'network isolation' hypothesis and requires zero user configuration changes (just a URL swap)." Should have executed the tunnel without asking.
