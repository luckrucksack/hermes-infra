#!/bin/sh
# Proof for the shellcheck class, end to end in a real repo with the real hook:
# an error staged is refused and creates no commit object, the fixed form commits,
# a note prints without blocking, a pre-existing finding off the touched lines does
# not fail an unrelated commit, an extensionless helper is read by its shebang, a
# vendored shell file is not read, and with no shellcheck the check refuses loudly
# rather than passing the commit as though the shell had been read.
set -u
R="$HOME/.hermes/cache/scratch/code-guard-test/repo"
H="$HOME/.hermes/bin/code-guard"
pass=0; fail=0
ok(){ printf 'PASS  %s\n' "$1"; pass=$((pass+1)); }
no(){ printf 'FAIL  %s\n' "$1"; fail=$((fail+1)); }
hr(){ printf '\n---------------------------------------- %s\n' "$1"; }

cd "$R" || exit 1
"$HOME/.hermes/bin/code-guard-hook-install" "$R" >/dev/null || no "the installer failed"

printf 'shellcheck : %s\n' "$(command -v shellcheck || echo '(not on PATH)')"
printf 'version    : %s\n' "$(shellcheck --version 2>/dev/null | awk '/version:/{print $2}')"

BASE=$(git rev-list --max-parents=0 HEAD)
reset_repo(){ git reset -q --hard "$BASE"; git clean -qfd; rm -rf .venv helper bad.sh good.sh style.sh legacy.sh blind.sh; }

# A quoted list in a for loop is shellcheck's SC2066, level error: the loop runs once.
SC2066='#!/bin/bash
files="a b c"
for f in "$files"; do
  echo "$f"
done
'

hr "1. SC2066 staged -- the hook refuses and no commit object exists"
reset_repo
before=$(git rev-parse HEAD)
printf '%s' "$SC2066" > bad.sh
git add bad.sh
out=$(git commit -m "bad: loop over a quoted list" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
after=$(git rev-parse HEAD)
printf '    rc=%s\n' "$rc"
[ "$rc" -ne 0 ] && ok "the commit was refused (rc=$rc)" || no "the commit was NOT refused"
[ "$before" = "$after" ] && ok "no commit object was created (HEAD still $(echo "$before" | cut -c1-8))" || no "HEAD moved to $after"
printf '%s' "$out" | grep -q 'SC2066' && ok "SC2066 is named in the finding" || no "SC2066 not named"
printf '%s' "$out" | grep -q '\[shellcheck\] \[blocking\]' && ok "the class and severity are both stated" || no "class/severity not stated"
printf '%s' "$out" | grep -q 'accepted form is the fix' && ok "the finding names the form it accepts" || no "no accepted form named"
git diff --cached --name-only | grep -q 'bad.sh' && ok "the change is still staged" || no "the index lost the change"

hr "2. the fixed form commits"
reset_repo
printf '#!/bin/bash\nfiles=(a b c)\nfor f in "${files[@]}"; do\n  echo "$f"\ndone\n' > good.sh
git add good.sh
before=$(git rev-parse HEAD)
out=$(git commit -m "good: loop over an array" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
after=$(git rev-parse HEAD)
[ "$rc" -eq 0 ] && ok "the fixed form committed (rc=0)" || no "the fixed form was blocked (rc=$rc)"
[ "$before" != "$after" ] && ok "HEAD advanced $(echo "$before" | cut -c1-8) -> $(echo "$after" | cut -c1-8)" || no "HEAD did not move"

hr "3. a note-level finding prints, does not block, and the commit goes through"
reset_repo
printf '#!/bin/bash\nx=$(ls)\necho $x\n' > style.sh
git add style.sh
out=$("$H" --staged --severity blocking 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 0 ] && ok "a note does not set the exit code (rc=0)" || no "a note blocked (rc=$rc)"
printf '%s' "$out" | grep -q '\[shellcheck\] \[advisory\]' && ok "the note was still printed, marked advisory" || no "the note was suppressed"
printf '%s' "$out" | grep -q 'advisory only, nothing blocked' && ok "the summary says it did not block" || no "the summary does not say advisory only"
out=$(git commit -m "style: unquoted echo" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
[ "$rc" -eq 0 ] && ok "the hook let the commit through" || no "the hook blocked a note-only commit (rc=$rc)"
printf '%s' "$out" | grep -q 'SC2086' && ok "the note reached the committer at commit time" || no "the note did not print at commit time"

hr "4. a pre-existing error off the touched lines must not fail an unrelated commit"
reset_repo
# --no-verify is the sanctioned bypass, used here to create the legacy state on purpose.
printf '%s' "$SC2066" > legacy.sh
git add legacy.sh
git commit -q --no-verify -m "legacy: keep the quoted loop"
printf '\necho "done"\n' >> legacy.sh
git add legacy.sh
out=$("$H" --staged 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 0 ] && ok "the untouched pre-existing error does not block (rc=0)" || no "it blocked (rc=$rc)"
printf '%s' "$out" | grep -q 'lines this commit did not touch' && ok "a note says the finding was seen and why it is not reported" || no "no note explaining the silence"
printf '%s' "$out" | grep -q 'SC2066' && no "the untouched finding was reported anyway" || ok "the untouched finding is not reported"
out=$(git commit -m "legacy: add a line at the end" 2>&1); rc=$?
[ "$rc" -eq 0 ] && ok "the unrelated commit went through" || no "the unrelated commit was blocked (rc=$rc)"

hr "5. an extensionless helper is a shell file by its shebang"
reset_repo
printf '%s' "$SC2066" > helper
git add helper
out=$("$H" --staged 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 1 ] && ok "the shebang decided, not the name (rc=1)" || no "an extensionless shell file was missed (rc=$rc)"
printf '%s' "$out" | grep -q 'SC2066' && ok "the finding is in the extensionless file" || no "no finding for the extensionless file"
printf '%s' "$out" | grep -q 'helper:3' && ok "the finding names the right file and line" || no "the finding names the wrong location"

hr "6. a vendored shell file is not read"
reset_repo
mkdir -p .venv/bin
printf '%s' "$SC2066" > .venv/bin/theirs.sh
git add -f .venv/bin/theirs.sh
out=$("$H" --staged 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 0 ] && ok "a vendored shell file does not block (rc=0)" || no "a vendored shell file blocked (rc=$rc)"
printf '%s' "$out" | grep -q 'SC2066' && no "a vendored finding was reported" || ok "no finding came from the vendored tree"
rm -rf .venv

hr "7. no shellcheck -- the check refuses loudly, and the real hook refuses on it"
reset_repo
printf '#!/bin/bash\necho hi\n' > blind.sh
git add blind.sh
python3 - "$H" <<'PY'
import importlib.machinery, importlib.util, sys
path = sys.argv[1]
loader = importlib.machinery.SourceFileLoader("codeguard", path)
spec = importlib.util.spec_from_loader("codeguard", loader)
mod = importlib.util.module_from_spec(spec)
loader.exec_module(mod)
mod.SHELLCHECK = None                      # the tool blinded: no shellcheck to run
findings, note, missing = mod.scan_shell("blind.sh", "#!/bin/bash\necho hi\n", None)
print(f"    scan_shell -> findings={len(findings)} missing={missing}")
print(f"    note       -> {note}")
print(f"    main       -> rc={mod.main(['--staged'])}")
PY
out=$("$H" --staged 2>&1); rc=$?
[ "$rc" -eq 0 ] && ok "with shellcheck present the same commit is clean (rc=0)" || no "unexpected rc=$rc with shellcheck present"
# The real hook, run against a code-guard that cannot look.
FAKE="$HOME/.hermes/cache/scratch/code-guard-test/fakehome"
rm -rf "$FAKE"; mkdir -p "$FAKE/.hermes/bin"
cp "$HOME/.hermes/bin/code-guard-hook" "$FAKE/.hermes/bin/code-guard-hook"
printf '#!/bin/sh\necho "cannot look: no shellcheck to read the staged shell file(s)" >&2\nexit 2\n' > "$FAKE/.hermes/bin/code-guard"
chmod +x "$FAKE/.hermes/bin/code-guard" "$FAKE/.hermes/bin/code-guard-hook"
out=$(HOME="$FAKE" sh "$R/.git/hooks/pre-commit" 2>&1); rc=$?
printf '%s\n' "$out" | sed 's/^/    /'
printf '    hook rc=%s\n' "$rc"
[ "$rc" -ne 0 ] && ok "the hook refuses a commit it could not check (rc=$rc)" || no "the hook allowed a commit it could not check"
printf '%s' "$out" | grep -q 'commit REFUSED' && ok "the hook says the commit is refused, not allowed" || no "the hook does not say refused"
printf '%s' "$out" | grep -q 'git commit --no-verify' && ok "the hook names the one-line bypass" || no "the hook does not name the bypass"
rm -rf "$FAKE"

hr "8. the empty index still reads as its own answer"
reset_repo
out=$("$H" --staged 2>&1); rc=$?
printf '    %s\n' "$out"
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 0 ] && ok "an empty index is exit 0" || no "an empty index is not exit 0"
printf '%s' "$out" | grep -q 'nothing to look at' && ok "an empty index is 'nothing to look at', not 'clean'" || no "the empty index wording is wrong"

hr "9. the shell corpus is clean at error and warning, and the repo is left as found"
out=$("$H" --paths "$HOME/.hermes/bin" "$HOME/.hermes/scripts" --severity blocking 2>&1); rc=$?
printf '%s\n' "$out" | tail -4 | sed 's/^/    /'
printf '    rc=%s\n' "$rc"
[ "$rc" -eq 0 ] && ok "no blocking shellcheck finding in the fleet's own shell corpus" || no "the corpus has a blocking finding (rc=$rc)"
advisory=$(printf '%s' "$out" | grep -o '[0-9]* advisory' | head -1)
printf '    advisory at note/style, left in place: %s\n' "$advisory"
reset_repo
git status --short | sed 's/^/    /'
[ -z "$(git status --short)" ] && ok "the test repo is left clean" || no "the test repo is dirty"

hr "summary"
printf 'passed %s, failed %s\n' "$pass" "$fail"
[ "$fail" -eq 0 ]
