# Cron Job: Morning voice briefing (FAILED)

**Job ID:** 6c3ed1007e05
**Run Time:** 2026-12-14 07:23:25
**Status:** the pre-run script failed; the agent was NOT run and nothing was invented

**Failure:** Script exited with code 3

Captured output (may contain credentials the script printed -- it stays on this host):

```
Script exited with code 3
stderr:
BRIEFING UNCHECKED: google/gemini-3.1-flash-lite: RuntimeError; deepseek/deepseek-v4.1-flash-1017: RuntimeError; z-ai/glm-5.3-flash: RuntimeError
stdout:
HEADLINE: This briefing is 23 minutes late.
MEASURED: 0.0s (17 words, cap 80s)
CALLS: on
AUDIO: (audio failed: edge-tts failed (1): ine 1598, in _create_direct_connection
    raise ClientConnectorDNSError(req.connection_key, exc) from exc
aiohttp.client_exceptions.ClientConnectorDNSError: Cannot connect to host speech.platform.bing.com:443 ssl:<ssl.SSLContext object at 0x10af24bb0> [nodename nor servname provided, or not known]
)
JUDGE: UNCHECKED: google/gemini-3.1-flash-lite: RuntimeError; deepseek/deepseek-v4.1-flash-1017: RuntimeError; z-ai/glm-5.3-flash: RuntimeError
SCRIPT:
This briefing is 23 minutes late. Nothing needs you this morning. I could not check this list.
END SCRIPT
BRIEFING PARTLY BROKEN: brief.py exited 3 (2 = no source readable, 3 = audio failed).
STAGE: audio
```
