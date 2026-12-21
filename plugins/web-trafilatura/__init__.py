"""Trafilatura extraction plugin form (open-source, self-hosted, no API key)."""
from __future__ import annotations

from .provider import TrafilaturaWebProvider


def register(ctx) -> None:
    ctx.register_web_search_provider(TrafilaturaWebProvider())