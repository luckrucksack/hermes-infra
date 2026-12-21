---
name: cratedoctor-archive-dedupe
description: Use when deduping a metadata-only music archive.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [music, cratedoctor, archive, dedupe]
---

# cratedoctor — dedupe / correct / finish a metadata-only archive

## When to Use

Use when deduping a metadata-only music archive.

`~/workspace/cratedoctor` (local git, MIT, stdlib only, 33 tests). Built for the owner's Last.fm
archive: 44,036 scrobbles, **no audio, no MBID, no ISRC, no duration, no track number**. The MP3
collection is gone, so acoustic fingerprinting is impossible — identification is metadata plus
external knowledge, and say so instead of proposing Chromaprint.

## Run

```bash
cd ~/workspace/cratedoctor
python3 -m cratedoctor normalize     # rows -> work/normalized.jsonl
python3 -m cratedoctor match         # block + judge + cluster (~95 s over 44k rows)
python3 -m cratedoctor verify        # album fill, artist repair, MusicBrainz positionals
python3 -m cratedoctor report        # out/report.md, out/review.html, out/catalog.{jsonl,csv}
python3 -m pytest tests -q
```

Data lives only in `~/.local/share/cratedoctor/{work,cache,out}`. Source archive is read-only and
the schema check fails loud if its five fields change.

## Traps that cost real time

* **A review queue of pairs of plays is unusable.** One disputed spelling inside a 90-play cluster
  produces ~90 identical park decisions, and the first screen is the same row fifteen times.
  Collapse to distinct folded (artist, title) pairs, each with plays, pair-count and one example
  record id. 17,553 decisions → 2,839 rows on the real archive. Never truncate a title for display.
* **Deezer's advanced query syntax silently loses recall.** `artist:"Portishead" track:"Roads"`
  returns 0 hits; plain `Portishead Roads` returns 3. Same for `Esquivel Mucha Muchacha`. Take
  plain search for recall and filter locally (`external.pick`) for precision. Measure recall on
  known-good pairs before trusting any "advanced" mode.
* **Truncated scrobbles are repairable from context, but the rule has to be exact.** `kelly watch
  the stars (m` is a cut `(Moog Cookbook Remix)` — 40 plays of the cut. Compare **raw** tracks, not
  parsed titles (a cut swallows the version marker), and only accept a prefix that stops mid-token
  (`short[-1].isalnum() and long[len(short)].isalnum()`). `love` vs `love story` ends on a word
  boundary and must be left alone, or the repair rewrites half the catalogue.
* **Artist repeated in the title**: `Sergio Mendez & Brazil 66 - Sambinha Bossa Nova` under artist
  `Sergio Mendes & Brasil '66`. Match the head against the artist with `ratio()` as well as
  `token_set_ratio()` — a misspelt head scores ~0.5 on token-set and ~0.95 on plain ratio.
* **Comparing a one-word name to a multi-word credit needs a token comparison.** `Dubussy` vs
  `Claude Debussy` scores 0.57 whole-string and 0.86 against the single token `Debussy`. Take the
  best token as well as the whole string, or the correct name is unreachable without lowering the
  bar until `Portishead` vs `Claude Debussy` (0.08) gets through.
* **A version is not a duplicate.** Live / remix / edit / instrumental / a cappella / demo /
  mono / stereo / clean / dirty / take N are parsed into `version[]` and a mismatch is a *blocker*
  that no score can outvote. `(Diplo Street Mix Feat. Bum B)` is a remix, not a feature — classify
  the whole bracketed group, and put `mix` in the remix pattern or the feature strip eats it.
* **Live-ness hides in the album.** `Us` on `Soviet Kitsch` vs on `Live at Cabaret Voltaire` has
  identical titles. `album_version` must be a blocker too.
* **Transitivity is the real enemy.** Studio → unlabelled row → live album: both pairs merge, the
  cluster is wrong. Union only when the two clusters' signatures (versions, album versions,
  artist tokens) are compatible. 709 unions were refused on the real archive.
* **A bare marker is a title.** `Edit`, `INSTRUMENTAL` as a whole title is not a version marker —
  restoring the raw text when stripping empties the title is the fix.
* **Album junk is not just brackets.** `undefined`, `null`, and bare domains (`www.djearworm.com`)
  are missing values wearing a string.
* **Artist repair needs guards.** Token-set ≥0.94, not 0.92: `Big Audio Dynamite II` is a different
  band (part markers: ii/iii/2/vol), and `Louise Attack` vs `loiuse attack` (22 plays) is a
  misspelling with more plays than the correct spelling. Reordering is only a defect when the raw
  reads surname-first (`Kinks, The`).
* **Positional titles refuse more than they fill.** Album + `30 of 32` → MusicBrainz release
  tracklist, but only when the candidate releases *agree*; *The Hobbit* editions do not, so 0 of 20
  were filled. That is the correct answer — park them, never pick one edition.
* **Consensus needs witnesses.** One play out of sixteen carrying an album is not a consensus:
  require ≥2 witnesses and ≥50% of the cluster.

## Reusing the core

The domain-neutral half is `cratedoctor/resolve/` — records, weighted signals, `Policy` (thresholds
+ blockers + required), three verdicts (merge / park / separate), cluster compatibility. Spec and
porting notes: `docs/identity-resolution.md`. Research and rejections: `docs/research.md`.
The same shape fits TTRPG entity dedupe and case-support document duplicates; the music layer is what
changes, not the engine.

## Buckets, and the traps inside them

Albumless is a **category, not a bin**: 15,650 albumless plays are 651 works (~11% of the
catalogue) and the works are real music (`Barry Gray — BG space 1999`, 268 plays). A phone
scrobble, a burned CD and a single never carry an album. Three buckets, precedence
broadcast → purge-candidate → albumless → clean.

* **broadcast is protected absolutely.** Radio Akimbo, station IDs, cassette sides. A name rule
  cannot tell a broadcast segment from junk, and those rows are the only surviving record of the
  shows. Never purge on a name rule.
* **A weak word in a bucket regex costs the whole bucket's credibility.** Bare `jingle` and `plug`
  filed nine real songs as radio (Bing Crosby's *Jingle Bells*, 11 plays; Burt Bacharach's *The
  Bell That Couldn't Jingle*; Bonobo's *The Plug*; Stereolab's *Spark Plug*). If the owner opens a
  bucket and finds a Christmas single, he distrusts every other bucket. Keep only phrases that
  cannot be a song: `radio akimbo`, `side [ab], track N`, `station id`, `bumper`. A real station
  jingle names the station in its title anyway.
* **A junk-token list needs a structural signal, not a bare word.** `pamela` (a 2000s recording
  app) filed Leo Kottke's *Pamela Brown* and Nouvelle Vague's *O Pamela* as junk — a word that is
  also a song title cannot distinguish a filename from a title. The structural signals are the
  date stamp (`\b\d{8}[ _-]?\d{3,4}\b`) and the file extension; every real recorder artefact
  carries one. Require one of those, then the app name is redundant.
* **A lost title is not junk.** Twenty plays had an empty title (11 Nathaniel Merriweather, 8 JRR
  Tolken, 1 Example Author — the Tolkien rows carry `30 of 32` in the raw field). The play happened;
  only the title was never recorded. Deleting them deletes listening history. Bucket them as
  `unknown-title` with the play count intact.
* **A deletion list means unidentifiable on BOTH axes.** `Regina Spektor — Nicecast Archived Audio
  20130211 2130` and `Family Guy — iTunes 20050929 2026` are recorder filenames over named
  artists: the title is lost, the play is attributable, and purging them deletes a real play. Purge
  only fires when a placeholder artist AND a non-title agree — six rows out of 44,036 plays.
* **Purge is a list, never a delete.** One line per work with a reason; the owner approves first.
* **Audit the bucket, not the rule.** Every bucket defect here was found by reading the rows the
  rule produced, not by re-reading the regex.

## When the outside world cannot answer

`Dubussy — Pavane In E Minor` (135 plays) survives 6,140 lookups, and that is correct: title-only
Deezer returns Jane Chapman, an Astria Oboe Trio and `[unknown]`, MusicBrainz returns `[unknown]`.
No source offers a Debussy recording with that title, so the artist guard refuses every candidate.
A tool that "finished" the row would be guessing. Report it as unresolved with the evidence — the
refusal is the feature.

## Filling the album hole (measured, 2026-12-13)

`python3 -m cratedoctor albums` (dry run) asks keyless sources for the album of a work that has
none. The ceiling was measured on 40 works from the 614 rescuable empty-album works by
`scripts/album_ceiling.py`; the reasoning lives in `docs/albums.md`.

* **Two numbers for one quantity means two artifacts, and here one of them was a bug.** The catalog
  said 681 works without an album, the rebuild said 1,008. Same definition, different artifacts:
  the rebuild carried the sibling fill and dropped all 355 album fills the verify stage had already
  resolved from Deezer and MusicBrainz (`work/corrections.jsonl`). A rebuild must carry every
  correction, not just the one it reimplements — after the fix it reads 677 against the catalog's
  681, and the residue is pairs the catalog's work key folds.
* **Last.fm is the strongest album source for a Last.fm archive** (11/40, 28% against iTunes 20%,
  Deezer 18%, MusicBrainz 15%) because the album it reports comes from the same community data that
  produced the scrobbles. Reach for it first when the archive's provenance is Last.fm.
* **The proxy's shape is the source.** `mainstream.ghan.nl/proxy.php` prefixes its JSON with PHP
  warnings and wraps the answer in `{"status":…, "contents":…}`. A reader that only strips to the
  first `{` scores the source at 0% and the source gets written off as useless. It needs
  `Fetch.text()` plus the `contents` unwrap; the 0% was the parser, not Last.fm.
* **Constrained does not beat a good open source.** Enumerating the discography and matching inside
  the tracklists (Deezer 3/16, MusicBrainz 2/16) beats the same source's open search (2/16) but
  loses to Last.fm and iTunes open (4/16 each). It is a fallback, not the design.
* **Deezer's advanced syntax is worse than useless.** `artist:"X" track:"Y"` scored 1/40 where
  plain search scored 7/40, and a global title scan filtered by artist scored 1/40. Both look like
  the precise query and both lose the track.
* **Sources agree on the song and disagree on the release.** *Nobody Does It Better* comes back as
  film score, as Greatest Hits Live, as Reflections. So agreement has to be measured as "did any two
  independent catalogues name the same album", never as "did every source agree" — one dissenting
  catalogue must not throw away a work three others corroborated. Measured that way, 7 of the 13
  sample works any source answered were corroborated at the project's 0.85 bar.
* **A resolver that demands unanimity throws away most of its own evidence.** The first
  implementation marked a work `conflict` whenever the answer set was not identical, which turned
  73 corroborated fills into 35 conflicts and 86 resolved works into 111. Group the answers, take
  the largest group of distinct catalogues, keep the dissent in the record. Same rule as the
  measurement: two agreeing is a fact, all agreeing is a luxury.
* **Compare albums by what the name means, not by the string.** Strip bracket content *before*
  folding (folding removes the brackets and keeps their contents, so "Things Are Getting Better
  [Original Jazz Classics Remasters]" would look like a different album), drop volume/edition words,
  then fall back to a 0.85 similarity for the rest. "Om Lounge, Vol. 3" and "Om Lounge³" are one
  album; "Greatest Hits" and "Greatest Hits Live" are two, and the rule must keep both true.
* **Write the scan, not just the answer.** A dry run that leaves no artifact cannot be audited and
  cannot explain itself later; `out/album-scan.jsonl` records every work, every answer and its
  confidence. The fills ledger holds only what earned application, the scan holds the evidence —
  and the scan is what let the unanimity bug be found in one look.
* **A misspelt archive title is not a lookup failure.** `Oh Happy Days` for `Oh Happy Day` scores
  as a near miss, not a hit: crediting it would credit the lookup for fixing something no lookup
  can fix. Keep `hit / ambiguous / near / none` as four outcomes or the ceiling lies.
* **A title match by the wrong artist is the fill that poisons the crate.** `Lucky Dube — Mama
  Africa` is Peter Tosh's song. Title-only matching would file it confidently under the wrong
  artist, which is why the artist guard is not optional.
* **A sample's ceiling is an estimate; the population is the finding.** The 40-work probe said 32.5%
  of the hole was answerable; all 681 measured 21.6% any-answer and 11.2% corroborated (681 works
  without an album became 605). The sample was 1.7 standard deviations high, not wrong — report the
  sample as a ceiling and the full run as the result, never the other way round.
* **Play count does not predict resolvability.** 16% of one-play works resolve, 19% of two-to-nine,
  13% of ten-or-more. The high-play works are the odd ones (broadcasts, medleys, filenames) and the
  obscure ones are often ordinary records a catalogue has an entry for, so never stratify the
  sample by popularity and never assume the famous tracks will carry the hit rate.
* **A clean 0% is an empty table, not a measured ceiling.** The first play-order probe joined the
  source scrobbles to the rebuilt archive on an `id` the source rows do not have, matched nothing,
  and printed 0% coverage with 0% precision for every setting — which reads exactly like a
  measured floor. Any probe whose every cell is identical, especially all-zero or all-perfect,
  should be checked for whether it saw its subject at all before it is believed. Join the two
  artifacts on a field both of them actually carry, or read both from one artifact that has
  everything (the rebuilt archive holds canonical work and original play time on the same row).
* **Play-order inference is a cross-check, not a source.** Grouping plays by artist and inferring
  the album from the run around them reaches 27% coverage and 54% same-release agreement at a
  180-minute window, so it fills more than lookups and is wrong a third of the time — rejected as a
  filler, since an empty album is honest and a wrong one looks like knowledge. It is worth keeping
  as corroboration: on the 81 lookup fills it agreed 13, disagreed 19, had no evidence for 49, and
  most disagreements were the same track on a different compilation. A lookup answers "which album
  is this track on"; play order answers "which album did he play it from". Different questions,
  both true, and the field only holds one — so agreement is a confidence signal and disagreement
  is not evidence of an error.
* **No model, and the reason is measured.** The unresolved 27 of 40 are misattributed titles,
  filenames and catalogue gaps — not ambiguity between candidate albums. A classifier there would
  learn to guess. Re-measure before reconsidering: a fingerprint source (needs the audio that is
  gone) or a licensed catalogue with ISRCs would move it.
* **A stale finding can disable a working source for months.** `external.py` said iTunes answers
  403 from this machine; it answered 200 with the same user agent and resolved 8/40. Re-verify a
  source's status before trusting a recorded verdict about it.

## Thresholds are dials

`POLICY` in `music/match.py`: merge_at 0.80, park_at 0.45. Title equality alone (0.55) parks;
with artist equality (0.80) it merges. Change weights only with the parked queue as evidence —
2,839 distinct pairs are parked on this archive and they are the training set that does not exist.

## Running it cheaply

* Every HTTP answer is cached by URL under `~/.local/share/cratedoctor/cache`, so a re-run of the
  external pass costs no network at all and killing a run loses nothing.
* Deezer is throttled to 0.12 s/host globally; iTunes to 3 s (~20/min) and is bounded by
  `--max-itunes`; MusicBrainz to 1.05 s. `--workers 6` overlaps round-trips without exceeding
  Deezer's ~10 req/s.
* A sequential 6,177-work pass takes ~2 h; six workers take ~20 min. Parallelise, then assemble in
  archive order so output does not depend on thread timing.
* `--max-works N` bounds a trial pass; `--max-lookups N` bounds the MusicBrainz positional path.
* One CLI argument table (`STAGE_ARGS`) builds every subparser **and** a test asserting the
  composite `all` carries the union — the duplicate hand-kept lists once shipped `all` without
  `--window` and the pipeline died at stage 3.
