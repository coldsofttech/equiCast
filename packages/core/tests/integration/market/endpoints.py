"""The raw Yahoo endpoints of the fake market."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .world import World


QUERY1 = "https://query1.finance.yahoo.com"


def raw_json(world: World, url: str, params: dict[str, Any]) -> dict[str, Any]:
    """Serve the three Yahoo endpoints the bulk loaders call directly."""
    path = url.removeprefix(QUERY1)
    if path.startswith("/v7/finance/quote"):
        world._record("quotes", params["symbols"])
        result = [
            {
                "symbol": symbol,
                "longName": world.tickers[symbol]["info"].get("longName"),
                "exchange": world.tickers[symbol]["info"].get("exchange"),
                "currency": world.tickers[symbol]["info"].get("currency"),
                "quoteType": world.tickers[symbol]["info"].get("quoteType"),
                "regularMarketPrice": float(world.tickers[symbol]["daily"]["Close"].iloc[-1]),
                "regularMarketChangePercent": 1.5,
                "marketCap": world.tickers[symbol]["info"].get("marketCap"),
                "sector": world.tickers[symbol]["info"].get("sector"),
            }
            for symbol in params["symbols"].split(",")
            if symbol in world.tickers
        ]
        return {"quoteResponse": {"result": result}}
    symbol = path.rsplit("/", 1)[-1].replace("%5E", "^")
    if symbol not in world.tickers:
        raise Exception("HTTP Error 404: Not Found")
    if path.startswith("/v10/finance/quoteSummary/"):
        world._record("summary", symbol)
        info = world.tickers[symbol]["info"]
        return {
            "quoteSummary": {
                "result": [
                    {
                        "assetProfile": {"website": info.get("website")},
                        "fundProfile": {
                            "family": info.get("fundFamily"),
                            "categoryName": info.get("category"),
                            "feesExpensesInvestment": {
                                "annualReportExpenseRatio": {"raw": info.get("expenseRatio")}
                            },
                        },
                        "defaultKeyStatistics": {
                            "fundInceptionDate": {"raw": info.get("fundInceptionDate")},
                            "beta3Year": {"raw": info.get("beta3Year")},
                        },
                        "quoteType": {"longName": info.get("longName")},
                    }
                ]
            }
        }
    world._record("chart", symbol)
    frame = world.tickers[symbol]["daily"]
    return {
        "chart": {
            "result": [
                {
                    "timestamp": [int(stamp.timestamp()) for stamp in frame.index],
                    "indicators": {
                        "quote": [
                            {
                                "open": frame["Open"].tolist(),
                                "high": frame["High"].tolist(),
                                "low": frame["Low"].tolist(),
                                "close": frame["Close"].tolist(),
                                "volume": frame["Volume"].tolist(),
                            }
                        ],
                        "adjclose": [{"adjclose": frame["Close"].tolist()}],
                    },
                }
            ]
        }
    }
