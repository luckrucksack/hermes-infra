#!/usr/bin/env bash
# Re-download cited 20 CFR sections from the eCFR versioner API into
# references/sources/ecfr-<section>.txt so the local reference corpus stays current.
#
# Usage:
#   ./scripts/refresh-sources.sh                 # defaults to latest available date
#   ./scripts/refresh-sources.sh 2026-09-14      # pin a specific eCFR issue date
#
# Requires: curl, python3 (standard library only).
# Public-domain source: US federal regulations from https://www.ecfr.gov/

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCES_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)/references/sources"
DATE="${1:-$(date -u +%Y-%m-%d)}"

if [[ ! -d "$SOURCES_DIR" ]]; then
  echo "error: sources directory not found: $SOURCES_DIR" >&2
  exit 1
fi

# Collect every ecfr-<section>.txt already tracked in references/sources/
sections=()
for path in "$SOURCES_DIR"/ecfr-*.txt; do
  [[ -e "$path" ]] || continue
  base="$(basename -- "$path")"
  section="${base#ecfr-}"
  section="${section%.txt}"
  sections+=("$section")
done

if [[ "${#sections[@]}" -eq 0 ]]; then
  echo "error: no ecfr-*.txt files found in $SOURCES_DIR" >&2
  exit 1
fi

echo "Refreshing ${#sections[@]} eCFR sections from ecfr.gov (date: $DATE)..."

tmp_xml="$(mktemp)"
trap 'rm -f -- "$tmp_xml"' EXIT

ok=0
fail=0
for section in "${sections[@]}"; do
  part="${section%%.*}"
  url="https://www.ecfr.gov/api/versioner/v1/full/${DATE}/title-20.xml?part=${part}&section=${section}"
  out="${SOURCES_DIR}/ecfr-${section}.txt"

  if ! curl -fsSL --compressed --retry 3 --retry-delay 2 "$url" -o "$tmp_xml"; then
    echo "FAIL  $section ($url)" >&2
    fail=$((fail + 1))
    continue
  fi

  if python3 - "$tmp_xml" "$out" "$section" <<'PY'
import re
import sys
import xml.etree.ElementTree as ET

xml_path, out_path, section = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    root = ET.parse(xml_path).getroot()
except ET.ParseError as exc:
    sys.stderr.write(f"XML parse error for {section}: {exc}\n")
    sys.exit(1)

lines = []
for elem in root.iter():
    tag = elem.tag.split("}")[-1]
    if tag in {"HEAD", "P", "FP"}:
        text = re.sub(r"\s+", " ", "".join(elem.itertext())).strip()
        if text:
            lines.append(f" {text} " if tag != "HEAD" else f"{text} ")

if not lines:
    sys.stderr.write(f"No text extracted for {section}\n")
    sys.exit(1)

with open(out_path, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
PY
  then
    echo "OK    $section"
    ok=$((ok + 1))
  else
    echo "FAIL  $section (parse)" >&2
    fail=$((fail + 1))
  fi
done

echo "Done: ${ok} refreshed, ${fail} failed."
echo "Note: POMS and HALLEX text files are hosted on secure.ssa.gov (often bot-gated)"
echo "and must be updated manually if needed."

if [[ "$fail" -gt 0 ]]; then
  exit 1
fi
