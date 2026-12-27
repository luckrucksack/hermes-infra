# Oregon Driver Permit — Research Source Map & Verified Rules

Research done 2026-08-13 for "Div Div's Daily Driver Quiz" (29-question bank, 10 per round, at ~/Desktop/div_divs_daily_driver_quiz.html, served on :8000). All rules below were verified against the sources listed. The official knowledge test requires 80% (28/35).

## Authoritative sources

- **Official manual PDF (2026-27):** https://www.oregon.gov/odot/forms/dmv/37.pdf
- **Online manual** (per-chapter pages, ASP.NET — web_extract returns EMPTY; use curl + UA + strip, see umbrella SKILL.md):
  - TOC: https://www.oregon.gov/odot/dmv/pages/online_manual/table_of_contents.aspx
  - Sections: `study-section_2.aspx` (lane travel, speed, passing), `_3` (turns, intersections, roundabouts), `_4` (sharing the road: pedestrians, school zones, buses, emergency vehicles), `_5` (railroad, light rail), `_6` (safe driving), `_7` (laws: DUII, insurance, license)
  - Each section page EMBEDS its own sample test questions at the bottom — free authentic material.
- **Statutes (Justia extracts cleanly; oregon.public.law often returns boilerplate):**
  - School bus stop: ORS 811.155 (law.justia.com/codes/oregon/volume-19/chapter-811/section-811-155/)
  - Phone law: ORS 811.507
  - Bicycle passing: ORS 811.065
  - Move-over: ORS 811.147
  - U-turn: ORS 811.365 (note: 811.350 is "dangerous left turn" — easy to confuse)
  - Right-of-way at uncontrolled intersection: ORS 811.285
  - Speed limits: ORS 811.111
  - NOTE: ORS 815.240 is image display devices (TV/DVD), NOT headphones; don't cite it for headphones.

## New topics added 2026-08-29 (10-question expansion, bank now 39)

- **Parking on a hill (downhill with curb):** turn wheels INWARD toward curb so car rolls into curb if brake fails. Uphill against curb → OUTWARD toward travel lane. No curb → INWARD toward road edge. Source: ORS 811.585, Driver Manual — Parking and Stopping.
- **Fire hydrant distance:** No stopping/standing/parking within 10 feet. Source: ORS 811.550.
- **Headlight use:** Required sunset to sunrise AND whenever visibility <1,000 feet (fog, rain, snow, smoke). Source: ORS 811.515.
- **High beam dimming:** Dim within 500 feet of oncoming vehicle. Source: ORS 811.525.
- **Seat belt law:** ALL drivers and passengers in ALL seating positions. Source: ORS 811.210.
- **Child car seat:** Rear-facing until at least age 2. A child ≤40 lbs must be in a DOT-approved child safety system. Source: ORS 811.210, ODOT Safety.
- **Accident reporting:** Collision causing injury, death, or property damage >$2,500 → report to DMV within 72 hours via Oregon Traffic Collision and Insurance Report. Source: ORS 811.725.
- **Work zone fines:** Double fines. Flaggers' instructions > posted signs/signals. Source: ORS 811.111, ODOT Work Zone Safety.
- **Slow traffic keep right:** Must use right lane (or drive as close as possible to right curb/edge) when driving slower than normal traffic speed, unless preparing to turn left. Source: ORS 811.130.
- **Bicycle lane parking:** Cannot stop, stand, or park in a bicycle lane or path. Momentary passenger/load/unload stop is the only exception. Source: ORS 811.550.

## Verified tricky rules (the bank's core)

- **School bus red lights:** stop before reaching bus from BOTH directions on undivided roads; remain stopped until red lights OFF.
- **Divided highway trick:** unpaved median/barrier = two roads → stop only if on bus's side. PAINTED median or turn lane = NOT two roads → ALL lanes stop.
- **Amber bus lights:** bus is about to stop to load/unload → prepare to stop.
- **Pedestrians:** crosswalk exists at EVERY intersection, marked or unmarked (imagine sidewalk lines extended). Stop and REMAIN stopped while pedestrian is in your lane, adjacent lane (incl. bike lane), or lane you're turning into. Signalized intersection: may turn when pedestrian is ≥6 ft from your lane; unsignalized: must be past your lane + next lane. Passing a vehicle stopped at a crosswalk is illegal. White cane/guide dog: remain stopped for entire crossing, even with green light.
- **Uncontrolled intersection:** vehicle on LEFT yields to vehicle on RIGHT (same at 4-way stops arriving together).
- **Left turn:** yield to oncoming until safe. Left from two-way onto ONE-way on red = legal after stop + yield; onto two-way = illegal.
- **Right on red:** legal after full stop unless sign prohibits; yield to pedestrians/traffic.
- **Roundabout:** yield to traffic inside AND exiting; signal right before exit; never stop inside.
- **U-turns prohibited:** signal-controlled intersections (unless sign permits), between intersections in a city, where not visible within 500 ft (city) / 1,000 ft (outside), at/on railroad crossings, where signed.
- **Turn signals:** ≥100 ft before turn/lane change in moving traffic.
- **Move-over:** multi-lane road + stopped vehicle with lights flashing → change lanes away OR slow ≥5 mph under limit. Applies to ANY stopped vehicle with hazard/warning lights, not just police.
- **Emergency vehicles:** pull right edge + stop; NEVER stop in an intersection — drive through, then pull right; stay ≥500 ft behind after it passes.
- **Phones:** holding OR using a mobile electronic device while driving is illegal; "driving" includes stopped at lights. Hands-free only 18+. Under 18: no mobile electronic device use at all. Single tap/swipe to activate/deactivate is allowed. Parked in a designated spot = legal.
- **Implied consent:** driving = agreed to breath/blood/urine test when asked; refusal → fine and/or suspension.
- **Zero tolerance:** under 21 = ANY detectable BAC fails; 21+ = 0.08%.
- **Bicycle passing:** >35 mph, pass only if enough room to prevent contact if rider falls into lane; yield to cyclists at intersections like vehicles.
- **Transit buses:** yield when bus signals re-entry from curb with flashing "YIELD" on rear.
- **Railroad:** no stop line → stop ≥15 ft from nearest rail. School buses/hazmat must stop at ALL crossings. Never drive around/under gates.
- **Fog/rain:** low beams (high beams reflect back).
- **Hydroplaning:** ease off gas, keep wheel straight, no hard braking.
- **School speed zone:** 20 mph from SCHOOL SPEED LIMIT 20 sign to END SCHOOL ZONE; flashing yellow = children arriving/leaving (7am–5pm school days applies to school-hours signs).
- **Following distance:** 2–4 seconds; over 30 mph → 4+ seconds.
- **Statutory speed limits:** 15 alleys/narrow residential; 20 business districts + school zones; 25 residential/parks; 55 default roads; 65 interstate varies.
- **Light rail/streetcar passing:** watch for pedestrians, pass with caution (manual's own sample Q).

## Question-writing notes

- 4 options, one clearly correct; distractors = common misconceptions (e.g. "stop only if children visible", "green light means go").
- Explanation after each answer + source tag; score threshold messaging mirrors real test (80% pass).
- The manual's embedded sample questions are the best "hardest typical" source.
