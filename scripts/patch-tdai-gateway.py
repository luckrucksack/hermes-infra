#!/usr/bin/env python3
"""Point a TencentDB memory gateway config at the LLM router, with a short
timeout. Idempotent. Keeps every other line (embeddings, keys) untouched.

Usage: patch-tdai-gateway.py <path/to/tdai-gateway.yaml>
"""
import re
import sys

ROUTER = "http://127.0.0.1:8430/v1"
MODEL = "deepseek/deepseek-v4.1-flash-1214"   # the one cheap paid leg the router pins
TIMEOUT_MS = "60000"                     # was 240000; router chain deadline is 45s


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: patch-tdai-gateway.py <tdai-gateway.yaml>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    lines = open(path, encoding="utf-8").read().splitlines(keepends=True)
    out, in_llm, changed = [], False, []
    for line in lines:
        stripped = line.strip()
        if re.match(r"^llm:\s*$", line):
            in_llm = True
            out.append(line)
            continue
        if in_llm and line[:1] not in (" ", "\t", "\n", "") and stripped:
            in_llm = False  # left the llm block
        if in_llm:
            if re.match(r"^\s*baseUrl:", line) and "8430" not in line:
                line = re.sub(r"baseUrl:.*", f"baseUrl: {ROUTER}", line)
                changed.append("baseUrl")
            elif re.match(r"^\s*model:", line) and MODEL not in line:
                line = re.sub(r"model:.*", f"model: {MODEL}", line)
                changed.append("model")
            elif re.match(r"^\s*timeoutMs:", line):
                line = re.sub(r"timeoutMs:.*", f"timeoutMs: {TIMEOUT_MS}", line)
                changed.append("timeoutMs")
        out.append(line)
    open(path, "w", encoding="utf-8").write("".join(out))
    print(f"{path}: set {changed or 'nothing (already current)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
