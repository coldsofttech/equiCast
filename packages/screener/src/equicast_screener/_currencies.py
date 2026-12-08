"""Currencies the Screener converts to US dollars."""

# Yahoo quotes some listings in a fraction of the currency, such as pence or Kuwaiti fils.
_MINOR_UNITS = {"GBp": "GBP", "GBX": "GBP", "ZAc": "ZAR", "ILA": "ILS", "KWF": "KWD"}
_DOLLAR = "USD"
# How many of the quoted unit make one of the main unit.
_MINOR_DIVISORS = {"GBp": 100, "GBX": 100, "ZAc": 100, "ILA": 100, "KWF": 1000}


def _major_unit(currency: str) -> str:
    """Return the currency itself, or the main unit of one quoted in a hundredth of it."""
    return _MINOR_UNITS.get(currency, currency)


def _rate_symbol(currency: str) -> str:
    """Return the Yahoo Finance symbol of the dollars one main unit of the currency is worth."""
    return f"{_major_unit(currency)}{_DOLLAR}=X"
