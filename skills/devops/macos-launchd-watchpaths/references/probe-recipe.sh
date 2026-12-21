#!/bin/bash
# Fire a probe job the way launchd does, and count only real fires.
# Usage: probe-recipe.sh <label> <watched-path> [seconds-between-tries]
set -u
LABEL="$1"; WATCH="$2"; GAP="${3:-15}"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
FIRED="${TMPDIR:-/tmp}/$LABEL-fired.log"
: >"$FIRED"

cat >"$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>$LABEL</string>
<key>ProgramArguments</key><array><string>/bin/bash</string><string>-c</string><string>date +%s >> $FIRED</string></array>
<key>WatchPaths</key><array><string>$WATCH</string></array>
<key>RunAtLoad</key><false/>
<key>ThrottleInterval</key><integer>10</integer>
</dict></plist>
EOF

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
sleep 1
launchctl bootstrap "gui/$(id -u)" "$PLIST"
sleep 2

for i in 1 2 3; do
  before=$(wc -l <"$FIRED")
  touch "$WATCH"
  sleep "$GAP"
  after=$(wc -l <"$FIRED")
  echo "try $i: +$((after - before))"
done

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
rm -f "$PLIST" "$FIRED"
