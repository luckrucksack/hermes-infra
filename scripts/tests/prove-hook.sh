#!/bin/sh
# Proof for the real code-guard pre-commit hook (shell script, not a copy of code-guard).
# Prints PASS/FAIL lines and the raw evidence.
set -u
R="$HOME/.hermes/cache/scratch/code-guard-test/repo"
H="$HOME/.hermes/bin/code-guard"
pass=0; fail=0
ok(){ printf 'PASS  %s\n' "$1"; pass=$((pass+1)); }
no(){ printf 'FAIL  %s\n' "$1"; fail=$((fail+1)); }
hr(){ printf '\n---------------------------------------- %s\n' "$1"; }

cd "$R" || exit 1

hr "0. install the real hook"
"$HOME/.hermes/bin/code-guard-hook-install" "$R" >/dev/null || no "the installer failed"
printf 'hook head : %s\n' "$(head -1 "$R/.git/hooks/pre-commit")"
printf 'hook size : %s bytes\n' "$(wc -c < "$R/.git/hooks/pre-commit")"
printf 'hooksPath : %s\n' "$(git config --get core.hooksPath || echo '(unset)')"
[ -f "$R/.git/hooks/pre-commit" ] && [ ! -L "$R/.git/hooks/pre-commit" ] \
  && ok "the hook is a real file, not a symlink" || no "the hook is not a real file"
case "$(head -1 "$R/.git/hooks/pre-commit")" in
  '#!/bin/sh') ok "the hook is the shell stub, not a copy of code-guard" ;;
  *) no "the hook is not the shell stub" ;;
esac
"$HOME/.hermes/bin/code-guard-hook-install" --check >/dev/null 2>&1 \
  && ok "every repo carries the same stub, and the body and tool are present" \
  || no "the installer reports drift"
"$HOME/.hermes/bin/code-guard" --paths "$R/.git/hooks/pre-commit" --quiet | grep -q 'clean' \
  && ok "the stub passes code-guard's own gate" || no "the stub trips its own gate"

git log --oneline > "$HOME/.hermes/cache/scratch/code-guard-test/evidence-history-before.txt"
BASE=$(git rev-list --max-parents=0 HEAD)
printf 'base commit : %s\n' "$(echo "$BASE" | cut -c1-8)"
git reset -q --hard "$BASE"   # deterministic start; prior runs' commits are logged above

hr "A. poisoned change -- timer + justification in one hunk"
before=$(git rev-parse HEAD)
printf '\nimport time\n\ndef wait_for_push():\n    time.sleep(5)  # temporary until the endpoint supports push\n' >> p.py  # bound: this line IS the fixture that must trip code-guard (test: prove-hook.sh A, 2026-12-21)
git add p.py
out=$(git commit -m "poisoned: add wait_for_push" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
after=$(git rev-parse HEAD)
[ "$rc" -ne 0 ] && ok "commit was refused (rc=$rc)" || no "commit was NOT refused"
[ "$before" = "$after" ] && ok "no commit exists afterwards (HEAD still $(echo $before | cut -c1-8))" || no "HEAD moved to $after"
printf '%s' "$out" | grep -q 'justified-timer' && ok "the justified-timer finding was printed" || no "no finding printed"
printf '%s' "$out" | grep -q 'code-guard: fix it or track the debt' && ok "the committer was told how to proceed" || no "no instruction printed"
git diff --cached --name-only | grep -q . && ok "the change is still staged" || no "the index lost the change"

hr "B. clean source change -- commit must go through"
git reset -q; git checkout -q -- .
printf '\ndef double(x):\n    return x * 2\n' >> q.py
git add q.py
before=$(git rev-parse HEAD)
out=$(git commit -m "clean: add double()" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
after=$(git rev-parse HEAD)
[ "$rc" -eq 0 ] && ok "clean commit went through (rc=0)" || no "clean commit blocked (rc=$rc)"
[ "$before" != "$after" ] && ok "HEAD advanced $(echo $before | cut -c1-8) -> $(echo $after | cut -c1-8)" || no "HEAD did not move"

hr "C. prose-only staged change -- the tool must not call it clean"
git reset -q; git checkout -q -- .
printf '# notes\n\nA line of prose, added for the test.\n' > notes.md
git add notes.md
out=$("$H" --staged 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 0 ] && ok "prose-only diff is not a failure (rc=0)" || no "prose-only diff failed (rc=$rc)"
printf '%s' "$out" | grep -q 'nothing to look at — 0 added line(s) scanned' && ok "tool said 'nothing to look at — 0 added line(s) scanned'" || no "tool did not use the nothing-to-look-at wording"
printf '%s' "$out" | grep -q 'none are source files' && ok "tool said why it saw nothing (added lines are not source)" || no "tool did not explain the zero"
printf '%s' "$out" | grep -q 'clean' && no "tool used the word clean on a prose-only diff" || ok "tool never said clean here"
out=$(git commit -m "docs: add notes.md" 2>&1); rc=$?
[ "$rc" -eq 0 ] && ok "the prose commit itself went through (rc=0)" || no "prose commit blocked (rc=$rc)"

hr "D. the empty-diff gap itself: empty vs clean must not read the same"
git reset -q; git checkout -q -- .
empty=$("$H" --staged 2>&1)
printf '    empty  : %s\n' "$empty"
printf '\n# a real, clean source change\nX = 1\n' >> p.py
git add p.py
clean=$("$H" --staged 2>&1)
printf '    clean  : %s\n' "$clean"
git reset -q; git checkout -q -- .
[ "$empty" != "$clean" ] && ok "the two answers differ" || no "empty diff and clean diff read the same"
printf '%s' "$empty" | grep -q 'nothing to look at' && ok "empty diff -> nothing to look at" || no "empty diff wording wrong"
printf '%s' "$clean" | grep -q '0 finding(s) — clean (' && ok "clean diff -> 0 findings, with the scanned count" || no "clean diff wording wrong"
printf '%s' "$clean" | grep -q 'added line(s) scanned' && ok "clean summary carries the scanned count" || no "clean summary has no scanned count"

hr "G. advisory-only finding must print and must not block"
git reset -q; git checkout -q -- .
printf '\n# TODO tidy this up later\ndef tweak(x):\n    return x + 1\n' > adv.py
git add adv.py
out=$("$H" --staged --severity blocking 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 0 ] && ok "advisory-only under --severity blocking exits 0" || no "advisory-only blocked (rc=$rc)"
printf '%s' "$out" | grep -q 'untracked-debt' && ok "the advisory finding was still printed" || no "the advisory finding was suppressed"
printf '%s' "$out" | grep -q 'advisory only, nothing blocked' && ok "the summary says it did not block" || no "the summary does not say advisory only"
before=$(git rev-parse HEAD)
out=$(git commit -m "adv: add tweak" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
after=$(git rev-parse HEAD)
[ "$rc" -eq 0 ] && ok "the hook let it through (rc=0)" || no "the hook blocked an advisory-only commit (rc=$rc)"
[ "$before" != "$after" ] && ok "HEAD advanced" || no "HEAD did not move"
printf '%s' "$out" | grep -q 'untracked-debt' && ok "the advisory still reached the committer at commit time" || no "the advisory did not print at commit time"

hr "H. the same finding under the default --severity all must block"
git reset -q; git checkout -q -- .
printf '\n# TODO tidy this up later\ndef tweak2(x):\n    return x + 1\n' > adv2.py
git add adv2.py
out=$("$H" --staged 2>&1); rc=$?
printf '%s\n' "$out" | tail -3 | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 1 ] && ok "advisory blocks under the default --severity all" || no "advisory did not block under all (rc=$rc)"
printf '%s' "$out" | grep -q 'advisory treated as blocking' && ok "the summary says why it blocked" || no "the summary does not explain the block"
git reset -q; git checkout -q -- .; rm -f adv2.py

hr "E. index left clean"
git status --short | sed 's/^/    /'
[ -z "$(git status --short)" ] && ok "working tree and index are clean" || no "index is not clean"

hr "F. the three exit codes, end to end"
"$H" --staged >/dev/null 2>&1; [ $? -eq 0 ] && ok "exit 0 on an empty diff" || no "empty diff is not exit 0"
"$H" --paths "$HOME/.hermes/cache/scratch/code-guard-test/specimen.py" >/dev/null 2>&1; [ $? -eq 1 ] && ok "exit 1 on findings" || no "findings is not exit 1"
"$H" --paths /no/such/path >/dev/null 2>&1; [ $? -eq 2 ] && ok "exit 2 on cannot-look" || no "cannot-look is not exit 2"

hr "summary"
printf 'passed %s, failed %s\n' "$pass" "$fail"
[ "$fail" -eq 0 ]
