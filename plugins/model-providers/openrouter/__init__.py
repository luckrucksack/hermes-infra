"""OpenRouter profile override: ask for per-call usage accounting and report the real cost.

Why this exists
---------------
``agent/usage_pricing.py`` has a reported-cost hook: ``estimate_usage_cost`` calls
``profile.get_usage_cost(model, usage)`` and returns it verbatim when it is not None.
No bundled profile implements that method (``providers/base.py`` returns None), so
every row in ``session_model_usage`` is an estimate and ``actual_cost_usd`` is never
written — the ledger cannot show real spend.

OpenRouter returns the exact charge for a call in ``usage.cost`` (plus
``cost_details.upstream_inference_cost``) when the request carries
``"usage": {"include": true}``. This plugin adds that field and reads the answer back.

Layer: bespoke. User plugins override bundled ones on name collision, so this replaces
the bundled ``openrouter`` profile without editing ``~/.hermes/hermes-agent``.
"""

from __future__ import annotations

import importlib.util
import logging
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import providers as _providers_pkg
from agent.usage_pricing import CostResult
from providers import register_provider

logger = logging.getLogger(__name__)

_BUNDLED = (
    Path(_providers_pkg.__file__).resolve().parent.parent
    / "plugins" / "model-providers" / "openrouter" / "__init__.py"
)


def _load_bundled_profile_class():
    """Load the bundled OpenRouter profile so this plugin can extend, not fork, it."""
    spec = importlib.util.spec_from_file_location("_hermes_bundled_openrouter_profile", _BUNDLED)
    if spec is None or spec.loader is None:
        raise ImportError(f"bundled openrouter profile missing at {_BUNDLED}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.OpenRouterProfile


def _openrouter_route(context: dict[str, Any]) -> bool:
    """True when the call actually lands on OpenRouter (or its default base URL)."""
    base_url = context.get("base_url") or ""
    return not base_url or "openrouter.ai" in str(base_url)


class UsageCostOpenRouter(_load_bundled_profile_class()):
    """Bundled OpenRouter behaviour + provider-reported per-call cost."""

    def build_extra_body(self, *, session_id: str | None = None, **context: Any) -> dict[str, Any]:
        body = super().build_extra_body(session_id=session_id, **context)
        if _openrouter_route(context):
            body.setdefault("usage", {"include": True})
        return body

    def get_usage_cost(self, model: str, usage: Any) -> CostResult | None:
        """The charge OpenRouter reported for this call, or None to fall back to pricing tables."""
        raw = getattr(usage, "raw_usage", None)
        if not isinstance(raw, dict):
            return None
        reported = raw.get("cost")
        if reported is None:
            return None
        try:
            amount = Decimal(str(reported))
        except (InvalidOperation, TypeError, ValueError):
            logger.warning("openrouter: unreadable usage.cost %r for %s", reported, model)
            return None
        details = raw.get("cost_details") if isinstance(raw.get("cost_details"), dict) else {}
        notes = ("usage.cost from the OpenRouter response",)
        upstream = details.get("upstream_inference_cost")
        if upstream is not None:
            notes += (f"upstream inference cost {upstream}",)
        return CostResult(
            amount_usd=amount,
            status="actual",
            source="provider_cost_api",
            label=f"${amount:.6f} reported by OpenRouter",
            fetched_at=datetime.now(timezone.utc),
            notes=notes,
        )


register_provider(UsageCostOpenRouter(
    name="openrouter", aliases=("or",), env_vars=("OPENROUTER_API_KEY",), display_name="OpenRouter",
    description="OpenRouter — unified API for 200+ models (per-call cost accounting)",
    signup_url="https://openrouter.ai/keys",
    base_url="https://openrouter.ai/api/v1", models_url="https://openrouter.ai/api/v1/models",
    fallback_models=(
        "anthropic/claude-sonnet-4.6", "openai/gpt-5.4", "deepseek/deepseek-chat", "google/gemini-3.8-flash",
        "google/gemini-3.7-flash", "qwen/qwen3-plus",
    ),
))
