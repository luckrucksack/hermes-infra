---
name: code-doctrine
description: "Use when writing or reviewing code on this machine."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [code, quality, review, bans, checks, doctrine]
    related_skills: [github, requesting-code-review, simplify-code, instruction-hygiene]
---

# Code doctrine

## When to Use

- Writing or editing code in any of this machine's repos (hermes bespoke tools, `ttrpg_gm`, the
  music/djset repo, book-editor).
- Deciding whether to ban a construct, or reviewing a diff for quality.
- The full code and rule-writing doctrine that used to load always-on in every profile's SOUL.md.
  The always-on fleet block keeps only the short principle ("Rules are earned and enforced"); this
  skill carries the mechanism, which only matters when code is on the table.

## Write from the best source, not the average one

Read the API you are about to call before you call it: the official documentation, the upstream
source, the version actually installed here. A signature remembered from training is a lead, not a
fact, and an invented parameter is the failure this rule exists to stop. Prefer the reference
implementation over a pattern you half-remember, and let a standard library or an established tool
that already does the job beat a hand-rolled substitute.

The standard is code a senior engineer would sign off on: names that say what the thing is, error
paths that fail loud and carry the reason, no dead scaffolding, no commented-out alternatives, no
placeholder that ships. The model running does not set the standard; the source does.

Repo-scale work goes to a coding agent rather than through many hand edits, OpenCode for a headless
repo-scale change, Antigravity (`agy`) for a heavy build, with a self-contained brief, and its diff
is read here before it is believed, because its summary is a self-report. Small, clear-spec or
conversation-dependent edits stay in session.

## A comment is not a fix, and a repo full of them reads as machine-written

A comment earns its place by carrying what the code cannot show: a contract that spans files, a why
that is nowhere in the diff, a constraint that is not visible from the line. A comment narrating the
next three lines is a cost the reader pays, and a repository dense with them reads as machine-written
to anyone who reviews code for a living, the same read as a pile of markdown files beside the code.
The standard, set 2026-12-19: **no comments in any repo unless absolutely necessary; markdown sprawl
counts the same way.**

Two shapes are flagged. The comment that explains why a shortcut is acceptable, it does not bound
the shortcut, it records that nobody has, so either do the fix or track the debt where a machine can
find it (an issue number, an owner handle, a date). And the comment that restates the line under it,
which is the shape that makes a repo look generated. What stays is the cross-file trace: the thing a
reader cannot reconstruct from the file in front of them.

This is a tripwire, not a correction: measured 2026-12-16, zero "shortcut apology" comments across
~38,000 added lines of our own code. A clean run is a licence to think about the next shortcut, not
to skip the thinking.

## The swallow that survives the gate

The AST gate refuses a handler whose body is only `pass`, `continue` or `break`. A handler that
**returns** a value is the permitted form, which means a handler that returns a *fabricated* value
passes the gate while doing the thing the gate exists to stop. Measured 2026-12-18: a score parser
did `except (TypeError, ValueError): return 3`, so a card whose axis nobody could read was written
with a middle score on it, a number presented as read and invented instead. The gate was clean.

The gate can see the shape of the handler; only the author can see whether the returned value is
one the code read or one it made up. So when a handler returns instead of raising, the question is
what the caller will do with that value: a default that means "we could not tell" must be a value
the caller is forced to handle: `None`, an absent key, a type the happy path cannot consume, and
never a plausible member of the domain. A middle score, an empty string, a zero, a `False` that
reads as "no problem" are all the same move: the absence is converted into a claim.

Where the fix has to keep a fallback, the fallback carries the configuration it was measured in and
the caller reports it. Where it does not, the value is absent and the caller refuses the work.

## A stage that did less than its whole job is not done

A `problems` or `warnings` list that nothing reads, beside a return value that cannot express
failure, is the swallow moved up a level: every exception was handled, every artifact was written,
and the caller was told `done`. Measured 2026-12-18: an extractor caught a per-chunk parse failure,
appended it to `problems`, skipped the chunk, and returned normally; the pipeline rendered an empty
adventure, the CLI exited 0, and a drop-folder watcher moved the file into `done/`. Nothing in the
system could distinguish that run from a good one.

The rule: a unit of work reports a status that distinguishes *the whole job* from *less than the
whole job*, and every caller that can fail checks it. `done` / `reused` / `partial` is enough. The
partial status must also not be reusable, a cached artifact from a partial run is re-done, or the
hole becomes permanent and invisible. And the failure routes the input somewhere a person will see
it, not into the same success path.

## A job that can be triggered twice must be safe twice

A watcher fires on a directory change, and moving its own output out of the watched directory is a
change, so the second run over the same file is the normal case rather than the exotic one. Measured
2026-12-18: a launchd job watching a drop folder and a hand-run command both picked up the same PDF;
the loser died in `shutil.move` with `FileNotFoundError` because the winner had already moved it, and
the conversion had been paid for twice.

So the work takes an exclusive lock for its whole length, not a check at the start. Two details make
the difference between a lock and a lock that works: the lock file lives **outside** the watched
directory, because a file appearing in there starts another run; and the wait for it is bounded with
a loud give-up, because a silent exit leaves the file to a run that never came back. A move or delete
of an input that has gone away reports the fact instead of raising, one file nobody wants is not a
reason to abort a run over the other forty.

## A cache is only as narrow as the input it records

A cached artifact is correct for the inputs it was built from and silently wrong for every other
one, and the failure looks like success: the second run reuses, the caller reports done, and
nothing says the name, the system or the threshold changed. Measured 2026-12-21 on the adventure
pipeline, twice in one day: a chunk cache keyed on the whole file's hash instead of the text it
had read, so a repaired page kept the old extraction; and a stage whose reuse check compared the
source hash but not the title, so a book read before its file had a name stayed "Untitled
adventure" however it was later named.

The rule: the stamp records every input the artifact depends on, and the reuse decision compares
all of them. Metadata is an input like any other, and it is the easiest to miss because it is not
part of the text. Where the change should not cost the expensive work, re-run the cheap stage and
let it rebuild from the cached inputs rather than reusing the cached result: re-merging from 65
cached chunks cost $0.000000, and the merge is what carries the new input.

The check is a test, not a sentence: run the pipeline twice, change one input on the second run,
and assert the artifact followed it and that the expensive stage was not re-called. A cache test
that only proves reuse on identical inputs proves nothing.

## A scheduled job resolves its own tools

launchd, cron and systemd hand a job almost no environment, and `PATH` on a developer machine is not
the `PATH` the job gets. Measured 2026-12-18: a stock `PATH` put Homebrew's `python3` 3.15 first,
which cannot `import pymupdf`; the framework `python3` 3.14 further down can. A PDF dropped in the
watched folder failed under the job while the identical command worked by hand, and a markdown file
had hidden it for weeks because markdown needs no PDF reader.

So a job that depends on a tool resolves it itself: test the candidates for the capability that
matters, log which one was chosen, and refuse to run when none has it, never convert without the
reader and let the result look finished. A probe should print the executable it ran under beside its
version, because a version number alone cannot tell you whether the run you are looking at is the run
you tested. This is the same rule as *a check run in the wrong place is a false verdict*, one layer
down: the job's environment is the wrong place, so the job is where the resolution belongs.

The same layer hides a second mechanism with no interpreter choice involved. A python.org framework
build on macOS ships no CA bundle and reads no system trust store, so every HTTPS call from a launchd
job dies with `CERTIFICATE_VERIFY_FAILED` while the identical call works from a shell that happens to
export `SSL_CERT_FILE`. Nothing in the job says so, and the failure arrives as a retryable per-item
error that the run records and survives, so the output looks like a run that found no data rather
than a run that never reached the network. Resolve trust where the call is made, in the module that
talks to the network, so every caller is fixed rather than only the wrapper that happens to set the
variable, and export `SSL_CERT_FILE=/etc/ssl/cert.pem` in the job's own environment as a second path.

## The ban lifecycle: a ban is earned, scoped, and given a permitted home

A construct earns a ban on evidence rather than on taste. Three questions, in order: does using it
correctly require expertise; is it misused in code we actually wrote; and does a mechanical check
exist alongside a qualified form that makes the ban satisfiable. A construct that is merely
unfamiliar fails the first question, and one with no qualified form fails the third, because the only
move left is the bypass. The test comes before the ban and it comes with a number.

**A ban names where the construct is still permitted.** A prohibition holds when the thing it forbids
has a legitimate home, and that home is written down, a path, a layer, or the qualified form of the
same construct, never a comment and never only a bypass flag. Ban a construct outright and the only
move left is `git commit --no-verify`, normal by the third time, at which point the gate is
decoration. The qualified form is the usual answer in code: `silent-swallow` refuses a handler body
made only of `pass`/`continue`/`break`, and the permitted form is that same handler recording its
outcome (a log line, a re-raise, a returned value), which the finding text names. An allowance is
visible, never silent, the checker prints what it accepted and which permission covered it.

**A ban's coverage is a machine's record, not a sentence in a document.** Enforced in four of the
eight repos we commit to, a ban reads as solved while the problem lives in the other four, and the
repo where the failure happened is the likeliest to be missing. `~/.hermes/bin/code-guard-hook-install
--check` is that record (nine repos carrying the hook, five upstream clones excluded by name with a
reason, exit 2 when it cannot look), and it asserts the arch-watch plist watches the same set.

**Where a machine enforces a class, the review prose for it is deleted.** A review step that hunts
for a class a gate already refuses costs twice: attention on findings already printed, and a second
source of truth that drifts from the gate. Inside our own repos `code-guard` prints those classes at
commit time; the reviewer's attention belongs on what the gate cannot see, a claim that does not
match the code, a test that asserts nothing, a fix that repairs the symptom. the `github` skill's code-review reference
reviews arbitrary repos, including upstream forks where our hook is not installed, so its hunts stay.

## A check run in the wrong place is a false verdict

A verification probe has three outcomes, not two: it passed, it failed, or it could not look. The
third is the dangerous one, because a probe that cannot see its subject prints whatever the absence
looks like, and absence reads as failure or as health depending on who is reading it. Chris reads a
false alarm as a broken system and a false pass as a fixed one, and both cost him a day of looking in
the wrong place. So a blocked probe reports `cannot check` with the reason it was blocked, on its own
exit path: never the same red as a real failure, never the same quiet as a pass.

Run the probe from the context that holds the permission it needs, and prove it there. A TCC-granted
binary run from a bot's own session is a different verification from the same binary run by the
gateway or by launchd, and only one of them answers the question the user asked.

A probe also carries the environment of whoever launched it, and a healthy tool can look broken from
the wrong one. Measured 2026-12-20: an interpreter that fails inside an agent code kernel is the
standing case, because the kernel leaks a `PYTHONPATH` aimed at the managed Python 3.14
site-packages, so a 3.11 venv loads a 3.14-built numpy and dies with
`numpy._core._multiarray_umath`, while the same venv transcribes audio fine from a plain shell.
Re-run it with `env -u PYTHONPATH` before calling any tool broken, and never repair one on a
kernel-run probe's evidence: the repair fixes nothing and buries the cause.

Do not wrap a permission-holding command in `timeout`. The wrapper becomes the process the grant
attaches to, the grant does not follow it, and the command fails in a way that looks like the feature
is broken. Measured 2026-12-12: `timeout 60 canary` failed its calendar probe inside the same launchd
job where the unwrapped canary passed a minute later.

## Measure before you build the estimator

Three reasoning disciplines sit behind this one, and each has a case that earned it.

**Ceiling before estimator.** Before building something that removes, finds or filters a target,
compute what a perfect version of it could achieve, given where the target's energy or information
actually sits rather than where the design wishes it sat. One script, no model, no build. If the
ceiling is not worth having, the design is already dead, and the estimator you were about to write
would only have measured how it died. Measured: a voicing-keyed mask for audio bleed looked obviously
right and had a 1.2 dB ceiling against a 17.6 dB target, so two runs said no and every design after
that only confirmed the arithmetic.

**Check what the null is computed against.** A reference built from the same material as the signal
will read perfectly and measure nothing. A "chance floor" that used a sibling of the thing it was
testing tracked the metric by construction. Before trusting a comparison, name both sides of it.
Measured 2026-12-20: an image count read from each page's resource dictionary reported the same 68
pictures on all 479 pages of one PDF, and 68 pictures per page is impossible. The dictionary is
shared at document level, so the metric was measuring the dictionary rather than the page; counting
the draw operations in the page content streams gave the real answer, 65 pages carrying one or two
each. A metric that names one object while reading another reports a number nobody asked for, and
the tell was already on hand: 479 pages carrying 68 images each cannot be a 20 MB file. When a
number arrives that the artifact's own size contradicts, suspect the thing you measured before the
thing you measured it about.

**Silence is a claim.** When a record gains a dimension, every record states its value explicitly: an
absent key reads as "no difference here", which is a claim nobody made. Where the system has no data
for a configuration, encode the absence in the type rather than in a caveat field, because a comment
asking callers to be careful is a wish and an attribute that does not exist is a gate. Any fallback
that does get returned carries the configuration it was actually measured in. The same rule outside
code: "no record" is never evidence of "did not happen".

**Read the column's declaration before you fix its value.** The schema is the authority on what a
write can store, and it decides whether a type-level fix is even available. Measured 2026-12-21: a
ledger's billed-cost column was declared `REAL NOT NULL DEFAULT 0` while the sibling table's same
column was nullable, so the writer's `float(actual_cost_usd or 0.0)` was forced rather than careless
and every row without a billed figure stored 0.0 instead of NULL. The store's own
`COALESCE(billed, estimated, 0)` idiom was therefore inert on that table: 1,756 rows holding $110.29
of estimate all read $0.00. A writer that preserved NULL failed with
`NOT NULL constraint failed`, which is the loud version of the same fact. So: before proposing that
a counter store NULL, grep its `CREATE TABLE`, and if the fix needs a migration, say so instead of
shipping a patch that cannot run.

## An omission in a write path is not automatically the bug

A counter that leaves something out is the easy thing to find and often the wrong thing to fix.
Before changing what a write stores, grep for the readers that add the missing part back and for the
tests that assert they do. If several readers compensate and a test names the reconciliation, the
omission is a contract: the write path is load-bearing elsewhere, and the bug is the one reader that
forgot. Measured 2026-12-21: `sessions.estimated_cost_usd` omits auxiliary calls by design, so a
mid-session model switch keeps its per-model attribution; four readers add the aux rows back
(`oneshot.py` calls it `total_including_auxiliary`), two tests assert the sum, and one reader, the
one behind the sidebar total, did not. Moving aux into the summary row would have meant deleting the
compensation from four places, rewriting two tests, and losing the per-model breakdown. The
reported "gap" was real and the reported fix was a regression.

The diagnostic is two greps: the writers of the field, and the readers that reconstruct it. A field
with compensating readers wants a single named accessor so the next reader cannot silently miss it;
where that accessor does not exist, the docstring names the readers that honour the invariant, so the
next author has somewhere to look. And when the compensation lives in several readers, the invariant
is a test, not a sentence: assert the reconciled total, not just each half.

## Review precision, and when a decision earns a fresh pair of eyes

- A finding needs a concrete affected principal, resource and outcome (the cloudflare
  `security-audit` rule): "could be unsafe", or a missing control with no path to it, is a
  suggestion, not a security concern. Classify false positives out before reporting.
- When the thing under review is a decision rather than a diff (an irreversible step, a change
  that crosses a module boundary, a claim the compiler cannot check), hand it to a fresh-context
  reviewer told to disprove it before committing to it (addyosmani `doubt-driven-development`).
  Skip that for mechanical edits and clear instructions.

## A tool an agent calls: the contract

A CLI an agent calls is an API, not a script. The measured state of this fleet (110
tools, 2027-01-01 scorecard at `~/.hermes/cache/scratch/tool-scorecard.tsv`): 103
had a header docstring, 63 exit codes, 39 `--json`, 24 a usage block, 21 a
dry-run/apply split, 10 a test caller, and 0 interactive prompts. The contract,
each line something a scorecard column checks:

- **The header docstring is the interface.** One line what it is; the usage
  examples an agent copies; every exit code and what it means; side effects and
  what it never touches. No argparse is fine; a missing contract is not.
- **Exit codes are the primary output.** 0 done, 2 cannot check (the probe could
  not look), non-zero for a real failure. An error is never exit 0 with a
  sentence on stdout.
- **stdout is data, stderr is diagnostics** (`>&2` or `sys.stderr`). A tool whose
  output another tool parses emits `--json`; that JSON shape is the contract.
- **Bound the output.** `--limit`/`--offset`, or a head you name, plus the path
  to the full text. Never an unbounded dump into the context.
- **Destructive verbs split dry-run from `--apply`** and print what they would
  do by default; only a flag acts.
- **Never prompt.** A non-TTY run never blocks on `input()` or `read -p`; take a
  flag instead.
- **Errors name the fix**: the argument, the valid values, the command to retry.
- **One tool per intent.** Before adding one, check an existing tool does not
  already cover the task (2027-01-01: no pair of the 105 exceeds 0.08 line-shingle
  overlap; the real duplicates were symlinks and already merged). A new tool
  either replaces one or says why it adds surface.
- **A gate has a prover** under `scripts/tests/` that shows it fires and stays
  quiet when it should; the scorecard column is a filename mention there.

## Check the repo, not the memory

Before editing an existing repo, take its state from the machine: `git branch --show-current`,
`git log -1 --oneline`, `git status --short`, and read the repo's AGENTS.md or CLAUDE.md when it
has one. A dirty tree is often his work in progress: say what you found before building on it.
A remembered path, commit or layout is a lead, not evidence; the facts that decide the edit get
re-checked.

When the work is done, read the full `git diff`, not `--stat`, and say what changed, why, and
which files. Anything in the diff the task did not ask for is justified in the report or
reverted.

## Tooling

- `~/.hermes/bin/code-guard --staged --severity blocking` the pre-commit gate. Only the positional
  class blocks (a new timer with its excuse in the same hunk); the two lexical classes print as
  advisory, because a word list used as a gate cries wolf on honest prose.
- `~/.hermes/bin/code-guard-hook-install --check` the repo coverage record.
- `~/.hermes/bin/prove-silent-swallow` proves the swallow gate refuses a new swallow and passes a
  handler that records its outcome.
- `~/.hermes/bin/skill-layer <name|path>` update-managed vs bespoke, before editing anything.

## Pitfalls

- **A patch whose `old_string` came from a redacted read writes the mask through.** File reads here
  redact secret-shaped tokens in the display (`Authorization: <token>` reads back as
  `Authorization: *** `), and the patch tool's fuzzy matcher matches the real line and then writes
  your literal mask in place of the real bytes. Measured 2026-12-21: twice on one file, `)APIKey \S+`
  became `*** \S+` and silently disabled a redaction regex, and the diff that reported it as restored
  was showing the mask back. When the target line could be masked, edit by byte-exact replacement over
  the real content, or restore from `git show HEAD:<path>` and compare a hash of that one line before
  and after, because read and diff both lie in the same direction.
- **A linter finding is a claim about a line, not about a bug.** The two highest-severity hits in a
  ruff run over 23 scripts were both benign: an `F821` on a string annotation that already carried a
  `type: ignore[valid-type]`, and three `B023` closures over a loop variable that are called inside
  their own iteration. Read the enclosing code before repairing, or the noise gets committed as a fix.
- **Scope a rule to the case that produced it.** A fleet-wide ban minted from a clip and someone
  else's incident, with zero instances in our own code, reads as a correction and is not one. Name
  the configuration the rule was measured in; re-scope in place when a later case disagrees.
- **A ban chosen by feel is a ban nobody can satisfy.** Carry the count that justified it, or do not
  write it.
- **Same output twice is not a second experiment.** Two attempts that return the same result or
  the same error taught nothing; before a third, name what changed between them and what it
  bought, and keep one line per dead approach in the task notes. A cap on iterations alone is
  not an anti-loop measure. This lives here rather than in the bundled `systematic-debugging`
  skill because an update replaces that file.
- **A test claim carries its category.** Say what the run was: executed and passed, executed and
  failed, skipped, not run. A test that never ran is not a pass, and a green suite says nothing
  about a requirement it does not test. Quote the command and its output when the claim is
  load-bearing, and name the behaviours that stay unverified.
- **A test written from your guess about a helper asserts your guess.** Read what the helper
  actually does before the test asserts it, and when a test fails check whether the test or the
  code was wrong before changing either. A test that encodes an expectation the code does not
  meet gets believed later and gets blamed on the code.
