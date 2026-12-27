# Condition-Based Waiting

## Overview

Flaky tests often guess at timing with arbitrary delays. This creates race conditions where tests pass on fast machines but fail under load or in CI.

**Core principle:** Wait for the actual condition you care about, not a guess about how long it takes.

## When to Use

- Tests have arbitrary delays (`time.sleep()`, `setTimeout`)
- Tests are flaky (pass sometimes, fail under load)
- Tests timeout when run in parallel
- Waiting for async operations to complete

**Don't use when:**
- Testing actual timing behavior (debounce, throttle intervals)
- Always document WHY if using arbitrary timeout

## Core Pattern

```python
# ❌ BEFORE: Guessing at timing
time.sleep(0.05)
result = get_result()
assert result is not None

# ✅ AFTER: Waiting for condition
result = wait_for(lambda: get_result(), "result to be available")
assert result is not None
```

```typescript
// ❌ BEFORE: Guessing at timing
await new Promise(r => setTimeout(r, 50));
const result = getResult();
expect(result).toBeDefined();

// ✅ AFTER: Waiting for condition
await waitFor(() => getResult() !== undefined);
const result = getResult();
expect(result).toBeDefined();
```

## Quick Patterns

- **Wait for event:** `wait_for(lambda: any(e.type == 'DONE' for e in events))`
- **Wait for state:** `wait_for(lambda: machine.state == 'ready')`
- **Wait for count:** `wait_for(lambda: len(items) >= 5)`
- **Wait for file:** `wait_for(lambda: os.path.exists(path))`
- **Complex condition:** `wait_for(lambda: obj.ready and obj.value > 10)`

## Python Implementation

```python
import time
from typing import Callable, TypeVar

T = TypeVar('T')

def wait_for(
    condition: Callable[[], T | None],
    description: str,
    timeout_ms: int = 5000,
    poll_ms: int = 10,
) -> T:
    """Poll a condition until it returns a truthy value or timeout."""
    start = time.monotonic()
    while True:
        result = condition()
        if result:
            return result
        if (time.monotonic() - start) * 1000 > timeout_ms:
            raise TimeoutError(
                f"Timeout waiting for {description} after {timeout_ms}ms"
            )
        time.sleep(poll_ms / 1000)
```

## TypeScript Implementation

```typescript
async function waitFor<T>(
  condition: () => T | undefined | null | false,
  description: string,
  timeoutMs = 5000
): Promise<T> {
  const startTime = Date.now();
  while (true) {
    const result = condition();
    if (result) return result;
    if (Date.now() - startTime > timeoutMs) {
      throw new Error(`Timeout waiting for ${description} after ${timeoutMs}ms`);
    }
    await new Promise(r => setTimeout(r, 10));
  }
}
```

## Common Mistakes

- **❌ Polling too fast:** `time.sleep(0.001)` — wastes CPU
- **✅ Fix:** Poll every 10ms

- **❌ No timeout:** Loop forever if condition never met
- **✅ Fix:** Always include timeout with clear error

- **❌ Stale data:** Cache state before loop
- **✅ Fix:** Call getter inside loop for fresh data

## When Arbitrary Timeout IS Correct

```python
# Tool ticks every 100ms — need 2 ticks to verify partial output
wait_for(lambda: manager.events, "TOOL_STARTED event")  # First: wait for condition
time.sleep(0.2)  # Then: wait for timed behavior
# 200ms = 2 ticks at 100ms intervals — documented and justified
```

**Requirements:**
1. First wait for triggering condition
2. Based on known timing (not guessing)
3. Comment explaining WHY
