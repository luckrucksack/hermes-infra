# agent-markitdown — Hermes Integration

Installed 2026-07-20. Wraps Microsoft's MarkItDown with agent safety guardrails.

## What it does
Converts PDF, DOCX, PPTX, and other documents to clean markdown. Local-only, deterministic JSON output, size limits, file-type allowlists.

## Commands
- `agent-markitdown convert file.pdf --json` — single file to JSON with markdown + warnings
- `agent-markitdown review-pack file1.pdf file2.docx -o output.md` — bundle multiple files
- `agent-markitdown doctor` — health check
- `agent-markitdown list-types` — supported extensions

## vs other extractors
- Lighter than marker-pdf (~50MB vs ~5GB), no GPU models needed
- Safer than raw pymupdf for agent pipelines (allowlists, size limits, structured JSON)
- No OCR — for scanned docs, still need marker-pdf

## Hermes integration
Has an official Hermes skill at `integrations/hermes-agent/SKILL.md` in the repo (TGambit65/agent-markitdown). Not yet installed as a Hermes skill — the CLI is available system-wide via pip.

## Install
`pip3 install agent-markitdown`
