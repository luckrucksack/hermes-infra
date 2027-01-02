#!/bin/bash
# Shim: state.db reclaim moved into storage-sweep.sh --reclaim-db (2027-01-01).
# Kept so existing callers and docs that name this path keep working.
# Usage: reclaim-state-db.sh [--delay N] [--dry-run]   (see storage-sweep.sh --help)
exec "$(dirname "$0")/storage-sweep.sh" --reclaim-db "$@"
