#!/bin/bash
# storage-sweep.sh — periodic deeper storage sweep + human-readable report.
#
# Runs on BOTH macOS (Hermes, via existing weekly-maintenance.sh on
# com.hermes.memory-dream — zero new launchd jobs) and Linux (Hermina, via
# hermes-storage-sweep.timer).
#
# Covers the classes disk-guard's 15-minute light pass skips:
#   1. Repo bloat (git count-objects + conditional gc when garbage > 0)
#   2. node_modules audit & safe stale build-staging sweep
#   3. Build caches & stale tool caches
#   4. Old logs & old caches (truncate >64MB, prune reclaim-*.log >30d)
#   5. Model copies & abandoned .incomplete downloads
#   6. Orphaned clones & duplicate git checkouts (same origin URL)
#   7. Deleted-but-open files (inode-deduped report)
#
# Doctrine:
#   - Every claimed reclaim reports a df pair (before -> after). du is only
#     reported as "measured on disk", never as "freed".
#   - Never deletes: ~/.cache/codex-runtimes, ~/.hermes/models/whisper,
#     ~/models, ~/.hermes/searxng-src, profiles/*/sessions, profiles/*/memories,
#     .env*, state.db*, backups/, installs/, cache/pruned, Library/Caches/camoufox.
#
# Usage:
#   storage-sweep.sh              run sweep and write report
#   storage-sweep.sh --dry-run    audit and write report; delete nothing
#   storage-sweep.sh --reclaim-db [--delay N] [--dry-run]
#                                 one-shot state.db VACUUM (macOS): stop gateway
#                                 and dashboard, VACUUM, restart. --delay waits
#                                 N seconds before stopping (default 90).
#   storage-sweep.sh --help       this text
#
# Exit codes: 0 done, 2 bad argument or the run could not proceed.

set -u

OS="$(uname -s)"
DRY=0
RECLAIM=0
DELAY=90
DELAY_SET=0
for arg in "$@"; do
    if [ "$DELAY_SET" = "1" ]; then
        case "$arg" in
            ''|*[!0-9]*) echo "storage-sweep: --delay needs seconds, got '$arg'" >&2; exit 2 ;;
        esac
        DELAY="$arg"; DELAY_SET=0; continue
    fi
    case "$arg" in
        --dry-run) DRY=1 ;;
        --reclaim-db) RECLAIM=1 ;;
        --delay) DELAY_SET=1 ;;
        --delay=*) DELAY="${arg#*=}"; case "$DELAY" in ''|*[!0-9]*) echo "storage-sweep: --delay needs seconds, got '$DELAY'" >&2; exit 2 ;; esac ;;
        -h|--help) awk 'NR>1 && /^$/{exit} NR>1{sub(/^# ?/,""); print}' "$0"; exit 0 ;;
        *) echo "storage-sweep: unknown argument $arg (try --help)" >&2; exit 2 ;;
    esac
done
[ "$DELAY_SET" = "0" ] || { echo "storage-sweep: --delay needs a value" >&2; exit 2; }

# --reclaim-db: the old reclaim-state-db.sh, now a mode of this tool so the
# disk reclaim path has one entry point. Every process holding state.db is
# stopped first (gateway + dashboard); the gateway API binds to the Tailscale
# address, not loopback, so readiness is checked there. df before/after.
if [ "$RECLAIM" = "1" ]; then
    if [ "$OS" != "Darwin" ]; then
        echo "storage-sweep: --reclaim-db is macOS-only (it uses launchctl for the dashboard)" >&2
        exit 2
    fi
    HH="${STORAGE_SWEEP_HERMES_HOME:-$HOME/.hermes}"
    HERMES="$HOME/.local/bin/hermes"
    DB="$HH/state.db"
    UID_N="$(id -u)"
    LOG_RECLAIM="$HH/logs/reclaim-$(date +%Y%m%d-%H%M%S).log"
    mkdir -p "$HH/logs" 2>/dev/null
    exec > >(tee -a "$LOG_RECLAIM") 2>&1
    R_HOST="$(/Applications/Tailscale.app/Contents/MacOS/Tailscale ip -4 2>/dev/null | head -1)"
    [ -n "${R_HOST:-}" ] || R_HOST=127.0.0.1
    r_health() { curl -sf --max-time 4 "http://$R_HOST:8642/health" 2>/dev/null | head -c 80; }
    r_free_gib() { df -k /System/Volumes/Data | tail -1 | awk '{printf "%.2f GiB", $4/1048576}'; }
    r_holders() { lsof -t "$DB" 2>/dev/null | tr '\n' ' '; }

    echo "== reclaim start $(date '+%F %T %Z') =="
    echo "health host: $R_HOST"
    if [ "$DRY" = "1" ]; then
        echo "dry-run: would wait ${DELAY}s, stop gateway + dashboard, VACUUM $DB, restart them"
        echo "df: $(r_free_gib)  holders: $(r_holders)"
        echo "state.db: $(ls -l "$DB" 2>/dev/null | awk '{printf "%.1f MB", $5/1048576}') free_pages=$(sqlite3 "$DB" 'PRAGMA freelist_count;' 2>/dev/null) page_size=$(sqlite3 "$DB" 'PRAGMA page_size;' 2>/dev/null)"
        echo "== reclaim end $(date '+%F %T %Z') =="
        exit 0
    fi

    sleep "$DELAY"
    echo "== acting $(date '+%F %T %Z') =="
    echo "df before: $(r_free_gib)"
    echo "state.db: $(ls -l "$DB" | awk '{printf "%.1f MB", $5/1048576}') free_pages=$(sqlite3 "$DB" 'PRAGMA freelist_count;' 2>/dev/null) page_size=$(sqlite3 "$DB" 'PRAGMA page_size;' 2>/dev/null)"

    "$HERMES" gateway stop
    launchctl bootout "gui/$UID_N/ai.hermes.dashboard" 2>&1 | sed 's/^/  dashboard stop: /'
    h=""
    for _ in $(seq 1 30); do
        h=$(r_holders); [ -z "$h" ] && break; sleep 2
    done
    echo "holders after stop: ${h:-none}"

    if [ -n "${h:-}" ]; then
        echo "SKIPPED: a process still holds state.db ($h); not vacuuming under a live writer"
    else
        before=$(ls -l "$DB" | awk '{print $5}')
        sqlite3 "$DB" 'PRAGMA wal_checkpoint(TRUNCATE);' >/dev/null 2>&1
        t0=$(date +%s)
        sqlite3 "$DB" 'VACUUM;' 2>&1 | sed 's/^/  vacuum: /'
        t1=$(date +%s)
        after=$(ls -l "$DB" | awk '{print $5}')
        echo "  state.db: $((before/1048576)) MB -> $((after/1048576)) MB in $((t1-t0))s"
        echo "  integrity: $(sqlite3 "$DB" 'PRAGMA quick_check;' 2>&1 | head -2 | tr '\n' ' ')"
    fi

    launchctl bootstrap "gui/$UID_N" "$HOME/Library/LaunchAgents/ai.hermes.dashboard.plist" 2>&1 | sed 's/^/  dashboard restart: /'
    "$HERMES" gateway start
    for _ in $(seq 1 60); do
        [ -n "$(r_health)" ] && break; sleep 2
    done
    echo "gateway health: $(r_health)"
    echo "dashboard http: $(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:9119/ 2>/dev/null)"
    echo "df after:  $(r_free_gib)"
    echo "== reclaim end $(date '+%F %T %Z') =="
    if [ -z "$(r_health)" ]; then
        # Headless-first: notify reaches him through Discord (no window needed)
        # and only falls back to the banner when display.mac_notifications is on.
        if [ -f "$HH/scripts/notify/notify.sh" ]; then
            # shellcheck source=/dev/null
            . "$HH/scripts/notify/notify.sh"
            notify "Hermes reclaim: gateway down" "state.db reclaim finished but the gateway is not answering"
        fi
        exit 1
    fi
    exit 0
fi

HH="${STORAGE_SWEEP_HERMES_HOME:-$HOME/.hermes}"
if [ "$OS" = "Linux" ]; then
    VOLUME="${STORAGE_SWEEP_VOLUME:-/}"
else
    VOLUME="${STORAGE_SWEEP_VOLUME:-/System/Volumes/Data}"
fi

REPORT_DIR="$HH/reports"
LOG="$HH/logs/storage-sweep.log"
TODAY="$(date +%Y-%m-%d)"
REPORT="$REPORT_DIR/storage-sweep-${TODAY}.md"
LATEST="$REPORT_DIR/storage-sweep-latest.md"
KEEP_REPORTS=12

mkdir -p "$REPORT_DIR" "$HH/logs" 2>/dev/null

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
free_kb() { df -k "$VOLUME" 2>/dev/null | awk 'NR==2{print $4}'; }
gb() { awk -v k="${1:-0}" 'BEGIN{printf "%.2f", k/1048576}'; }
mb() { awk -v k="${1:-0}" 'BEGIN{printf "%.1f", k/1024}'; }

protected() {
    case "$1" in
        "$HOME/.cache/codex-runtimes"|"$HOME/.cache/codex-runtimes"/*) return 0 ;;
        "$HH/models"|"$HH/models"/*) return 0 ;;
        "$HOME/models"|"$HOME/models"/*) return 0 ;;
        "$HH/searxng-src"|"$HH/searxng-src"/*) return 0 ;;
        "$HH"/profiles/*/sessions|"$HH"/profiles/*/sessions/*) return 0 ;;
        "$HH"/profiles/*/memories|"$HH"/profiles/*/memories/*) return 0 ;;
        "$HH/state.db"*|"$HH"/profiles/*/state.db*) return 0 ;;
        "$HH/.env"*|"$HH"/profiles/*/.env*) return 0 ;;
        "$HH/config.yaml"|"$HH"/profiles/*/config.yaml) return 0 ;;
        "$HH/backups"|"$HH/backups"/*) return 0 ;;
        "$HH/installs"|"$HH/installs"/*) return 0 ;;
        "$HH/cache/pruned"|"$HH/cache/pruned"/*) return 0 ;;
        "$HOME/Library/Caches/camoufox"|"$HOME/Library/Caches/camoufox"/*) return 0 ;;
    esac
    return 1
}

held_open_path() {
    local p="$1"
    [ -e "$p" ] || return 1
    lsof +D "$p" >/dev/null 2>&1
}

DF_START=$(free_kb)
if [ -z "${DF_START:-}" ]; then
    printf '%s\tERROR\tcannot read df for %s\n' "$(ts)" "$VOLUME" >>"$LOG"
    exit 1
fi

ACTIONS_TMP="$(mktemp)"
SKIPPED_TMP="$(mktemp)"
trap 'rm -f "$ACTIONS_TMP" "$SKIPPED_TMP"' EXIT

record_action() {
    # label | before_kb | after_kb | note
    local label="$1" b="$2" a="$3" note="${4:-}"
    local delta=$(( a - b ))
    printf '| %s | %s -> %s KB | %+d MB | %s |\n' "$label" "$b" "$a" "$(( delta / 1024 ))" "$note" >>"$ACTIONS_TMP"
}

record_skip() {
    # category | path | measured_du | reason
    printf '| %s | `%s` | %s | %s |\n' "$1" "$2" "$3" "$4" >>"$SKIPPED_TMP"
}

safe_rm_dir() {
    local label="$1" path="$2" reason_if_dry="${3:-rebuildable}"
    [ -e "$path" ] || return 0
    if protected "$path"; then
        record_skip "protected" "$path" "$(du -sh "$path" 2>/dev/null | awk '{print $1}')" "protected path"
        return 0
    fi
    if [ "$DRY" = "1" ]; then
        local sz; sz=$(du -sh "$path" 2>/dev/null | awk '{print $1}')
        record_skip "dry-run" "$path" "${sz:-?}" "would remove ($reason_if_dry)"
        return 0
    fi
    local b a
    b=$(free_kb)
    rm -rf -- "$path" 2>/dev/null
    a=$(free_kb)
    record_action "$label" "$b" "$a" "$path"
}

# Build report header into REPORT
{
    echo "# Storage Sweep — $(hostname -s) ($OS) — $(date '+%Y-%m-%d %H:%M %Z')"
    echo
    echo "Mode: $( [ "$DRY" = "1" ] && echo "dry-run (nothing deleted)" || echo "apply" )"
    echo "Volume: \`$VOLUME\`"
    echo "Start disk free (\`df -k\`): **$(gb "$DF_START") GiB** (${DF_START} KB)"
    echo
} >"$REPORT"

# ---------- 1. Repo bloat & duplicate clones ----------------------------------
echo "## 1. Git Repositories & Duplicate Clones" >>"$REPORT"
echo >>"$REPORT"
REPO_ROOTS=("$HOME" "$HOME/workspace" "$HH")
ORIGINS_TMP="$(mktemp)"
REPOS_SEEN=""

for root in "${REPO_ROOTS[@]}"; do
    [ -d "$root" ] || continue
    while IFS= read -r gitdir; do
        repo="${gitdir%/.git}"
        case " $REPOS_SEEN " in *" $repo "*) continue ;; esac
        REPOS_SEEN="$REPOS_SEEN $repo"
        if protected "$repo"; then
            gsz=$(du -sh "$gitdir" 2>/dev/null | awk '{print $1}')
            record_skip "repo" "$repo" "$gsz (.git)" "protected source tree; gc skipped"
            continue
        fi
        origin=$(git -C "$repo" remote get-url origin 2>/dev/null || echo "none")
        gsz=$(du -sh "$gitdir" 2>/dev/null | awk '{print $1}')
        rsz=$(du -sh "$repo" 2>/dev/null | awk '{print $1}')
        dirty=$(git -C "$repo" status --porcelain 2>/dev/null | wc -l | tr -d ' ')
        co=$(git -C "$repo" count-objects -v 2>/dev/null)
        garbage=$(printf '%s\n' "$co" | awk '/^garbage:/{print $2}')
        prune_pack=$(printf '%s\n' "$co" | awk '/^prune-packable:/{print $2}')
        loose=$(printf '%s\n' "$co" | awk '/^count:/{print $2}')
        printf '%s\t%s\t%s\t%s\n' "$origin" "$repo" "$rsz" "$dirty" >>"$ORIGINS_TMP"

        if [ "${garbage:-0}" -gt 0 ] || [ "${prune_pack:-0}" -gt 100 ] || [ "${loose:-0}" -gt 1000 ]; then
            if [ "$DRY" = "1" ]; then
                record_skip "repo-gc" "$repo" "$gsz (.git)" "dry-run: garbage=${garbage:-0} prune=${prune_pack:-0} loose=${loose:-0}"
            else
                b=$(free_kb)
                git -C "$repo" gc --auto --quiet 2>/dev/null
                a=$(free_kb)
                record_action "git gc --auto ($(basename "$repo"))" "$b" "$a" "garbage=${garbage:-0} prune=${prune_pack:-0} loose=${loose:-0}"
            fi
        else
            echo "- \`$repo\`: $rsz total ($gsz \`.git\`), dirty=$dirty, garbage=${garbage:-0}, loose=${loose:-0}" >>"$REPORT"
        fi
    done < <(find "$root" -maxdepth 2 -name .git -type d 2>/dev/null | sort)
done

echo >>"$REPORT"
echo "### Duplicate clones (same origin URL)" >>"$REPORT"
DUP_FOUND=0
awk -F'\t' '$1 != "none" { count[$1]++; list[$1] = list[$1] "\n  - `" $2 "` (" $3 ", dirty=" $4 ")" }
    END { for (u in count) if (count[u] > 1) print "- **" u "** (" count[u] " copies)" list[u] }' "$ORIGINS_TMP" >"$ORIGINS_TMP.dup"
if [ -s "$ORIGINS_TMP.dup" ]; then
    cat "$ORIGINS_TMP.dup" >>"$REPORT"
    echo >>"$REPORT"
    echo "_Not auto-deleted: verify branch/uncommitted files before retiring a duplicate._" >>"$REPORT"
else
    echo "- None found." >>"$REPORT"
fi
rm -f "$ORIGINS_TMP" "$ORIGINS_TMP.dup"
echo >>"$REPORT"

# ---------- 2. node_modules audit & safe stale build sweep ------------------
echo "## 2. \`node_modules\` Audit" >>"$REPORT"
echo >>"$REPORT"
NM_FOUND=0
for nm_root in "$HH" "$HOME/workspace" "$HOME/ttrpg_gm" "$HOME/hermes-webui" "$HOME/.memory-tencentdb"; do
    [ -d "$nm_root" ] || continue
    while IFS= read -r nm; do
        [ -n "$nm" ] || continue
        NM_FOUND=1
        sz=$(du -sh "$nm" 2>/dev/null | awk '{print $1}')
        # Only auto-clean clearly disposable build-staging node_modules when idle
        case "$nm" in
            "$HH/hermes-agent/.build/webapp-workspace/node_modules")
                if [ -n "$(find "$nm" -maxdepth 0 -mtime +5 2>/dev/null)" ] && ! held_open_path "$nm"; then
                    echo "- Reclaiming stale build-staging \`$nm\` (measured $sz on disk)" >>"$REPORT"
                    safe_rm_dir "stale webapp-workspace node_modules" "$nm" "stale build staging (>5d, zero open handles)"
                    continue
                fi
                record_skip "node_modules" "$nm" "$sz" "build staging (<5d old or open handles)"
                ;;
            "$HH/tools/"*|"$HH/profiles/"*)
                record_skip "node_modules" "$nm" "$sz" "runtime tool dependency"
                ;;
            "$HH/camofox-browser/"*|"$HOME/.memory-tencentdb/"*|"$HH/lsp/"*|"$HOME/ttrpg_gm/"*)
                record_skip "node_modules" "$nm" "$sz" "live service dependency"
                ;;
            *)
                record_skip "node_modules" "$nm" "$sz" "keep (verify if dev-only or active before removing)"
                ;;
        esac
    done < <(find "$nm_root" -maxdepth 4 -name node_modules -type d -prune 2>/dev/null | sort)
done
[ "$NM_FOUND" = "0" ] && echo "- None found." >>"$REPORT"
echo >>"$REPORT"

# ---------- 3. Build caches & stale tool caches -----------------------------
echo "## 3. Build & Package Caches" >>"$REPORT"
echo >>"$REPORT"
# Check pnpm store prune (safe: removes only unreferenced packages)
PNPM_BIN=""
for p in "$HH"/tools/pnpm-*/pnpm "$(command -v pnpm || true)"; do
    [ -x "$p" ] && { PNPM_BIN="$p"; break; }
done
if [ -n "$PNPM_BIN" ] && [ -d "$HH/cache/pnpm" ]; then
    sz=$(du -sh "$HH/cache/pnpm" 2>/dev/null | awk '{print $1}')
    if [ "$DRY" = "1" ]; then
        record_skip "pnpm-prune" "$HH/cache/pnpm" "$sz" "dry-run: would run pnpm store prune"
    else
        b=$(free_kb)
        PNPM_HOME="$HH/cache/pnpm" "$PNPM_BIN" store prune >/dev/null 2>&1 || true
        a=$(free_kb)
        record_action "pnpm store prune" "$b" "$a" "$HH/cache/pnpm (unreferenced only)"
    fi
fi

# Check stale .pytest_cache / .mypy_cache / .ruff_cache (>14d) under workspace & hermes-agent
for croot in "$HOME/workspace" "$HOME/ttrpg_gm" "$HOME/hermes-webui"; do
    [ -d "$croot" ] || continue
    while IFS= read -r cdir; do
        [ -n "$cdir" ] || continue
        safe_rm_dir "stale $(basename "$cdir")" "$cdir" "test/lint cache >14d"
    done < <(find "$croot" -maxdepth 3 -type d \( -name .pytest_cache -o -name .mypy_cache -o -name .ruff_cache \) -mtime +14 2>/dev/null)
done

# OS-specific cache report/notes
if [ "$OS" = "Linux" ]; then
    apt_sz=$(du -sh /var/cache/apt 2>/dev/null | awk '{print $1}')
    j_sz=$(journalctl --disk-usage 2>/dev/null | sed 's/.*take up //; s/ in .*//')
    echo "- Linux system caches (read-only without sudo): \`/var/cache/apt\`=${apt_sz:-?}, systemd journal=${j_sz:-?}" >>"$REPORT"
    record_skip "system-cache" "/var/cache/apt" "${apt_sz:-?}" "requires sudo apt-get clean"
    record_skip "system-log" "systemd-journal" "${j_sz:-?}" "requires sudo journalctl --vacuum-size=200M"
fi
echo >>"$REPORT"

# ---------- 4. Old logs & stale scratch / updater zips ----------------------
echo "## 4. Old Logs & Caches" >>"$REPORT"
echo >>"$REPORT"
# Prune old reclaim logs >30d
old_reclaim=$(find "$HH/logs" -maxdepth 1 -name 'reclaim-*.log' -mtime +30 2>/dev/null | wc -l | tr -d ' ')
if [ "${old_reclaim:-0}" -gt 0 ]; then
    if [ "$DRY" = "1" ]; then
        record_skip "logs" "$HH/logs/reclaim-*.log" "${old_reclaim} files" "dry-run: older than 30d"
    else
        b=$(free_kb)
        find "$HH/logs" -maxdepth 1 -name 'reclaim-*.log' -mtime +30 -delete 2>/dev/null
        a=$(free_kb)
        record_action "old reclaim logs (>30d)" "$b" "$a" "${old_reclaim} files"
    fi
fi

# Truncate any log >64MB (in place, keeps open fds valid)
while IFS= read -r biglog; do
    [ -n "$biglog" ] || continue
    sz=$(du -sh "$biglog" 2>/dev/null | awk '{print $1}')
    if [ "$DRY" = "1" ]; then
        record_skip "log-truncate" "$biglog" "$sz" "dry-run: >64MB, would keep last 8MB"
    else
        b=$(free_kb)
        tail -c 8388608 "$biglog" >"$biglog.trim" 2>/dev/null && cat "$biglog.trim" >"$biglog" && rm -f "$biglog.trim"
        a=$(free_kb)
        record_action "truncate log (>64MB)" "$b" "$a" "$biglog"
    fi
done < <(find "$HH/logs" -type f -name '*.log' -size +64M 2>/dev/null)

# Report large macOS updater zip if present
if [ "$OS" = "Darwin" ] && [ -f "$HOME/Library/Caches/com.google.antigravity/update.zip" ]; then
    uz="$HOME/Library/Caches/com.google.antigravity/update.zip"
    sz=$(du -sh "$uz" 2>/dev/null | awk '{print $1}')
    if [ -n "$(find "$uz" -mtime +7 2>/dev/null)" ]; then
        safe_rm_dir "stale antigravity update.zip (>7d)" "$uz" "updater zip >7d"
    else
        record_skip "updater-cache" "$uz" "$sz" "recent (<7d old); leave for updater"
    fi
fi

# Keep only last KEEP_REPORTS dated sweep reports
old_reps=$(ls -1t "$REPORT_DIR"/storage-sweep-[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].md 2>/dev/null | tail -n +$(( KEEP_REPORTS + 1 )))
if [ -n "${old_reps:-}" ] && [ "$DRY" = "0" ]; then
    printf '%s\n' "$old_reps" | xargs rm -f 2>/dev/null
fi

# ---------- 5. Model copies & incomplete downloads --------------------------
echo "## 5. Models & Incomplete Downloads (>50 MB)" >>"$REPORT"
echo >>"$REPORT"
MODEL_ROOTS=("$HH/models" "$HOME/models" "$HOME/.cache/huggingface" "$HOME/Downloads")
MODELS_FOUND=0
for mr in "${MODEL_ROOTS[@]}"; do
    [ -d "$mr" ] || continue
    while IFS= read -r mf; do
        [ -n "$mf" ] || continue
        MODELS_FOUND=1
        sz=$(du -sh "$mf" 2>/dev/null | awk '{print $1}')
        case "$mf" in
            *.incomplete)
                if [ -n "$(find "$mf" -mtime +7 2>/dev/null)" ]; then
                    safe_rm_dir "stale .incomplete download (>7d)" "$mf" "abandoned download"
                else
                    record_skip "model-incomplete" "$mf" "$sz" "recent (<7d)"
                fi
                ;;
            "$HH/models/"*|"$HOME/models/"*)
                echo "- Protected live model: \`$mf\` (measured $sz on disk)" >>"$REPORT"
                record_skip "model" "$mf" "$sz" "protected live model"
                ;;
            *)
                echo "- Model/cache file: \`$mf\` (measured $sz on disk)" >>"$REPORT"
                record_skip "model" "$mf" "$sz" "verify before deleting (re-download cost)"
                ;;
        esac
    done < <(find "$mr" -type f \( -name '*.gguf' -o -name '*.bin' -o -name '*.safetensors' -o -name '*.pt' -o -name '*.onnx' -o -name '*.incomplete' \) -size +50M 2>/dev/null | sort)
done
[ "$MODELS_FOUND" = "0" ] && echo "- None found." >>"$REPORT"
echo >>"$REPORT"

# ---------- 6. Held-open deleted files (inode-deduped) ----------------------
echo "## 6. Deleted-But-Open Files (>10 MB, unique inodes)" >>"$REPORT"
echo >>"$REPORT"
HELD_OUT=$(lsof +L1 2>/dev/null | awk '
    NR == 1 {
        nc = 9; sc = 7; namec = 10
        for (i = 1; i <= NF; i++) {
            if ($i == "NODE") nc = i
            if ($i == "SIZE/OFF") sc = i
            if ($i == "NAME") namec = i
        }
        next
    }
    $sc + 0 > 10485760 {
        node = $nc
        if (!(node in seen)) {
            seen[node] = 1
            tot += $sc
            nm = ""
            for (i = namec; i <= NF; i++) nm = nm (i == namec ? "" : " ") $i
            printf "- %.1f MB held by \`%s\` (pid %s): \`%s\`\n", $sc/1048576, $1, $2, nm
        }
    }
    END { if (tot > 0) printf "\n**Total unique (>10 MB):** %.1f MB\n", tot/1048576 }')
if [ -n "${HELD_OUT:-}" ]; then
    printf '%s\n' "$HELD_OUT" >>"$REPORT"
else
    echo "- None over 10 MB." >>"$REPORT"
fi
echo >>"$REPORT"

# ---------- 7. Actions & Skipped tables -------------------------------------
DF_END=$(free_kb)
NET_DELTA=$(( DF_END - DF_START ))
{
    echo "## 7. Actions Taken (\`df\` pairs)"
    echo
    if [ -s "$ACTIONS_TMP" ]; then
        echo "| Action | df before -> after | Change | Path / detail |"
        echo "|---|---|---|---|"
        cat "$ACTIONS_TMP"
    else
        echo "No deletions executed."
    fi
    echo
    echo "## 8. Skipped Items (measured on disk, NOT freed)"
    echo
    if [ -s "$SKIPPED_TMP" ]; then
        echo "| Category | Path | Measured (\`du\`) | Why skipped |"
        echo "|---|---|---|---|"
        cat "$SKIPPED_TMP"
    else
        echo "None."
    fi
    echo
    echo "## Summary"
    echo
    echo "- Disk free (\`df -k $VOLUME\`): **${DF_START} -> ${DF_END} KB** (**$(gb "$DF_START") -> $(gb "$DF_END") GiB**, net change **$(printf '%+d' "$(( NET_DELTA / 1024 ))") MB**)"
    echo "- Report saved: \`$REPORT\`"
} >>"$REPORT"

cp -f "$REPORT" "$LATEST" 2>/dev/null || true

# Refresh leak-scan baseline/snapshot on real runs (skip if called with --dry-run)
if [ "$DRY" = "0" ] && [ -x "$HH/bin/leak-scan" ]; then
    "$HH/bin/leak-scan" >>"$HH/logs/leak-scan-last.log" 2>&1 || true
fi

printf '%s\tSWEEP\tmode=%s\tdisk free %s -> %s KB\tchange %+d MB\treport=%s\n' \
    "$(ts)" "$( [ "$DRY" = "1" ] && echo dry-run || echo apply )" \
    "$DF_START" "$DF_END" "$(( NET_DELTA / 1024 ))" "$REPORT" >>"$LOG"

# Stamp the run so disk-guard's light pass knows the sweep is fresh and does
# not run it again inside the same week (both machines share this contract).
if [ "$DRY" = "0" ]; then
    mkdir -p "$HH/state" 2>/dev/null
    date +%s >"$HH/state/storage-sweep.last" 2>/dev/null || true
fi

echo "storage-sweep: disk free ${DF_START} -> ${DF_END} KB (change $(printf '%+d' "$(( NET_DELTA / 1024 ))") MB) — $REPORT"
exit 0
