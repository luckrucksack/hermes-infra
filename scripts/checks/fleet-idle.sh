#!/bin/bash
# fleet-idle.sh — is any bot mid-turn? Exit 0 idle, 1 busy, 2 cannot look.
#
# Why this exists: a restart is the one step that destroys the work it is deploying
# around, and the fleet is easy to misread as idle. Two traps make that easy:
#   * every profile keeps its own state.db under profiles/<name>/ — the shared
#     state.db carries the default profile's sessions only — so a check that reads
#     one database is blind to a run in the other nine;
#   * a -wal file's mtime is not liveness: the gateway touches every profile's
#     database about once a minute whether or not a turn is running, so a "quiet for
#     N seconds" test on it passes while a five-minute build is still going.
# The signal is the sessions' own last_activity_at, which a turn updates constantly:
# through a stream, a tool call, a compaction, a long build.
#
#   fleet-idle.sh                     # exit 0 when every profile is quiet
#   fleet-idle.sh --quiet-seconds 300 # how long a profile must have been silent
#   fleet-idle.sh --json              # machine-readable
#   fleet-idle.sh --home DIR          # probe another tree (tests, snapshots)
set -u

QUIET=120
JSON=0
HOME_DIR="${HERMES_HOME:-$HOME/.hermes}"

while [ $# -gt 0 ]; do
    case "$1" in
        --quiet-seconds) QUIET="${2:-120}"; shift 2 ;;
        --home) HOME_DIR="${2:-}"; shift 2 ;;
        --json) JSON=1; shift ;;
        -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
        *) echo "fleet-idle: unknown argument $1" >&2; exit 2 ;;
    esac
done

PY=$(command -v python3)
if [ -z "$PY" ]; then
    echo "fleet-idle: cannot look — no python3 on PATH" >&2
    exit 2
fi

"$PY" - "$HOME_DIR" "$QUIET" "$JSON" <<'PY'
import glob, json, os, sqlite3, sys, time

home, quiet, as_json = sys.argv[1], float(sys.argv[2]), sys.argv[3] == "1"

dbs = [("default", os.path.join(home, "state.db"))]
dbs += [(os.path.basename(os.path.dirname(p)), p)
        for p in sorted(glob.glob(os.path.join(home, "profiles", "*", "state.db")))]

now = time.time()
read, unread, busy = 0, [], []
for name, path in dbs:
    if not os.path.exists(path):
        continue
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=2)
        row = con.execute(
            "SELECT coalesce(last_activity_description,''), coalesce(last_activity_at,0)"
            " FROM sessions WHERE coalesce(last_activity_at,0) > 0"
            " ORDER BY last_activity_at DESC LIMIT 1").fetchone()
        con.close()
    except Exception as exc:                       # a database we cannot read is a blind spot
        unread.append("%s: %s" % (name, exc))
        continue
    read += 1
    if not row:
        continue
    desc, at = row
    age = now - at
    if age < quiet:
        busy.append({"profile": name, "age_s": int(age), "what": desc or "no description"})

if read == 0 and not unread:
    print("fleet-idle: cannot look — no state.db under %s" % home)
    sys.exit(2)

if as_json:
    print(json.dumps({"idle": not busy and not unread, "profiles_read": read,
                      "quiet_seconds": int(quiet), "busy": busy, "unreadable": unread}))
elif busy:
    print("busy — %d of %d profile(s) live:" % (len(busy), read))
    for b in busy:
        print("  %s  %ss  %s" % (b["profile"], b["age_s"], b["what"]))
elif unread:
    print("cannot look — %s" % "; ".join(unread))
else:
    print("idle — %d profile(s) read, each quiet for %ss or more" % (read, int(quiet)))

if busy:
    sys.exit(1)
sys.exit(2 if unread else 0)
PY
