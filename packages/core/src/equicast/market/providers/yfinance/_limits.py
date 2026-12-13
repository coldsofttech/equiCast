"""Tells when Yahoo Finance is refusing requests because there were too many."""


def _rate_limited(exc: Exception) -> bool:
    """Return whether Yahoo Finance refused the request for being one too many."""
    text = str(exc).lower()
    return type(exc).__name__ == "YFRateLimitError" or "429" in text or "too many requests" in text
