#!/bin/bash
# start-<service>.sh — launchd wrapper that sources .env
# 
# Created for: TencentDB Agent Memory Gateway
# Actual command: tsx src/gateway/server.ts via Node.js with ESM preflight hooks
#
# Pattern: place in ~/.hermes/scripts/, reference from plist ProgramArguments
# The `exec` replaces the shell process so process trees stay clean.

set -o allexport
# Source the Hermes .env file for API keys
if [ -f "$HOME/.hermes/.env" ]; then
  source "$HOME/.hermes/.env"
fi
set +o allexport

# Set defaults for any vars that might be missing
export SOME_VAR="${SOME_VAR:-default-value}"

# exec replaces the shell — the service runs as PID 1 of the launchd job
exec /full/path/to/binary \
  --flag1 \
  --flag2 \
  /absolute/path/to/target.ts
