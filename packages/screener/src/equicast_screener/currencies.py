"""Currencies the Screener converts to US dollars."""

# Yahoo quotes some listings in a fraction of the currency, such as pence or Kuwaiti fils.
MINOR_UNITS = {"GBp": "GBP", "GBX": "GBP", "ZAc": "ZAR", "ILA": "ILS", "KWF": "KWD"}
DOLLAR = "USD"
# How many of the quoted unit make one of the main unit.
MINOR_DIVISORS = {"GBp": 100, "GBX": 100, "ZAc": 100, "ILA": 100, "KWF": 1000}


def major_unit(currency: str) -> str:
    """Return the currency itself, or the main unit of one quoted in a hundredth of it."""
    return MINOR_UNITS.get(currency, currency)


def rate_symbol(currency: str) -> str:
    """Return the Yahoo Finance symbol of the dollars one main unit of the currency is worth."""
    return f"{major_unit(currency)}{DOLLAR}=X"
