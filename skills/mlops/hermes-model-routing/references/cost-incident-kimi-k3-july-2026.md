# Kimi K3 Cost Incident — July 20, 2026

## Summary

$8.08 burned on OpenRouter in ~2 hours, almost entirely through Kimi K3 ($3/M input). The user believed they used "one prompt" on Kimi K3. In reality, three background review runs + a main model switch burned through the credits.

## Root cause

The user's intent: "put a better model in places where it wouldn't rack up credits." The assumption was that `background_review` and `kanban_decomposer` were "rare, short prompts." They are not.

- `background_review` fires roughly every 30 minutes and does 4-16 API calls per run
- `kanban_decomposer` fires every 60 seconds if `auto_decompose` is enabled
- Each call sends the full conversation context (100K+ tokens by mid-session)
- At $3/M input, a single uncached bg-review call costs ~$0.27-0.56
- Three bg-review runs + main model switch = $8 in 2 hours

## Timeline from agent.log

### Background review run #1 (00:52)
- Triggers: "Review the conversation above and update the skill library"
- 4 API calls, budget 4/16
- Call 1: 93,073 input (2% cache = 91K new tokens)
- Call 2-4: 93-95K input, 99% cached
- **Estimated cost: ~$0.30**

### Background review run #2 (01:25)
- Same trigger, 33 minutes after #1
- **16 API calls**, budget 16/16 — ran to completion
- Call 1: 72,706 input (9% cached = 66K new)
- Calls 2-16: ~100K input each, 99% cached but ~1K new per call
- **Estimated cost: ~$0.65**

### Main model switched to Kimi K3 (01:59)
- Config changed: `model.default: moonshotai/kimi-k3`, `model.provider: openrouter`
- First chat turn: 186,186 input (0% cache) → $0.56
- Next turn: 188,711 input (1% cache = 187K new) → $0.56
- "Give me a complete recap": 208,814 input (1% cache = 207K new) → $0.62
- **Estimated main-model cost: ~$2.80**

### Background review run #3 (02:35-02:40)
- **Failed twice** with "Provider returned error" — retried each time
- Retry 1 at 02:35:51, retry 2 at 02:39:46
- Eventually completed: 9 API calls, 69 tool turns, budget 9/16
- Each failure retry = another full context through $3/M model
- **Estimated cost: ~$1.50**

### New Kimi K3 session (02:43)
- First API call: **HTTP 402** — "This request requires more credits"
- Only 62,728 tokens affordable, needed 65,536
- Proof that ~$7.81 was already gone before any user message in this session

### Vision calls via OpenRouter
- Multiple `vision_analyze` calls went through Gemini Flash via OpenRouter
- Screenshot analysis throughout the architecture session
- **Estimated cost: ~$0.80**

### Total estimate: ~$6.05 traceable in logs + ~$2.03 from other sources (text embeddings, kanban decomposer, uncaptured calls) = $8.08

## Key log excerpts

```
2026-07-20 02:35:51 WARNING API call failed (attempt 1/3) thread=bg-review provider=openrouter model=moonshotai/kimi-k3
2026-07-20 02:35:51 WARNING Retrying API call in 2.9s thread=bg-review provider=openrouter model=moonshotai/kimi-k3

2026-07-20 02:39:46 WARNING API call failed (attempt 1/3) thread=bg-review provider=openrouter model=moonshotai/kimi-k3
2026-07-20 02:39:46 WARNING Retrying API call in 2.8s thread=bg-review provider=openrouter model=moonshotai/kimi-k3

2026-07-20 02:40:41 Turn ended: model=moonshotai/kimi-k3 api_calls=9/16 budget=9/16 tool_turns=69 session=2a42b8426fb6

2026-07-20 02:41:56 API call #18: model=moonshotai/kimi-k3 provider=openrouter in=208814 out=789 cache=1280/208814 (1%)

2026-07-20 02:43:58 HTTP 402: This request requires more credits, or fewer max_tokens.
  You requested up to 65536 tokens, but can only afford 62728.
```

## What would it have cost on DeepSeek?

DeepSeek V4: $0.435/M input vs Kimi K3's $3/M. Same activity → ~$1.15.

## Prevention

1. **Never assign models priced >$1/M to `background_review` or `kanban_decomposer`**
2. Set an OpenRouter spending limit (openrouter.ai → Settings → monthly cap)  
3. Keep `max_turns` at 25-30 for routine work
4. Disable `kanban.auto_decompose` unless actively using kanban boards
5. Verify aux task assignment BEFORE restarting the session
