"""The general settings an account can choose from."""

from equicast.config import catalog
from equicast.errors import ValidationError
from equicast.models.settings import Choice, Currency, GeneralSettings, IncomeTaxBand

CURRENCIES = catalog.get("currencies", Currency)
CURRENCY_CODES = tuple(currency.code for currency in CURRENCIES)
TRANSACTION_TYPES = catalog.get("transaction_types", Choice)
TRANSACTION_TYPE_CODES = tuple(item.code for item in TRANSACTION_TYPES)
TAX_RESIDENCIES = catalog.get("tax_residencies", Choice)
TAX_RESIDENCY_CODES = tuple(item.code for item in TAX_RESIDENCIES)
ACCOUNT_TYPES = catalog.get("account_types", Choice)
ACCOUNT_TYPE_CODES = tuple(item.code for item in ACCOUNT_TYPES)
INCOME_TAX_BANDS = catalog.get("income_tax_bands", IncomeTaxBand)
INCOME_TAX_BAND_CODES = tuple(band.code for band in INCOME_TAX_BANDS)


def validate_general(settings: GeneralSettings) -> None:
    """Raise ``ValidationError`` if a value is not one of the supported choices."""
    choices = (
        ("currency", settings.currency, CURRENCY_CODES),
        ("transaction type", settings.transaction_type, TRANSACTION_TYPE_CODES),
        ("tax residency", settings.tax_residency, TAX_RESIDENCY_CODES),
        ("income tax band", settings.income_tax_band, INCOME_TAX_BAND_CODES),
    )
    for name, value, allowed in choices:
        if value not in allowed:
            raise ValidationError(f"{name} must be one of: {', '.join(allowed)}")
