# Public post voice and shape

For copy that goes out under the owner's name: forum/Reddit posts, README
intros, announcements, project blurbs.

## Register

- Regular language, plain declaratives. Write the way a competent person
explains a build to another competent person.
- Not folksy: no "folks", "y'all", "super cool", "I figured", "so I said to
  myself". No jokes as scene-setting.
- Not hype: no "game-changer", "seamless", "powerful", "blazing fast",
  "revolutionary", "unlock", "supercharge". No emoji, no hashtags, no
  exclamation marks.
- Not corporate either: no "we are excited to announce", no mission-statement
  framing.
- Declarative and specific over hedged: "the bridge registers 33 tools" beats
  "the bridge should be able to expose tools". Never state more than the
  evidence supports — the correction costs more than the modesty.
- First person, singular ("I"), past tense for what was built, present for what
  runs. Do not narrate the process; describe the thing.

## Shape that works

1. **Title** — states the thing plainly, no curiosity gap, no "you won't
   believe". Include the stack when the venue is technical.
2. **Opening two paragraphs** — what it is, then the single design decision the
   rest follows from. No throat-clearing, no "I've been working on something
   exciting".
3. **Sections as short bold labels**, not a maze of headings.
4. **Layer or component list** as bullets, one line each, mechanism over
   adjective.
5. **"What's actually verified working"** — concrete and countable.
6. **"What doesn't work yet"** — required, and placed before the lessons. Naming
   the gaps is what makes the rest believable; readers and reviewers find them
   anyway, and finding them unlisted costs the whole post its credibility.
7. **Transferable lessons** as a numbered list, imperative, each with the reason
   attached. This is the part people quote.
8. **Cost and limits** — a real number with its basis, if the project has one.
9. **Repo link** and a plain invitation to ask about any layer.

## Format constraints

- **No markdown tables.** Wide tables overflow the owner's phone and render
  badly on several venues. Bullets or short labeled lines.
- Keep lines short; no giant unbroken paragraphs.
- Deliver the copy as **one self-contained block in a single message** — the
  owner is usually on a phone and can only copy a whole message. Any commentary
  of yours goes above a divider line, clearly outside the copyable block.

## Sanitization pass (before anything public)

Public copy is a filtering pass, not just a style pass. Strip: private IPs,
Tailscale hostnames, ports that are not default-public, credentials or env var
names that hold them, internal absolute paths, usernames and user IDs, and
anything quoted from an ops or session trail. Read the ops trail for material,
never publish from it verbatim.

## Venue tailoring

- **Technical venue for the stack** (the VTT/agent/MCP crowd): keep the layer
  list, the failure modes, and the version-pin lessons.
- **General or play-focused venue** (solo play, general TTRPG): cut the layer
  list to three or four bullets, drop cost and ops detail, lead with how it
  actually plays at the table and what a player types.
- **ML/tooling venue**: lead with the architectural decision (the seam, who owns
  state) rather than the game.

Say which venue the draft is tuned for, and name the one edit that would
retarget it — the owner reuses one draft across two or three communities.
