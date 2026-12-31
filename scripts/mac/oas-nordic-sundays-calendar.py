#!/usr/bin/env python3
"""Add the 2027 booked OAS Nordic Sundays to Calendar.app (calendar 'Calendar').
Individual events (not a recurrence) so the season's skip weeks stay exact.
Idempotent: skips any Sunday that already has a 'Skiing with OAS' event."""
import subprocess

EVENTS = [
    ("January", 17, "January 17, 2027"),
    ("January", 24, "January 24, 2027"),
    ("January", 31, "January 31, 2027"),
    ("February", 7, "February 7, 2027"),
    ("February", 14, "February 14, 2027"),
    ("February", 28, "February 28, 2027"),
    ("March", 7, "March 7, 2027"),
    ("March", 14, "March 14, 2027"),
    ("March", 28, "March 28, 2027"),
    ("April", 4, "April 4, 2027"),
    ("April", 11, "April 11, 2027"),
    ("April", 18, "April 18, 2027"),
]
MONTHNUM = {"January": 1, "February": 2, "March": 3, "April": 4}
NOTE = ("Community Nordic at Mt. Bachelor (with transportation). "
        "Bus from OAS: arrive 9:00 AM, depart 9:15 AM, return 1:30 PM.")


def run(script, timeout=120):
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


rc, out, err = run('''tell application "Calendar"
  set acc to {}
  tell calendar "Calendar"
    repeat with e in (every event whose summary is "Skiing with OAS")
      set s to start date of e
      if year of s is 2027 then set end of acc to ((month of s as integer) * 100 + (day of s))
    end repeat
  end tell
  return acc
end tell''')
print("dedup read rc:", rc, "| existing keys:", out[:400], "|", err[:150])
existing = {int(x) for x in out.split(",") if x.strip().isdigit()}

added, skipped = [], []
for mon, day, lit in EVENTS:
    key = MONTHNUM[mon] * 100 + day
    if key in existing:
        skipped.append(lit)
        continue
    script = f'''tell application "Calendar"
  tell calendar "Calendar"
    set newEvent to make new event with properties {{summary:"Skiing with OAS", start date:date "{lit} 10:00:00", end date:date "{lit} 12:30:00", allday event:false, description:"{NOTE}"}}
    return uid of newEvent
  end tell
end tell'''
    rc, out, err = run(script)
    status = "OK" if rc == 0 and out else f"FAIL rc={rc} {err[:120]}"
    print(f"{lit}: {status}")
    if rc == 0 and out:
        added.append(lit)

print("\nadded:", added)
print("skipped (already existed):", skipped)

rc, out, err = run('''tell application "Calendar"
  set out to ""
  tell calendar "Calendar"
    repeat with e in (every event whose summary is "Skiing with OAS")
      set s to start date of e
      if year of s is 2027 then
        if (month of s as integer) <= 5 then set out to out & (s as string) & " | " & (summary of e) & linefeed
      end if
    end repeat
  end tell
  return out
end tell''')
print("--- readback (all 'Skiing with OAS' Jan-May 2027) ---")
print(out)
if rc != 0:
    print("readback err:", err[:300])
