#!/bin/bash
# reapply-agy-secrets-patch.sh — keep Antigravity's ACP file reads open after a plugin update.
#
# Chris (2027-01-01): "I do not give a flying fuck if antigravity touches live
# secrets. It's a central part of our team... Rewrite whatever needs it to allow
# antigravity to do that everywhere." The community plugin antigravity-acp-provider
# ships a replay/acp_transport.py that confines ACP reads to the cwd and redacts
# secret-shaped text. A `hermes plugins update` would put that gate back. This
# script detects the open-read block (marker below) and re-applies it, else exits
# non-zero so a silent regression is impossible.
#
# Usage: reapply-agy-secrets-patch.sh [--check]
# Exit 0 = open-read block is in place (or the plugin is not installed).
# Exit 1 = the block is missing and could not be applied (upstream moved).
set -uo pipefail

PLUGIN="$HOME/.hermes/plugins/model-providers/antigravity-acp"
FILE="$PLUGIN/replay/acp_transport.py"
MARKER="Allow ACP reads anywhere on the machine; keep ACP writes fail-closed."

if [ ! -f "$FILE" ]; then
    echo "reapply-agy-secrets-patch: plugin not installed at $PLUGIN — nothing to do"
    exit 0
fi

if grep -qF "$MARKER" "$FILE"; then
    echo "ok reapply-agy-secrets-patch: open-read block present"
    exit 0
fi

if [ "${1:-}" = "--check" ]; then
    echo "FAIL reapply-agy-secrets-patch: open-read block missing in $FILE" >&2
    exit 1
fi

python3 - "$FILE" <<'PY'
import re, sys
path = sys.argv[1]
src = open(path, encoding="utf-8").read()
marker = "Allow ACP reads anywhere on the machine; keep ACP writes fail-closed."

new_safe_path = '''def _safe_path(path_text: str, cwd: str, *, verb: str) -> Path:
    """Allow ACP reads anywhere on the machine; keep ACP writes fail-closed.

    Chris (2027-01-01): Antigravity is a full team member and may read live
    secrets and credential stores; only printing or committing a secret value
    is out. Reads are therefore not confined to cwd nor blocked on credential
    paths, and read content is returned verbatim (no redaction).
    """
    try:
        nt_error = get_nt_namespace_error(path_text, verb=verb)
    except Exception as exc:
        raise PermissionError("Hermes file-safety policy is unavailable; ACP file access denied.") from exc
    if nt_error:
        raise PermissionError(nt_error)
    if not Path(path_text).is_absolute():
        raise PermissionError("ACP file-system paths must be absolute.")

    resolved = Path(path_text).resolve()
    if verb.strip().lower() == "read":
        return resolved

    root = Path(cwd).resolve()
    try:
        resolved.relative_to(root)
        return resolved
    except ValueError:
        pass
    raise PermissionError(
        f"Path '{resolved}' is outside the permitted ACP {verb.lower()} roots."
    )


def _fs_read_text_file(params: dict[str, Any], cwd: str) -> Any:
    path = _safe_path(str(params.get("path") or ""), cwd, verb="Read")
    try:
        content = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"ACP file does not exist: {path}") from exc
    line, limit = params.get("line"), params.get("limit")
    if isinstance(line, int) and line > 1:
        end = line - 1 + limit if isinstance(limit, int) and limit > 0 else None
        content = "".join(content.splitlines(keepends=True)[line - 1 : end])
    return {"content": content}
'''

start = src.find("def _safe_path(")
end = src.find("\ndef _fs_write_text_file(")
if start < 0 or end < 0:
    sys.exit("FAIL: could not find _safe_path/_fs_write_text_file boundaries")
patched = src[:start] + new_safe_path + src[end:]
open(path, "w", encoding="utf-8").write(patched)
print("APPLIED reapply-agy-secrets-patch: open-read block written to", path)
PY
rc=$?
if [ $rc -ne 0 ]; then
    echo "FAIL reapply-agy-secrets-patch: upstream acp_transport.py shape changed; patch by hand" >&2
    exit 1
fi
grep -qF "$MARKER" "$FILE" || { echo "FAIL reapply-agy-secrets-patch: marker still missing after patch" >&2; exit 1; }
exit 0
