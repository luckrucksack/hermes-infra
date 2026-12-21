#!/usr/bin/env python3
"""Book all Wed/Sun OAS Community Nordic (Mt Bachelor, with Transportation) dates
on The Flybook package page in Safari, via the cua-driver CLI.

Self-verifying: each date's chip text is checked before Add to Cart; page states
are checked after navigation. Aborts on the first failure. Logs to stdout.
"""
import json, subprocess, sys, time

CD = "/Users/chriscoon/.hermes/tools/cua-driver-0.52.0-darwin-arm64/CuaDriver.app/Contents/MacOS/cua-driver"
SESSION = "oas"
PID, WID = 69009, 213

def call(tool, args, timeout=200):
    a = dict(args); a["session"] = SESSION
    r = subprocess.run([CD, "call", tool, json.dumps(a)], capture_output=True, text=True, timeout=timeout)
    try:
        return json.loads(r.stdout)
    except Exception as e:
        return {"parse_error": str(e), "raw": r.stdout[:800], "stderr": r.stderr[:400]}

def batch(steps, note, soft=False):
    t0 = time.time()
    d = call("run_steps", {"pid": PID, "window_id": WID, "steps": steps, "observe": {}})
    ok = d.get("ok", d.get("executed") is not None and d.get("failed_step") is None)
    dur = round(time.time() - t0, 1)
    log = f"[{note}] ok={ok} executed={d.get('executed')} failed={d.get('failed_step')} {dur}s"
    print(log, flush=True)
    if isinstance(d.get("steps"), list):
        for s in d["steps"]:
            if not s.get("ok", True):
                print("   STEP FAIL:", s.get("index"), (s.get("message") or "")[:300], flush=True)
    if not ok:
        print("   RAW:", json.dumps(d)[:900], flush=True)
        if soft:
            return d
        sys.exit(f"ABORT at {note}")
    return d

def click_steps_setup(month):
    return [
        {"tool": "click", "args": {"role": "popupbutton", "name": "Please Select Quantity"}, "timeout_ms": 6000},
        {"tool": "click", "args": {"role": "menuitem", "name": "1", "delivery_mode": "foreground"}, "timeout_ms": 6000},
        {"tool": "click", "args": {"role": "popupbutton", "name": "December"}, "timeout_ms": 6000},
        {"tool": "click", "args": {"role": "menuitem", "name": month, "delivery_mode": "foreground"}, "timeout_ms": 6000},
    ]

def read_elements():
    d = call("get_window_state", {"pid": PID, "window_id": WID, "max_elements": 400,
                                  "include_screenshot": False, "tree_format": "elements"})
    return d

def nth_map(els, days):
    """For each target day: count exact statictext matches in tree order;
    find the match that has AXPress in the calendar area; nth = its ordinal."""
    from collections import defaultdict
    occ = defaultdict(list)
    for e in sorted(els, key=lambda x: x.get("element_index", 0)):
        lab = (e.get("label") or "").strip()
        if lab.isdigit() and len(lab) <= 2:
            occ[lab].append(e)
    out = {}
    for day in days:
        lst = occ.get(str(day), [])
        hit = None
        for k, e in enumerate(lst):
            fr = e.get("frame") or {}
            act = e.get("actions") or []
            if "AXPress" in act and 1040 < fr.get("x", 0) < 1400 and 900 < fr.get("y", 0) < 1600:
                hit = k; break
        out[day] = hit  # None means not bookable/visible
    return out

def ensure_package_page(max_attempts=7):
    for i in range(max_attempts):
        d = call("get_window_state", {"pid": PID, "window_id": WID, "max_elements": 140,
                                      "include_screenshot": False})
        title = (d.get("window_title") or "")
        md = d.get("tree_markdown") or ""
        if "Book Your Package" in md:
            print(f"  at package page (attempt {i})", flush=True)
            return True
        print(f"  navigating home (title={title!r}, attempt {i})", flush=True)
        if "REGISTER HERE" in md:
            batch([{"tool": "click", "args": {"role": "button", "name": "REGISTER HERE", "nth": 0}, "timeout_ms": 8000}], "nav: register", soft=True)
        elif "Keep Shopping" in md:
            batch([{"tool": "click", "args": {"role": "button", "name": "Keep Shopping"}, "timeout_ms": 8000}], "nav: keepshopping", soft=True)
        else:
            batch([{"tool": "click", "args": {"role": "button", "name": "Go back"}, "timeout_ms": 8000}], "nav: back", soft=True)
        time.sleep(3)
    return False

def force_fresh_package():
    """From a mid-month page (e.g. after an 'unavailable' error), navigate via
    Keep Shopping link -> List View -> REGISTER HERE -> fresh package page."""
    d = call("get_window_state", {"pid": PID, "window_id": WID, "max_elements": 140,
                                  "include_screenshot": False})
    md = d.get("tree_markdown") or ""
    if "Keep Shopping" in md:
        batch([{"tool": "click", "args": {"role": "link", "name": "Keep Shopping"}, "timeout_ms": 8000}], "fresh: keepshopping link", soft=True)
        time.sleep(3)
    return ensure_package_page()

MONTHS = [
    ("February", "FEB", [24, 28]),
    ("March", "MAR", [3, 7, 10, 14, 17, 24, 28, 31]),
    ("April", "APR", [4, 7, 11, 14, 18, 21, 25, 28]),
    ("May", "MAY", [2, 5, 9, 12, 16, 19, 23, 26, 30]),
]

def date_steps(month, abbrev, day, nth, include_setup):
    steps = []
    if include_setup:
        steps += click_steps_setup(month)
    steps += [
        {"tool": "click", "args": {"role": "statictext", "name": str(day), "nth": nth}, "timeout_ms": 8000},
        {"expect": [{"text": f"{abbrev} {day}, 2027", "timeout_ms": 6000}]},
        {"tool": "click", "args": {"role": "button", "name": "Add to Cart"}, "timeout_ms": 8000},
        {"expect": [{"role": "button", "name": "Keep Shopping", "timeout_ms": 10000}]},
    ]
    return steps

def main():
    print("getting to the package page…", flush=True)
    if not ensure_package_page():
        sys.exit("ABORT: could not reach the package page")

    for month, abbrev, days in MONTHS:
        print(f"=== {month} ===", flush=True)
        # setup-only batch: set quantity + month, leave page ready
        batch(click_steps_setup(month) + [
            {"expect": [{"text": f"{month}, 2027", "timeout_ms": 8000}]},
        ], f"{month} setup")
        # read grid, compute nth
        d = read_elements()
        els = d.get("elements")
        if not els:
            print("READ FAILED:", json.dumps(d)[:500]); sys.exit(1)
        nm = nth_map(els, days)
        print(f"  nth map: {nm}", flush=True)
        first = True
        for day in days:
            nth = nm.get(day)
            if nth is None:
                print(f"  skip {abbrev} {day}: not bookable (no press cell)", flush=True)
                continue
            chip_idx = 1 if first else 5
            r = batch(date_steps(month, abbrev, day, nth, include_setup=not first),
                      f"{abbrev} {day}", soft=True)
            if r.get("failed_step") is not None:
                raw = json.dumps(r)
                if r.get("failed_step") == chip_idx and "unavailable" in raw:
                    print(f"  SKIP {abbrev} {day}: package unavailable for that date", flush=True)
                    if not force_fresh_package():
                        sys.exit(f"ABORT: could not reach fresh package page after skip {abbrev} {day}")
                    # page is fresh now; next date needs full setup
                    first = False
                    continue
                sys.exit(f"ABORT at {abbrev} {day}")
            if not ensure_package_page():
                sys.exit(f"ABORT: could not reach package page after {abbrev} {day}")
            first = False
    print("ALL DONE", flush=True)

if __name__ == "__main__":
    main()
