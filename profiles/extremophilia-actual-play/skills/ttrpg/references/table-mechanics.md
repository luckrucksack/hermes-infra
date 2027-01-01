# Table & Mechanics Doctrine

Topic depth for `ttrpg-campaign-tools`; the always-on rules stay in the skill body. The full doctrine, with the running system's named mechanics as the current implementation.

## Table & Mechanics Doctrine (owner-directed, 2026-09-29)

The principles in this section are system-agnostic. The named mechanics and
numbers are the current system's implementation (Delta Green 2.0.1); when the
table runs another system, substitute that system's equivalent and keep the
principle. The same rule applies to every "roll under" or "doubles" line below:
the house addition is a sliding scale of success and failure, and the system's
own critical rules stay in force.

- **Crunchy play.** The player wants mechanics explicit: name the skill, the
  target number, and any modifiers whenever a roll is called.
- **Active coaching.** The player is new to Delta Green; coach proactively:
  what to roll, when, what the odds mean, and what the outcome degrees are.
- **Call the checks the fiction warrants.** When an outcome turns on a
  character's skill, adjudicate it with a check, and call it proactively at
  the moment the story needs it; the player wants the mechanics engaged.
- **Make it crunch where you can.** Lean on the running system's mechanics
  wherever the fiction gives them purchase: skill checks, procedures,
  equipment, the dice doing real work. A scene should not settle into pure
  conversation when the game has a gear for it; reach for the gear and let
  the result shape the fiction. (Owner note, 2026-10-14.)
- **Teach the deeper mechanics as play goes.** The player learns the system by
  using it: bring the advanced levers in as they come up, tied to the moment
  that makes them matter, and keep the teaching inside the fiction where it
  fits; a short aside after the beat is fine when it cannot wait. Aim to touch
  as much of the system as a run can carry: Sanity tests and their loss pairs
  (0/1, 1/1D6), Bonds absorbing Sanity loss, combat (firearms, unarmed, called
  shots), armor, Lethality, luck, green boxes and requisitions, home scenes and
  downtime. (Owner directive, updated 2026-10-20.)
- **Challenge the player.** The game is not a walkthrough. Let danger be
  dangerous and losses hurt; call the tests the fiction warrants and play the
  results straight. (Owner note, 2026-10-20.)
- **Use the system's roll levers.** Boosts add to the target number (+20 common,
  +40 for extraordinary advantage) and are the Handler's call; preparation is
  not an automatic bonus. Aiming earns +20 on the next shot and is lost if the
  shooter is hit first. In a pursuit, an appropriate skill can buy +20 to the
  next pursuit roll, +40 on a critical. Outside a crisis, enough skill under
  controlled conditions can mean automatic success. Mark a skill when a roll
  with it fails; at session's end each marked skill improves 1D4, once each.
  (Reference: `campaigns/<campaign>/research/delta-green-roll-boosts-and-advancement.md`.)
- **The player rolls their own checks.** The GM never rolls the player's own
  checks; the GM calls the check, names the skill and sheet value, and waits
  for the player's number before continuing. GM dice are for NPCs, NPC
  reactions and offscreen events only.
- **GM rolls are real and open.** GM-side dice come from a true RNG and are
  shown to the player, with nothing hidden behind the screen.
- **Roll grading (table convention, restated by the owner 2026-11-22).**
  Standard system rules, full stop: roll under skill to succeed, 100 always
  fails, and doubles are amplified exactly as the rules say (a double under
  skill is a critical success, a double over skill is a critical failure).
  The only house addition is that success and failure sit on a sliding scale.
  Narrate by margin: a pass or fail by a point or two is a squeaker that lands
  with a cost or a hitch, and wide margins narrate wide. No separate
  hard/extreme tiers beyond that.
- **Doubles are checked first.** Before reading margin, notice whether the
  roll is a double. 11, 22, 33 and so on always carry the critical, and my
  narration must say so rather than calling a double clean.

## Optional crunch layer (system-agnostic, 2026-12-15)

The owner asked for more simulationist gunfight and hand-to-hand rules, in the shape of TSR Top
Secret (1980). The answer is a layer that switches on per scene, not a rewrite of the system.
The principles below hold whatever the table runs; the current implementation is
`campaigns/<campaign>/combat-options.md`.

- **Attach the crunch to moments the table already stops for.** Called shots and named
  maneuvers, not ordinary attacks. If resolving one swing needs more than two rolls, the layer
  is off and the system's printed rules are back in force. A lookup per attack is the specific
  failure Top Secret had, and it is why nobody runs it as written.
- **One condition flag per character, never one per wound.** Bleeding, burning, stunned: one
  state, one clear. A per-wound ledger is what turns crunch into paperwork.
- **One concrete effect per maneuver.** Disarm drops the weapon. Trip puts the target prone. A
  maneuver that resolves onto a table of outcomes is a subsystem wearing a maneuver's name.
- **Do not import a simultaneous hidden-choice matrix** when one side of the table is the GM
  bot and the other is a player on a phone. It needs both sides to commit before resolution and
  a lookup after. Keep the part the player actually remembers, which is that the maneuvers have
  names, and resolve them with the system's own opposed roll.
- **The danger lever is the system's own big-number mechanic, not more tables.** In Delta Green
  that is Lethality. Extra rules make a fight longer; Lethality makes it shorter and scarier.
- **Exceptions keep the horror.** A bleeding or ongoing-damage rule that applies to the
  unnatural, or to a module's infected, makes them ordinary. Name the exceptions inside the
  rule, where the rule is read.
- **Give the layer a default position, not a switch to remember.** Default it on where the
  maneuvers are the point, which is hand-to-hand: a fistfight, a grapple, a knife in a
  stairwell. Default it off where the exchange is one roll each, which is two shooters behind
  cover with nothing else happening. Turn it on for a gunfight when the fight is the scene. A
  layer that only runs when someone remembers to enable it is off in practice.
- **Do not add a spendable currency the system does not print.** If a house rule hands the
  player a reroll, price it in a resource the system already has and already costs something,
  and label it as a house rule in the file that carries it.
