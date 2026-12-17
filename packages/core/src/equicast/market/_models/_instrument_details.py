"""InstrumentDetails model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InstrumentDetails:
    """The identifying details of one security, as shown on its own page."""

    symbol: str
    name: str = ""
    exchange: str = ""
    quote_type: str = ""
    isin: str = ""
    tax_domicile: str = ""
    website: str = ""
    market_cap: float | None = None  # net assets for a fund; ``None`` if the vendor has none
