#!/bin/sh
# Does the code-guard block in arch-watch.sh speak exactly when it should?
#
# Run against a copy of arch-watch.sh whose sourced notify() is replaced by a
# recorder, so a test can never spend a real notification. The launchd job is
# booted out for the window (otherwise it fires on the same hook events and the
# real notify would go out).
set -u
SCR="$HOME/.hermes/cache/scratch/code-guard-test"
RUN="$HOME/.hermes/run/code-guard-hook"
LOG="$HOME/.hermes/logs/arch-watch.log"
CALLS="$SCR/notify-calls.txt"
REPO="$HOME/Coding/dnd_dictator"
pass=0; fail=0
ok(){ printf 'PASS  %s\n' "$1"; pass=$((pass+1)); }
no(){ printf 'FAIL  %s\n' "$1"; fail=$((fail+1)); }
hr(){ printf '\n---------------------------------------- %s\n' "$1"; }
UID_=$(id -u)
restore(){
  "$HOME/.hermes/bin/code-guard-hook-install" >/dev/null 2>&1
  launchctl print gui/$UID_/com.hermes.arch-watch >/dev/null 2>&1 || \
    launchctl bootstrap gui/$UID_ "$HOME/Library/LaunchAgents/com.hermes.arch-watch.plist" 2>/dev/null
}
trap restore EXIT

# Fresh copy of the live script, with notify() recorded instead of sent.
python3 - "$HOME/.hermes/scripts/arch/arch-watch.sh" "$SCR/arch-watch-test.sh" <<'PY'
import sys
src = open(sys.argv[1]).read()
line = '[ -f "$H/scripts/notify/notify.sh" ] && . "$H/scripts/notify/notify.sh"'
assert src.count(line) == 1, f"expected one source line, found {src.count(line)}"
stub = ('notify() { printf "%s\\t%s | %s\\n" "$(date +%F_%T)" "$1" "$2" '
        '>> "$HOME/.hermes/cache/scratch/code-guard-test/notify-calls.txt"; }')
open(sys.argv[2], "w").write(src.replace(line, stub))
PY
chmod +x "$SCR/arch-watch-test.sh"

launchctl bootout gui/$UID_/com.hermes.arch-watch 2>/dev/null
i=0
while [ $i -lt 15 ]; do
  launchctl print gui/$UID_/com.hermes.arch-watch >/dev/null 2>&1 || break
  launchctl bootout gui/$UID_/com.hermes.arch-watch 2>/dev/null
  sleep 2; i=$((i+1))
done
launchctl print gui/$UID_/com.hermes.arch-watch >/dev/null 2>&1 && { echo "job still loaded, aborting"; exit 1; }
echo "launchd job booted out for the test window"

rm -f "$RUN/state" "$RUN/last.sig" "$CALLS"
run(){ "$SCR/arch-watch-test.sh" >/dev/null 2>&1; }
notices(){ n=$(grep -c 'commit gate' "$CALLS" 2>/dev/null); echo "${n:-0}"; }
state(){ cat "$RUN/state" 2>/dev/null || echo '(none)'; }
cgnotices(){ [ -f "$CALLS" ] && grep 'commit gate' "$CALLS" | sed 's/^/    /' || true; }

hr "A. clean, with no prior state -- silent baseline"
run
n=$(notices)
[ "$n" -eq 0 ] && ok "a clean first run says nothing" || no "a clean first run notified $n time(s)"
[ "$(state)" = "ok" ] && ok "the state file records ok" || no "state is $(state)"

hr "A2. clean again -- still silent"
before=$(notices); run; after=$(notices)
[ "$after" -eq "$before" ] && ok "a second clean run says nothing" || no "a clean run after a clean run notified"

hr "B. one hook deleted"
rm -f "$REPO/.git/hooks/pre-commit"
before=$(notices); run; after=$(notices)
cgnotices
[ "$after" -eq $((before+1)) ] && ok "the deletion is reported once" || no "expected one notice, got $((after-before))"
case "$(state)" in drift*) ok "the state file records drift" ;; *) no "state is $(state)" ;; esac
grep -q 'code-guard hook: drift' "$LOG" && ok "the log carries the drift line" || no "no drift line in the log"

hr "B2. still deleted -- deduped"
before=$(notices); run; after=$(notices)
[ "$after" -eq "$before" ] && ok "the same drift does not notify twice" || no "the drift notified again"

hr "C. reinstalled"
"$HOME/.hermes/bin/code-guard-hook-install" >/dev/null
before=$(notices); run; after=$(notices)
cgnotices
[ "$after" -eq $((before+1)) ] && ok "the recovery is reported once" || no "expected one notice, got $((after-before))"
[ "$(state)" = "ok" ] && ok "the state file is ok again" || no "state is $(state)"

hr "C2. clean after the recovery -- silent"
before=$(notices); run; after=$(notices)
[ "$after" -eq "$before" ] && ok "the recovery notice does not repeat" || no "the recovery notice repeated"

hr "D. one hook edited"
printf '# drift\n' >> "$HOME/hermes-webui/.git/hooks/pre-commit"
before=$(notices); run; after=$(notices)
cgnotices
[ "$after" -eq $((before+1)) ] && ok "an edited copy is reported" || no "the edit went unreported"
grep -q 'differs from the stub' "$RUN/last.txt" && ok "the report names the differing sha" || no "the report is vague"
"$HOME/.hermes/bin/code-guard-hook-install" >/dev/null
run

hr "E. the installer gone"
mv "$HOME/.hermes/bin/code-guard-hook-install" "$SCR/installer.away"
before=$(notices); run; after=$(notices)
cgnotices
[ "$after" -eq $((before+1)) ] && ok "a missing installer is reported" || no "a missing installer went unreported"
mv "$SCR/installer.away" "$HOME/.hermes/bin/code-guard-hook-install"
chmod +x "$HOME/.hermes/bin/code-guard-hook-install"
rm -f "$RUN/state"
run

launchctl bootstrap gui/$UID_ "$HOME/Library/LaunchAgents/com.hermes.arch-watch.plist" 2>/dev/null
hr "summary"
printf 'passed %s, failed %s\n' "$pass" "$fail"
"$HOME/.hermes/bin/code-guard-hook-install" --check
[ "$fail" -eq 0 ]
