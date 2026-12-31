#!/usr/bin/env bash
# provision.sh — turn a stock Debian/Ubuntu box into a clone of this fleet.
#
#   ./provision.sh                 # print the plan, touch nothing (default)
#   sudo ./provision.sh --apply    # do it
#
# What it lays down, and from where:
#   runtime   the upstream Hermes installer (hermesagent.com/install.sh)
#   layer     this repo — skills we authored, bin/, scripts/, runbooks/,
#             config/config.yaml, SOUL.md, fleet-rules.md, fleet.yaml,
#             aux-rail-policy.json, ARCHITECTURE.md
#   secrets   NOT in git: config/.env.template is copied to ~/.hermes/.env and
#             you fill the <value> lines by hand
#   bots      NOT in git either — profiles are per-machine state. See the end.
#
# Deliberately not done here: launchd jobs (systemd has no equivalent), the
# macOS-only Chrome path for camofox, and any profile/bot profile. This makes a
# working single-profile Hermes, then tells you what is left.

set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/luckrucksack/hermes-infra.git}"
H="${HERMES_HOME:-$HOME/.hermes}"
WS="$HOME/workspace"
REPO="$WS/hermes-infra"
APPLY=0
[[ "${1:-}" == "--apply" ]] && APPLY=1

say() { printf '%s\n' "$*"; }
step() { printf '\n== %s\n' "$*"; }
run() {
  if (( APPLY )); then
    say "+ $*"
    "$@"
  else
    say "  would run: $*"
  fi
}

# ---- gates: refuse before touching anything --------------------------------
# The two overrides exist so the plan can be dry-run from a non-Linux box (the
# Mac) without weakening the gate: they change what the gate reads, nothing else.
UNAME_S="${PROVISION_UNAME:-$(uname -s)}"
OS_RELEASE="${PROVISION_OS_RELEASE:-/etc/os-release}"

step "preflight"
if [[ "$UNAME_S" != "Linux" ]]; then
  say "refusing: this provisions a Linux box, and this is $UNAME_S."
  say "run it on the target machine (or its installer's shell), not on the Mac."
  exit 2
fi
if ! command -v sudo >/dev/null && [[ $EUID -ne 0 ]]; then
  say "refusing: no sudo and not root."
  exit 2
fi
if [[ ! -r "$OS_RELEASE" ]]; then
  say "refusing: no $OS_RELEASE, so the distro is unknown."
  exit 2
fi
# shellcheck source=/dev/null
. "$OS_RELEASE"
case "${ID:-}${ID_LIKE:-}" in
  *debian*|*ubuntu*) say "ok: $PRETTY_NAME" ;;
  *) say "refusing: package steps are written for Debian/Ubuntu, this is ${PRETTY_NAME:-unknown}."
     say "the layer copy below is distro-neutral; only the apt block needs porting."
     exit 2 ;;
esac
say "target home: $H"
say "mode: $( (( APPLY )) && echo apply || echo plan)"

# ---- system packages ------------------------------------------------------
step "system packages"
run sudo apt-get update -qq
run sudo apt-get install -y --no-install-recommends \
  git curl ca-certificates python3 python3-venv python3-pip \
  build-essential ripgrep jq sqlite3 ffmpeg

# ---- runtime --------------------------------------------------------------
step "Hermes runtime (upstream installer)"
if command -v hermes >/dev/null; then
  say "already installed: $(hermes --version 2>/dev/null | head -1)"
else
  if (( APPLY )); then
    curl -fsSL https://hermesagent.com/install.sh | bash
  else
    say "  would run: curl -fsSL https://hermesagent.com/install.sh | bash"
  fi
fi

# ---- the custom layer -----------------------------------------------------
step "custom layer from $REPO_URL"
if [[ -d "$REPO/.git" ]]; then
  run git -C "$REPO" pull --ff-only
else
  run mkdir -p "$WS"
  run git clone --depth 1 "$REPO_URL" "$REPO"
fi

# Flat files the mirror produces. config.yaml is merged, not overwritten: the
# installer has just written one, and it carries this machine's paths.
step "flat files"
for f in SOUL.md doctrine.md fleet-rules.md fleet.yaml aux-rail-policy.json ARCHITECTURE.md; do
  run cp -v "$REPO/$f" "$H/$f"
done
say "  config/config.yaml -> $H/config.yaml : left for you to diff by hand"
say "  (the installer's config is machine-specific; merging blind breaks it)"

# bin/ and scripts/ are ours whole; the mirror prunes what the updater owns.
# host-files.txt names the Mac-only paths: this box never gets them.
step "bin/ and scripts/"
run mkdir -p "$H/bin" "$H/scripts"
EXCL_BIN=(); EXCL_SCRIPTS=()
if [[ -f "$REPO/host-files.txt" ]]; then
  while read -r scope rel _; do
    [[ -z "${scope:-}" || "$scope" == \#* ]] && continue
    [[ "$scope" == "mac-only" ]] || continue
    case "$rel" in
      bin/*) EXCL_BIN+=(--exclude "/${rel#bin/}") ;;
      scripts/*) EXCL_SCRIPTS+=(--exclude "/${rel#scripts/}") ;;
      *) say "  host-files.txt: unhandled path $rel" ;;
    esac
  done < "$REPO/host-files.txt"
fi
run rsync -a --exclude '__pycache__' ${EXCL_BIN[@]+"${EXCL_BIN[@]}"} "$REPO/bin/" "$H/bin/"
run rsync -a --exclude '__pycache__' ${EXCL_SCRIPTS[@]+"${EXCL_SCRIPTS[@]}"} "$REPO/scripts/" "$H/scripts/"
run chmod +x "$H/bin/"* 2>/dev/null || true
run chmod +x "$H/scripts/"*.sh 2>/dev/null || true

# Skills: copy ours into the tree the loader reads, never deleting a bundled one.
step "skills"
run mkdir -p "$H/skills"
if [[ -d "$H/skills" ]]; then
  run cp -R "$REPO/skills/." "$H/skills/"
  say "  (copies over same-named skills; bundled ones not in the repo are untouched)"
fi
run mkdir -p "$H/runbooks"
run cp -R "$REPO/runbooks/." "$H/runbooks/"

# ---- secrets --------------------------------------------------------------
step "secrets"
if [[ -f "$H/.env" ]]; then
  say "exists, left alone: $H/.env"
else
  run cp -v "$REPO/config/.env.template" "$H/.env"
  say "  fill every <value> line by hand. Never commit it."
fi

# ---- verification ---------------------------------------------------------
step "verification"
if (( APPLY )); then
  hermes doctor || say "doctor reported problems — read them before using the box"
  say "tool count: $(hermes tools list 2>/dev/null | wc -l)"
else
  say "  would run: hermes doctor"
fi

# ---- what this script does not make ---------------------------------------
step "still missing after this runs"
cat <<'LEFT'
  1. Bot profiles. Each is its own state (config, sessions, memory, cron), and
     none of it belongs in a public repo. From the Mac, per bot:
         hermes profile export <name> -o <name>.tar.gz
     then on this box:
         hermes profile import <name>.tar.gz
     A fresh instance with no history is just: hermes profile create <name>
  2. Scheduled work. The Mac's launchd jobs (gateway, webui, camofox, searxng,
     memory gateway, foundry) have no systemd twin here. Each one is a unit you
     write, or a systemd --user service if the binary exists for this arch.
  3. Plugins. Hub plugins reinstall with `hermes plugins install <name>`; the
     conduit_push fork is a separate repo and is not in hermes-infra.
  4. Anything arch-specific. camofox's Chrome path, the whisper.cpp binaries in
     bin/, and bin/uv are per-arch downloads, not mirrored files.
LEFT
say ""
say "done: $( (( APPLY )) && echo applied || echo plan only )"
