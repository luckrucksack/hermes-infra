#!/usr/bin/env python3
"""rail-apply — make every profile's auxiliary rail match its declaration.

The declared rail lives in ~/.hermes/aux-rail-policy.json. Before this script the
declaration had a checker (`fleet-check --only rail`) and no apply path, so drift could
only be reported, never corrected: a second writer that rewrote auxiliary.*.fallback_chain
was the only thing actually writing, and it won every argument. A declaration with no
reconciler is a comment.

This is idempotent and writes only what differs, through `hermes config set`, so the
config schema, the backup rotation and the pinning rules stay the CLI's business.

    rail-apply            report drift; exit 3 when drift exists, 0 when converged
    rail-apply --apply    write the declared value wherever it differs
    rail-apply --json     machine-readable
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERMES_HOME = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
POLICY = HERMES_HOME / "aux-rail-policy.json"


def hermes_cli() -> str:
    """The hermes entrypoint. The install keeps its own shim; PATH is not guaranteed."""
    found = shutil.which("hermes")
    if found:
        return found
    for candidate in (HERMES_HOME / "hermes-agent" / ".hermes" / "bin" / "hermes",
                      HERMES_HOME / "bin" / "hermes"):
        if candidate.exists():
            return str(candidate)
    print("rail-apply: cannot find the hermes CLI, so it cannot write the rail", file=sys.stderr)
    print("rail-apply: exiting 2 — a reconciler that cannot write must not report a "
          "converged rail", file=sys.stderr)
    raise SystemExit(2)


def load_policy() -> dict:
    try:
        return json.loads(POLICY.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"rail-apply: cannot read the declaration at {POLICY}: {exc}", file=sys.stderr)
        print("rail-apply: exiting 2 — a reconciler that cannot read the declaration "
              "must not report a converged rail", file=sys.stderr)
        raise SystemExit(2)


def want_for(slot: str, policy: dict) -> tuple[str, str] | None:
    exceptions = policy.get("exceptions") or {}
    if slot in exceptions:
        spec = exceptions[slot] or {}
        return (str(spec.get("provider") or ""), str(spec.get("model") or ""))
    rail = policy.get("rail") or {}
    if not rail:
        return None
    return (str(rail.get("provider") or ""), str(rail.get("model") or ""))


def config_set(profile: str, key: str, value: str) -> tuple[bool, str]:
    cmd = [hermes_cli()]
    if profile != "default":
        cmd += ["-p", profile]
    cmd += ["config", "set", key, value]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, cwd=str(HERMES_HOME))
    except OSError as exc:
        return False, f"{type(exc).__name__}: {exc}"
    if done.returncode != 0:
        lines = (done.stderr or done.stdout).strip().splitlines()
        return False, lines[-1] if lines else f"exit {done.returncode}"
    return True, ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Reconcile every profile's auxiliary rail")
    parser.add_argument("--apply", action="store_true", help="write the declared value")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    policy = load_policy()
    chain = policy.get("fallback_chain") or []
    legs = [str(x) for x in (policy.get("fallback_legs") or [])]
    chain_providers = [str(leg.get("provider")) for leg in chain]
    chain_json = json.dumps([{"provider": leg.get("provider"), "model": leg.get("model")}
                             for leg in chain], separators=(",", ":"))

    import yaml  # the wrapper guarantees an interpreter that has it

    files = [("default", HERMES_HOME / "config.yaml")]
    for path in sorted(glob.glob(str(HERMES_HOME / "profiles" / "*" / "config.yaml"))):
        files.append((Path(path).parent.name, Path(path)))

    drift: list[dict] = []
    written: list[str] = []
    failures: list[str] = []

    for profile, path in files:
        try:
            config = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, ValueError) as exc:
            failures.append(f"{profile}: unreadable config ({exc})")
            continue
        for slot, spec in sorted((config.get("auxiliary") or {}).items()):
            if not isinstance(spec, dict):
                continue
            want = want_for(slot, policy)
            if want:
                got = (str(spec.get("provider") or "auto"), str(spec.get("model") or ""))
                if got != want:
                    drift.append({"profile": profile, "slot": slot, "field": "provider/model",
                                  "live": f"{got[0]}/{got[1]}", "declared": f"{want[0]}/{want[1]}"})
                    if args.apply:
                        for key, value in (("provider", want[0]), ("model", want[1])):
                            ok, why = config_set(profile, f"auxiliary.{slot}.{key}", value)
                            (written if ok else failures).append(
                                f"{profile} {slot}.{key}={value}" if ok else f"{profile} {slot}.{key}: {why}")
            live_chain = [str(leg.get("provider")) for leg in (spec.get("fallback_chain") or [])
                          if isinstance(leg, dict)]
            if legs and live_chain != chain_providers:
                drift.append({"profile": profile, "slot": slot, "field": "fallback_chain",
                              "live": ",".join(live_chain) or "(none)",
                              "declared": ",".join(chain_providers)})
                if args.apply:
                    ok, why = config_set(profile, f"auxiliary.{slot}.fallback_chain", chain_json)
                    (written if ok else failures).append(
                        f"{profile} {slot}.fallback_chain" if ok else f"{profile} {slot}.fallback_chain: {why}")

    if args.json:
        print(json.dumps({"drift": drift, "written": written, "failures": failures,
                          "profiles": len(files)}, indent=1))
        return 0 if not drift else 3

    print(f"rail-apply — {len(files)} profiles, {len(drift)} drift item(s)"
          f"{', ' + str(len(written)) + ' written' if args.apply else ''}")
    for item in drift:
        print(f"  {item['profile']:<30} {item['slot']:<20} {item['field']:<16} "
              f"live {item['live']} -> declared {item['declared']}")
    for line in written:
        print(f"  wrote {line}")
    for line in failures:
        print(f"  FAILED {line}")
    if failures:
        return 1
    if drift and not args.apply:
        print("  run `rail-apply --apply` to write the declared values")
        return 3
    if not drift:
        print("  CONVERGED — every profile matches the declaration")
    return 0


if __name__ == "__main__":
    sys.exit(main())
