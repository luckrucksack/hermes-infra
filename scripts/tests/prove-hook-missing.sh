#!/bin/sh
# What the gate does when the thing it points at is gone, and whether a copy that
# has drifted is findable.
#
# Hermes measured M1: a dangling symlink makes git run nothing, print nothing, and
# create the commit. M2-M5 measure the real-file alternative against it, using the
# stub the installer actually writes. M6-M7 ask whether drift is detectable at all.
#
# Nothing here touches ~/.hermes/bin: the stub resolves $HOME, so a throwaway HOME
# is how a missing body or tool is simulated.
set -u
R="$HOME/.hermes/cache/scratch/code-guard-test/repo"
REALBIN="$HOME/.hermes/bin"
INSTALL="$REALBIN/code-guard-hook-install"
pass=0; fail=0
ok(){ printf 'PASS  %s\n' "$1"; pass=$((pass+1)); }
no(){ printf 'FAIL  %s\n' "$1"; fail=$((fail+1)); }
hr(){ printf '\n---------------------------------------- %s\n' "$1"; }
cd "$R" || exit 1

BASE=$(git rev-list --max-parents=0 HEAD)
poison(){ git reset -q; git checkout -q -- .; rm -f adv*.py notes.md
  printf '\nimport time\n\ndef wait_for_push():\n    time.sleep(5)  # temporary until the endpoint supports push\n' >> p.py  # bound: this line IS the fixture that must trip code-guard (test: prove-hook-missing.sh, 2026-12-21)
  git add p.py; }
reset_repo(){ git reset -q --hard "$BASE"; }
TMPHOME=$(mktemp -d "$HOME/.hermes/cache/scratch/code-guard-test/home.XXXXXX")
mkdir -p "$TMPHOME/.hermes/bin"

hr "M1. hook is a symlink whose target is gone"
reset_repo
rm -f .git/hooks/pre-commit
ln -sfn /nonexistent/code-guard-hook .git/hooks/pre-commit
poison
before=$(git rev-parse HEAD)
out=$(git commit -m "M1 dangling symlink" 2>&1); rc=$?
after=$(git rev-parse HEAD)
printf '    output: %s\n' "${out:-(nothing)}"
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 0 ] && ok "git returns 0 with a dangling hook symlink" || no "rc was $rc, not 0"
[ "$before" != "$after" ] && ok "the commit WAS created, silently" || no "the commit was not created"
printf '%s' "$out" | grep -qi 'code-guard\|hook' && no "git warned about the hook" || ok "git warned about nothing"
printf '    HEAD now %s (was %s)\n' "$(echo "$after" | cut -c1-8)" "$(echo "$before" | cut -c1-8)"

hr "M2. real file, three-line exec stub, body gone"
reset_repo
rm -f .git/hooks/pre-commit
cat > .git/hooks/pre-commit <<'EOF'
#!/bin/sh
exec "$HOME/.hermes/bin/code-guard-hook" "$@"
EOF
chmod +x .git/hooks/pre-commit
poison
before=$(git rev-parse HEAD)
out=$(HOME="$TMPHOME" git commit -m "M2 three-line stub, body gone" 2>&1); rc=$?
after=$(git rev-parse HEAD)
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -ne 0 ] && ok "a missing body makes the commit fail (rc=$rc)" || no "the commit succeeded anyway"
[ "$before" = "$after" ] && ok "no commit was created" || no "a commit was created"
printf '%s' "$out" | grep -qi 'no such file\|cannot execute' && ok "sh named the missing file" || no "sh said nothing useful"

hr "M3. the installer's stub, body gone"
reset_repo
rm -f .git/hooks/pre-commit
"$INSTALL" "$R" >/dev/null
poison
before=$(git rev-parse HEAD)
out=$(HOME="$TMPHOME" git commit -m "M3 installer stub, body gone" 2>&1); rc=$?
after=$(git rev-parse HEAD)
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -ne 0 ] && ok "a missing body makes the commit fail (rc=$rc)" || no "the commit succeeded anyway"
[ "$before" = "$after" ] && ok "no commit was created" || no "a commit was created"
printf '%s' "$out" | grep -q 'the gate is not installed' && ok "the message says what is wrong" || no "the message does not say what is wrong"
printf '%s' "$out" | grep -q 'no-verify' && ok "the message carries the bypass" || no "the message carries no bypass"

hr "M4. the installer's stub, body and tool present -- the gate must still work"
ln -sfn "$REALBIN/code-guard-hook" "$TMPHOME/.hermes/bin/code-guard-hook"
ln -sfn "$REALBIN/code-guard" "$TMPHOME/.hermes/bin/code-guard"
poison
before=$(git rev-parse HEAD)
out=$(HOME="$TMPHOME" git commit -m "M4 poisoned, stub wired" 2>&1); rc=$?
after=$(git rev-parse HEAD)
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -ne 0 ] && ok "the poisoned commit is still refused through the stub" || no "the stub let it through"
[ "$before" = "$after" ] && ok "no commit was created" || no "a commit was created"
printf '%s' "$out" | grep -q 'justified-timer' && ok "the finding still prints" || no "the finding did not print"
reset_repo
printf '\ndef double(x):\n    return x * 2\n' >> q.py
git add q.py
out=$(HOME="$TMPHOME" git commit -m "M4 clean, stub wired" 2>&1); rc=$?
[ "$rc" -eq 0 ] && ok "a clean commit still goes through the stub" || no "the stub blocked a clean commit (rc=$rc)"

hr "M5. the installer's stub, body present, the tool gone"
reset_repo
rm -f "$TMPHOME/.hermes/bin/code-guard"
poison
before=$(git rev-parse HEAD)
out=$(HOME="$TMPHOME" git commit -m "M5 tool gone" 2>&1); rc=$?
after=$(git rev-parse HEAD)
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -ne 0 ] && ok "a missing tool is loud and blocks (rc=$rc)" || no "a missing tool let the commit through"
[ "$before" = "$after" ] && ok "no commit was created" || no "a commit was created"
printf '%s' "$out" | grep -q 'the gate is not installed' && ok "the message names the tool" || no "the message is vague"

hr "M6. is a drifted or deleted copy findable"
reset_repo
rm -f .git/hooks/pre-commit
"$INSTALL" "$R" >/dev/null
"$INSTALL" --check "$R" >/dev/null 2>&1 && ok "a clean install checks clean" || no "a clean install reports drift"
printf '# someone edited this copy\n' >> .git/hooks/pre-commit
out=$("$INSTALL" --check "$R" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
[ "$rc" -eq 1 ] && ok "an edited copy is reported as drift (rc=1)" || no "an edited copy went unreported (rc=$rc)"
printf '%s' "$out" | grep -q 'differs from the stub' && ok "the report says how it differs" || no "the report is vague"
rm -f .git/hooks/pre-commit
out=$("$INSTALL" --check "$R" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
[ "$rc" -eq 1 ] && ok "a deleted hook is reported (rc=1)" || no "a deleted hook went unreported (rc=$rc)"
printf '%s' "$out" | grep -q 'no commit gate' && ok "the report says the repo has no gate" || no "the report is vague"
"$INSTALL" "$R" >/dev/null
"$INSTALL" --check "$R" >/dev/null 2>&1 && ok "reinstalling clears the drift" || no "reinstalling did not clear it"

hr "M7. a symlink in place of the real file is itself reported"
rm -f .git/hooks/pre-commit
ln -sfn "$REALBIN/code-guard-hook" .git/hooks/pre-commit
out=$("$INSTALL" --check "$R" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
[ "$rc" -eq 1 ] && ok "the symlink is reported even though it resolves (rc=1)" || no "the symlink passed as clean"
printf '%s' "$out" | grep -q 'not the real file' && ok "the report says why" || no "the report is vague"
"$INSTALL" "$R" >/dev/null
"$INSTALL" --check "$R" >/dev/null 2>&1 && ok "installing over the symlink restores the real file" || no "still drifting"

reset_repo
rm -rf "$TMPHOME"
hr "summary"
printf 'passed %s, failed %s\n' "$pass" "$fail"
[ "$fail" -eq 0 ]
