import pytest

from equicast.risk import risk_anchor


@pytest.mark.parametrize(
    ("quote_type", "category", "name", "expected"),
    [
        ("CRYPTOCURRENCY", "", "Bitcoin USD", "speculative"),
        ("FUTURE", "", "Crude Oil", "speculative"),
        ("ETF", "Trading--Leveraged Equity", "", "speculative"),
        ("ETF", "", "ProShares UltraShort S&P500", "speculative"),
        ("ETF", "", "WisdomTree FTSE 100 3x Daily", "speculative"),
        ("ETF", "Digital Assets", "", "speculative"),
        ("ETF", "Ultrashort Bond", "iShares Ultrashort Bond ETF", "cash"),
        ("MUTUALFUND", "", "Vanguard Sterling Money Market", "cash"),
        ("MONEYMARKET", "", "", "cash"),
        ("ETF", "Short Government", "", "short_bonds"),
        ("ETF", "Short-Term Bond", "ProShares Short Term Bond", "short_bonds"),
        ("ETF", "Long Government", "", "core_bonds"),
        ("ETF", "High Yield Bond", "", "risky_bonds"),
        ("ETF", "Emerging Markets Bond", "", "risky_bonds"),
        ("MUTUALFUND", "Allocation--50% to 70% Equity", "", "allocation"),
        ("ETF", "Diversified Emerging Mkts", "", "narrow_equity"),
        ("ETF", "Small Value", "", "narrow_equity"),
        ("ETF", "Large Blend", "", "broad_equity"),
        ("EQUITY", "", "Apple Inc.", "shares"),
        ("equity", "", "", "shares"),
        ("CURRENCY", "", "GBP/USD", "measured"),
        ("INDEX", "", "FTSE 100", "measured"),
        ("ETF", "", "Some Fund", "measured"),
        ("", "", "", "measured"),
    ],
)
def test_anchor(quote_type: str, category: str, name: str, expected: str) -> None:
    assert risk_anchor(quote_type, category, name).key == expected


def test_fixed_and_measured_only() -> None:
    assert risk_anchor("CRYPTOCURRENCY").fixed
    assert risk_anchor("INDEX").measured_only
    assert not risk_anchor("EQUITY").fixed
