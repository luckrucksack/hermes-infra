#!/bin/bash
# Runs the two recovery tiers recovery-status watches for freshness (critical
# and state). The state tier streams SQL dumps into restic, no staging.
# Scheduled as a Hermes cron job (--no-agent) because launchctl bootstrap is
# blocked inside the gateway.
exec /Users/chriscoon/.hermes/bin/recovery-backup daily
