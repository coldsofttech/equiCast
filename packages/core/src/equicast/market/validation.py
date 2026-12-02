from __future__ import annotations


def check_symbol(symbol: str) -> str:
    """Return the trimmed symbol, or raise ``ValidationError`` if it is empty or too long."""
    from equicast.config import catalog
    from equicast.errors import ValidationError

    limit: int = catalog.section("market_limits", catalog.MARKET)["symbol_length"]
    symbol = symbol.strip()
    if not symbol or len(symbol) > limit:
        raise ValidationError(f"symbol must be between 1 and {limit} characters")
    return symbol


def check_website(website: str) -> str:
    """Return the trimmed website, or raise ``ValidationError`` if it is empty or too long."""
    from equicast.config import catalog
    from equicast.errors import ValidationError

    limit: int = catalog.section("market_limits", catalog.MARKET)["website_length"]
    website = website.strip()
    if not website or len(website) > limit:
        raise ValidationError(f"website must be between 1 and {limit} characters")
    return website
