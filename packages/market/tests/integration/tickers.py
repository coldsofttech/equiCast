"""The securities in the fake market."""

import types
from typing import Any

from .frames import ZONE, _daily, _dividends, _hourly, pd


def sample_tickers() -> dict[str, dict[str, Any]]:
    return {
        "AAPL": {
            "info": {
                "quoteType": "EQUITY",
                "longName": "Apple Inc.",
                "shortName": "Apple",
                "exchange": "NMS",
                "currency": "USD",
                "website": "https://www.apple.com",
                "sector": "Technology",
                "industry": "Consumer Electronics",
                "longBusinessSummary": "Designs phones and computers.",
                "address1": "One Apple Park Way",
                "city": "Cupertino",
                "state": "CA",
                "zip": "95014",
                "country": "United States",
                "fullTimeEmployees": 164000,
                "firstTradeDateMilliseconds": 345479400000,
                "companyOfficers": [
                    {"name": "Tim Cook", "title": "CEO & Director"},
                    {"name": "Kevan Parekh", "title": "CFO"},
                ],
                "currentPrice": 200.5,
                "regularMarketPreviousClose": 199.0,
                "regularMarketDayLow": 198.0,
                "regularMarketDayHigh": 202.0,
                "marketCap": 3.0e12,
                "trailingEps": 6.0,
                "trailingPE": 33.4,
                "debtToEquity": 150.0,
                "freeCashflow": 100.0,
                "sharesOutstanding": 4.0,
                "marketState": "REGULAR",
            },
            "isin": "US0378331005",
            "dividends": _dividends(),
            "daily": _daily(),
            "hourly": _hourly(),
            "metadata": {},
            "splits": pd.Series([4.0], index=pd.DatetimeIndex(["2020-08-31"], tz=ZONE)),
            "upgrades": pd.DataFrame(
                {"Firm": ["Acme"], "Action": ["up"], "FromGrade": ["Hold"], "ToGrade": ["Buy"]},
                index=pd.DatetimeIndex(["2026-02-02"], tz=ZONE),
            ),
            "earnings": pd.DataFrame(
                {"EPS Estimate": [1.5], "Reported EPS": [1.6], "Surprise(%)": [6.7]},
                index=pd.DatetimeIndex(["2026-01-30"], tz=ZONE),
            ),
            "news": [
                {
                    "content": {
                        "title": "Apple unveils new chip",
                        "pubDate": "2026-03-02T14:30:00Z",
                        "canonicalUrl": {"url": "https://news.example.com/apple-chip"},
                        "provider": {"displayName": "Example News"},
                        "summary": "A faster chip.",
                        "thumbnail": {"originalUrl": "https://img.newsfeed.example/chip.jpg"},
                    }
                },
                {"content": {"title": "", "pubDate": "2026-03-01T00:00:00Z"}},
            ],
        },
        "VTI": {
            "info": {
                "quoteType": "ETF",
                "longName": "Vanguard Total Stock Market ETF",
                "exchange": "PCX",
                "currency": "USD",
                "fundFamily": "Vanguard",
                "category": "Large Blend",
                "expenseRatio": 0.0003,
                "fundInceptionDate": 990662400,
                "beta3Year": 1.02,
                "marketState": "CLOSED",
                "currentPrice": 280.0,
            },
            "isin": "US9229087690",
            "dividends": _dividends(),
            "daily": _daily(start_price=250.0),
            "hourly": _hourly(),
            "metadata": {},
            "splits": None,
            "upgrades": None,
            "earnings": None,
            "news": [],
        },
        "^FTSE": {
            "info": {
                "quoteType": "INDEX",
                "longName": "FTSE 100",
                "exchange": "FGI",
                "currency": "GBP",
                "marketState": "PRE",
            },
            "isin": "",
            "dividends": None,
            "daily": _daily(start_price=8000.0),
            "hourly": _hourly(),
            "metadata": {},
            "splits": None,
            "upgrades": None,
            "earnings": None,
            "news": [],
        },
        "SAP.DE": {
            "info": {
                "quoteType": "EQUITY",
                "longName": "SAP SE",
                "exchange": "GER",
                "currency": "EUR",
                "website": "https://www.sap.com",
            },
            "isin": "DE0007164600",
            "dividends": None,
            "daily": _daily(start_price=150.0),
            "hourly": _hourly(),
            "metadata": {},
            "splits": None,
            "upgrades": None,
            "earnings": None,
            "news": [],
            "fast_info": types.SimpleNamespace(
                last_price=151.5, previous_close=150.0, currency="EUR"
            ),
        },
    }
