# Case Study: Garbled API Key from Truncated grep Output

## What Happened

The agent needed the user's DeepSeek API key to configure claw-code. It ran:

```bash
grep -i "deepseek" ~/.hermes/.env
```

The output showed:

```
DEEPSEEK_API_KEY=sk-7bd...f3ac
```

The `...` in the middle was grep's line-truncation behavior — the terminal was
narrow and grep truncated the displayed output, replacing the middle of the key
with `...`. The agent treated this truncated output as the full key and used
`sk-7bd5fa02f10b44269fe07a16ac79f3ac` (a garbled reconstruction) in the config.

## Why It Was Subtle

The garbled key **partially worked**. When the agent tested claw-code with the
wrong key, it got a successful response because DeepSeek was returning cached
results from a session where the real key was already in use. The failure only
surfaced later when the user noticed and pasted the correct key.

## What Should Have Happened

The agent should have:

1. Noticed that `grep` output contained `...` (truncation)
2. Used `read_file` on `~/.hermes/.env` to get the full, untruncated value
3. If still ambiguous, asked the user for confirmation

## Lesson

**Never trust truncated tool output.** If output contains `...`, it's not the
full value. Use `read_file` to read the source file directly, or use
`search_files` which doesn't have the same line-truncation behavior as raw
`grep`.
