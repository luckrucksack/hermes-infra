"""Trafilatura (GPL-3.0) is the leading open-source boilerplate-removal library
for web content extraction. This provider gives Hermes a fully self-hosted
web_extract backend: no accounts, no keys, no per-call fees. The ``trafilatura``
package is an optional dependency — ``is_available()`` reflects whether the
package is importable; the plugin still registers either way so ``hermes tools``
can prompt the user to install it.

Extraction-only backend, no search.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from agent.web_search_provider import WebSearchProvider

logger = logging.getLogger(__name__)

try:
    import trafilatura

    _HAS_TRAFILATURA = True
except Exception:  # pragma: no cover - import guard
    trafilatura = None
    _HAS_TRAFILATURA = False


def _load_trafilatura():
    """Resolve the package on demand instead of only at import time.

    The interpreter Hermes runs under is replaced on update, so a process that
    booted before the package was (re)installed would otherwise report it
    missing forever. A failed import is never cached: the next extract call
    retries, and a successful install heals the running process.
    """
    global trafilatura, _HAS_TRAFILATURA
    if trafilatura is None:
        try:
            import trafilatura as _module
        except Exception:
            return None
        trafilatura = _module
        _HAS_TRAFILATURA = True
    return trafilatura


class TrafilaturaWebProvider(WebSearchProvider):
    """Extraction-only backend powered by the open-source Trafilatura library."""

    @property
    def name(self) -> str:
        return "trafilatura"

    @property
    def display_name(self) -> str:
        return "Trafilatura (open-source)"

    def is_available(self) -> bool:
        return _load_trafilatura() is not None

    def supports_search(self) -> bool:
        return False

    def supports_extract(self) -> bool:
        return True

    def extract(self, urls: list[str], **kwargs: Any) -> list[dict[str, Any]]:
        """Fetch each URL with trafilatura.fetch_url and strip boilerplate.

        Returns one dict per URL — ``{url, title, content}`` on success,
        ``{url, error}`` on failure. Never raises for a single bad page.
        """
        out: list[dict[str, Any]] = []
        output_format = "markdown" if str(kwargs.get("format", "markdown")) == "markdown" else "txt"
        module = _load_trafilatura()
        for url in urls:
            if module is None:
                out.append({"url": url, "error": "trafilatura package not installed"})
                continue
            try:
                html = module.fetch_url(url)
                if not html:
                    out.append({"url": url, "error": "fetch returned no content"})
                    continue
                content = module.extract(
                    html, output_format=output_format,
                    include_comments=False, include_tables=False, include_links=False,
                )
                title = ""
                try:
                    meta = module.extract_metadata(html)
                    title = (meta.title or "") if meta else ""
                except Exception:  # metadata is best-effort
                    title = ""
                if content:
                    out.append({"url": url, "title": title, "content": content})
                else:
                    out.append({"url": url, "title": title, "content": "", "error": "no extractable content"})
            except Exception as exc:
                logger.warning("Trafilatura extract error for %s: %s", url, exc)
                out.append({"url": url, "error": f"Trafilatura extract failed: {exc}"})
        return out