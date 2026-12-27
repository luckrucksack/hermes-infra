---
name: measuring-web-ui
description: Prove a web UI by measuring it, not looking at it.
version: 1.0.0
author: music
license: MIT
metadata:
  hermes:
    tags: [web, gui, verification, contrast, canvas]
    related_skills: [reviewable-web-snapshot, gui-practice]
---

# Measuring a web UI

## When to Use

Any time a local web page has to be *proven* working — a dashboard, a preview, a widget, a
phone layout — and especially when a screenshot review already called it fine, or called it
broken. Use it before reporting that a UI works.

A screenshot read is a second opinion, not evidence. Vision models miss 6px-tall labels, call
an ellipsis a clip, and invent column headers that are not there. Before believing a page works,
measure it in the live document — a browser console that evaluates JS against the real DOM is
the whole instrument.

## The probes

**Is the canvas drawing anything?** Count non-blank pixels. A placeholder and a waveform look
alike in a screenshot and are one line apart in code.

```js
const c = document.getElementById('wave');
const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
let n = 0;
for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 8 && (d[i] > 8 || d[i + 1] > 8 || d[i + 2] > 8)) n++;
```

**Is the element actually laid out?** `getBoundingClientRect().height` against the computed
line-height. Text that is in the DOM, in the a11y tree's blind spot, and 6px tall is invisible —
that is a collapsed grid row, not a styling preference. Check `getComputedStyle(parent).gridTemplateRows`
for the row count; more children than rows means the extras land in implicit rows of size zero.

**Is the text readable?** Compute the WCAG ratio against the background that is actually behind
it — walk up ancestors for the first non-transparent `backgroundColor`. Report the number and
the surface it was measured on; "dim" is not a finding.

**Is anything clipped or overflowing?** `documentElement.scrollWidth` against the viewport width,
plus every element whose `right` exceeds it. Expect the children of a horizontal scroller to
appear in that list — check the scroll container, not the page.

**Does a phone layout hold?** Same-origin iframe at 390x844, then measure *inside* it
(`iframe.contentDocument`). An iframe's media queries resolve against the iframe's own viewport,
so this is a real 390px layout, not a resized window. Delete the harness file afterwards.

## Two traps worth naming

**A cached non-promise returned from an `async` function.** A cache that stores `null` as a
"loading" sentinel will hand a concurrent caller `null` instead of a promise, and `.then` on it
throws — silently, if nothing awaits the caller. Cache the pending *promise*; the second caller
then shares the job. And put an `unhandledrejection` listener on the page that writes the message
into visible text, or a boot that dies half-built looks like a design.

**A measurement dressed as a meter.** A level meter filled from a stored loudness figure shows
level while the transport is paused and the clock reads 0:00.0. Any element shaped like a live
readout must read the live signal (an `AnalyserNode` on the real output) or show nothing. Create
the AudioContext from a user gesture, not on load — an early one can leave playback silent.

## Reporting

State the number and what it was measured against: "`.bhead` 6px tall against an 11.9px line
box", "4.81:1 on the selected row", "2,036 non-blank pixels against 26,386". A fix with no
before-and-after number has not been shown to fix anything.
