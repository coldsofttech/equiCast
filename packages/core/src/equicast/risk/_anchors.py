"""Place an instrument under an anchor from its quote type, fund category and name."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.risk._models import RiskAnchor, RiskRule


def risk_anchor(quote_type: str, category: str = "", name: str = "") -> RiskAnchor:
    """Return the anchor of an instrument.

    ``quote_type`` and ``category`` are the vendor's, ``name`` is the instrument's. Leveraged,
    inverse and money-market instruments are recognised by the keywords in ``risk.core.toml``.
    """
    from equicast.risk._config import risk_config

    config = risk_config()
    kind = quote_type.strip().upper()
    key = config.fixed_types.get(kind)
    if key is None:
        words = _words(category), _words(name)
        key = next(
            (rule.anchor for rule in config.rules if _matches(rule, *words)),
            config.fallback_types.get(kind, "measured"),
        )
    return config.anchors[key]


def _words(text: str) -> str:
    """Return the text as lower-case words with a space at each end, to match whole words."""
    import re

    return f" {re.sub(r'[^a-z0-9]+', ' ', text.lower()).strip()} "


def _has(text: str, keywords: tuple[str, ...]) -> bool:
    return any(_words(keyword) in text for keyword in keywords)


def _matches(rule: RiskRule, category: str, name: str) -> bool:
    if _has(category, rule.category):
        return True
    return _has(name, rule.name) and not _has(name, rule.name_exclude)
