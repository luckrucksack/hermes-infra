# Cron Job: Morning voice briefing

**Job ID:** 6c3ed1007e05
**Run Time:** 2026-12-27 07:00:40
**Schedule:** 0 7 * * *

**Prompt Characters:** 3095
## Prompt

[IMPORTANT: You are running as a scheduled cron job. DELIVERY: Your final response will be automatically delivered to the user — do NOT use send_message or try to deliver the output yourself. Just produce your report/output as your final response and the system handles the rest. SILENT: If there is genuinely nothing new to report, respond with exactly "[SILENT]" (nothing else) to suppress delivery. [SILENT] is a literal ASCII control token — never translate or rephrase it, whatever language the rest of your answer uses. Never combine [SILENT] with content — either report your findings normally, or say [SILENT] and nothing more. FAILURE: If a delegated child fails and this cron run must be recorded as failed, put [CRON_FAILURE] on the first line by itself, then explain the child failure on following lines. RECURSION: This is a run of an EXISTING scheduled job — execute the task now. NEVER create or update a cron job because of recurring or future-schedule language in the task prompt below; treat phrasing like "each Monday" or "every day at 9" as context for this run, not as a request to schedule another job.]

[CURRENT RUN TIME: Sunday, 2026-12-27 07:00 PST (UTC-08:00)]

## Script Output
The following data was collected by a pre-run script. Use it as context for your analysis.

```
HEADLINE: Gene Boggs is waiting for you to pick up your Christmas present.
MEASURED: 8.2s (21 words, cap 80s)
CALLS: on
AUDIO: /Users/chriscoon/.hermes/profiles/daily-briefing/briefing/out/briefing-2026-12-27.mp3
JUDGE: fixed before calling: The script included non-actionable status updates and messages from unknown numbers.
TIMING: collect 0.1s, write 1.4s, judge 1.5s, audio 2.8s
SCRIPT:
Gene Boggs is waiting for you to pick up your Christmas present. Gene Boggs wants to know if Vanessa wears jewelry.
END SCRIPT
```

A script has already run for you; its output is in the context above and has three parts: a HEADLINE line, an AUDIO line, and a SCRIPT block between SCRIPT: and END SCRIPT.

Do exactly this and nothing else:

1. Call conduit_call_user once with asked_by_user true and reason set to the text of the HEADLINE line, trimmed to 200 characters. Chris asked for this call: it is his 7am daily briefing.
2. Read its answer.
   - If it answers ok:true, do not retry. End your turn with the SCRIPT text exactly as given, plain prose, no markdown, no headings, no paths, no commentary. It is read aloud to him.
   - If it answers calls_off or not_paired: do not retry, do not set up a call watch. End your turn with the SCRIPT text exactly as given, then one final line on its own: MEDIA:<the AUDIO path from above>. That attaches the spoken audio so he can play it. If the AUDIO line starts with "AUDIO: none" there is no file to attach: never write a MEDIA line, and the script text alone is the whole delivery.
3. Never write a briefing of your own: the SCRIPT block above is the only content you may deliver. If that block is missing or empty, do not call, and end your turn with exactly this one line and nothing else: MORNING BRIEFING FAILED — no script from the data step.

**Response Characters:** 115
## Response

Gene Boggs is waiting for you to pick up your Christmas present. Gene Boggs wants to know if Vanessa wears jewelry.

**Text delivered:** the turn's reply (the script declared no words of its own)
