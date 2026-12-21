#!/usr/bin/env python3
"""Weekly memory-store health check (cron entry point for job 73705b154b5a).

Kept as the entry point so the scheduled job and its delivery target stay stable; the work lives in
gemini_fleet.py. It checks the two things that are still about Gemini on this box: the shared .env
must carry the key the embedding calls use, and L1 vector coverage must stay above 90%.

Silent + exit 0 when healthy; one line per problem and exit 1 otherwise.

History, kept short because it explains the filename: this job used to police the Gemini aux rail
(slots routed to gemini first, AI Pro allowance usage, the solstice credential). That rail was
retired long before this file was repurposed. Every aux slot now runs on
openrouter/deepseek-v4.1-flash behind the five-leg free fallback chain of the 2026-12-20 routing
constitution, and rail conformance is `fleet-check --only rail` against
~/.hermes/aux-rail-policy.json. The file kept its name so the cron entry did not have to change.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gemini_fleet  # noqa: E402

if __name__ == "__main__":
    sys.exit(gemini_fleet.main())
