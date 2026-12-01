from datetime import UTC, date, datetime
from typing import Any

import pytest
from equicast.models import DividendPayment, InstrumentStats, PriceRange
from equicast_market import (
    CompanyProfile,
    EarningsEvent,
    InstrumentDetails,
    IntradayBar,
    IntradaySeries,
    MarketDataError,
    NewsArticle,
    Officer,
    PriceBar,
    Quote,
    RatingEvent,
    SplitEvent,
)
from fastapi.testclient import TestClient

BASE = "/api/v1/market/instruments"
DAY = date(2026, 3, 2)

# (path suffix, market method, result to give for a clean answer)
GET_ENDPOINTS: list[tuple[str, str]] = [
    ("", "details"),
    ("/market-status", "market_open"),
    ("/cagr", "cagr"),
    ("/history", "history"),
    ("/intraday", "intraday"),
    ("/stats", "stats"),
    ("/profile", "profile"),
    ("/pressure", "pressure"),
    ("/news", "news"),
    ("/dividends", "dividends"),
    ("/events", "events"),
]
NOT_FOUND = {"", "/stats", "/profile"}


# --- shared behaviour ---------------------------------------------------------------------------


@pytest.mark.parametrize(("suffix", "method"), GET_ENDPOINTS)
def test_a_vendor_failure_is_502(client: TestClient, market: Any, suffix: str, method: str) -> None:
    market.results[method] = MarketDataError("the vendor is down")
    response = client.get(f"{BASE}/AAPL{suffix}")
    assert response.status_code == 502
    assert response.json()["detail"] == "the vendor is down"


@pytest.mark.parametrize(("suffix", "method"), GET_ENDPOINTS)
def test_a_symbol_the_search_refuses_is_422(
    client: TestClient, market: Any, suffix: str, method: str
) -> None:
    market.results[method] = ValueError("symbol must be between 1 and 20 characters")
    assert client.get(f"{BASE}/AAPL{suffix}").status_code == 422


@pytest.mark.parametrize(("suffix", "method"), GET_ENDPOINTS)
def test_a_too_long_symbol_is_422_before_the_vendor_is_asked(
    client: TestClient, market: Any, suffix: str, method: str
) -> None:
    assert client.get(f"{BASE}/{'S' * 21}{suffix}").status_code == 422
    assert market.calls == []


@pytest.mark.parametrize(("suffix", "method"), GET_ENDPOINTS)
def test_the_symbol_reaches_the_market(
    client: TestClient, market: Any, suffix: str, method: str
) -> None:
    client.get(f"{BASE}/BRK-B{suffix}")
    assert market.called(method)[0][0] == "BRK-B"


@pytest.mark.parametrize("suffix", sorted(NOT_FOUND))
def test_an_unknown_instrument_is_404(client: TestClient, suffix: str) -> None:
    response = client.get(f"{BASE}/NOPE{suffix}")
    assert response.status_code == 404
    assert response.json()["detail"] == "no instrument with this symbol"


# --- details ------------------------------------------------------------------------------------


def test_details(client: TestClient, market: Any) -> None:
    market.results["details"] = InstrumentDetails(
        "AAPL", "Apple Inc.", "NMS", "EQUITY", "US0378331005", "US", "https://www.apple.com"
    )
    assert client.get(f"{BASE}/AAPL").json() == {
        "symbol": "AAPL",
        "name": "Apple Inc.",
        "exchange": "NMS",
        "quote_type": "EQUITY",
        "isin": "US0378331005",
        "tax_domicile": "US",
        "website": "https://www.apple.com",
        "icon_url": "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
    }


def test_details_without_a_website_have_no_icon_link(client: TestClient, market: Any) -> None:
    market.results["details"] = InstrumentDetails("AAPL")
    assert client.get(f"{BASE}/AAPL").json()["icon_url"] is None


# --- market status ------------------------------------------------------------------------------


@pytest.mark.parametrize("state", [True, False, None])
def test_market_status(client: TestClient, market: Any, state: bool | None) -> None:
    market.results["market_open"] = state
    assert client.get(f"{BASE}/AAPL/market-status").json() == {"open": state}


# --- live price ---------------------------------------------------------------------------------


def test_a_first_live_request_has_no_price_yet(client: TestClient, live: Any) -> None:
    body = client.get(f"{BASE}/AAPL/live").json()
    assert body == {
        "price": None,
        "previous_close": None,
        "change_percent": None,
        "currency": "",
        "updated": None,
    }
    assert live.calls == [("yahoo_finance", "AAPL", 5)]


def test_a_stored_live_price_is_returned_with_its_change(client: TestClient, live: Any) -> None:
    live.answer = (Quote(110.0, 100.0, "USD"), datetime(2026, 3, 2, 12, tzinfo=UTC))
    body = client.get(f"{BASE}/AAPL/live").json()
    assert body["price"] == 110.0
    assert body["previous_close"] == 100.0
    assert body["change_percent"] == pytest.approx(0.1)
    assert body["currency"] == "USD"
    assert body["updated"].startswith("2026-03-02T12:00:00")


@pytest.mark.parametrize("previous", [None, 0.0])
def test_no_change_without_a_previous_close(
    client: TestClient, live: Any, previous: float | None
) -> None:
    live.answer = (Quote(110.0, previous, "USD"), datetime(2026, 3, 2, tzinfo=UTC))
    assert client.get(f"{BASE}/AAPL/live").json()["change_percent"] is None


def test_the_refresh_rate_and_provider_are_passed_on(client: TestClient, live: Any) -> None:
    client.get(
        f"{BASE}/AAPL/live",
        params={"refresh_minutes": 15},
        headers={"X-Market-Provider": "yahoo_finance"},
    )
    assert live.calls == [("yahoo_finance", "AAPL", 15)]


@pytest.mark.parametrize("minutes", [0, -1, 61])
def test_a_refresh_rate_out_of_range_is_422(client: TestClient, live: Any, minutes: int) -> None:
    assert client.get(f"{BASE}/AAPL/live", params={"refresh_minutes": minutes}).status_code == 422
    assert live.calls == []


def test_a_blank_symbol_is_422(client: TestClient, live: Any) -> None:
    assert client.get(f"{BASE}/%20/live").status_code == 422
    assert live.calls == []


def test_an_unknown_provider_is_422(client: TestClient) -> None:
    assert (
        client.get(f"{BASE}/AAPL/live", headers={"X-Market-Provider": "bloomberg"}).status_code
        == 422
    )


# --- growth -------------------------------------------------------------------------------------


def test_growth_is_keyed_by_years_as_text(client: TestClient, market: Any) -> None:
    market.results["cagr"] = {1: 0.1, 5: None, 10: 0.07}
    assert client.get(f"{BASE}/AAPL/cagr").json() == {"cagr": {"1": 0.1, "5": None, "10": 0.07}}


# --- history ------------------------------------------------------------------------------------


def test_history_is_returned_as_parallel_lists(client: TestClient, market: Any) -> None:
    market.results["history"] = [
        PriceBar(DAY, 1.0, 3.0, 0.5, 2.0, 100),
        PriceBar(date(2026, 3, 3), 2.0, 4.0, 1.5, 3.0, 200),
    ]
    assert client.get(f"{BASE}/AAPL/history").json() == {
        "dates": ["2026-03-02", "2026-03-03"],
        "open": [1.0, 2.0],
        "high": [3.0, 4.0],
        "low": [0.5, 1.5],
        "close": [2.0, 3.0],
    }


def test_no_history_is_empty_lists(client: TestClient) -> None:
    assert client.get(f"{BASE}/AAPL/history").json() == {
        "dates": [],
        "open": [],
        "high": [],
        "low": [],
        "close": [],
    }


# --- intraday -----------------------------------------------------------------------------------


def test_intraday_with_a_session(client: TestClient, market: Any) -> None:
    start = datetime(2026, 3, 2, 14, 30, tzinfo=UTC)
    end = datetime(2026, 3, 2, 21, tzinfo=UTC)
    bar = IntradayBar(datetime(2026, 3, 2, 15, tzinfo=UTC), 1.0, 2.0, 0.5, 1.5, 10)
    market.results["intraday"] = IntradaySeries([bar], start, end)
    body = client.get(f"{BASE}/AAPL/intraday").json()
    assert body["times"] == ["2026-03-02T15:00:00+00:00"]
    assert (body["open"], body["high"], body["low"], body["close"]) == ([1.0], [2.0], [0.5], [1.5])
    assert body["session_start"].startswith("2026-03-02T14:30:00")
    assert body["session_end"].startswith("2026-03-02T21:00:00")


def test_intraday_without_a_session(client: TestClient, market: Any) -> None:
    market.results["intraday"] = IntradaySeries()
    body = client.get(f"{BASE}/AAPL/intraday").json()
    assert body["times"] == []
    assert (body["session_start"], body["session_end"]) == (None, None)


@pytest.mark.parametrize(
    ("params", "interval"), [({}, "1h"), ({"interval": "5m"}, "5m"), ({"interval": "1h"}, "1h")]
)
def test_the_interval_is_passed_on(
    client: TestClient, market: Any, params: dict[str, str], interval: str
) -> None:
    market.results["intraday"] = IntradaySeries()
    client.get(f"{BASE}/AAPL/intraday", params=params)
    assert market.called("intraday") == [("AAPL", interval)]


@pytest.mark.parametrize("interval", ["1d", "15m", "", "1H"])
def test_an_unsupported_interval_is_422(client: TestClient, market: Any, interval: str) -> None:
    assert client.get(f"{BASE}/AAPL/intraday", params={"interval": interval}).status_code == 422
    assert market.calls == []


# --- stats --------------------------------------------------------------------------------------


def test_stats_copy_every_figure(client: TestClient, market: Any) -> None:
    market.results["stats"] = InstrumentStats(
        currency="USD",
        price=100.0,
        market_cap=1e9,
        pe_ratio=25.0,
        beta=1.2,
        volatility=0.2,
        dividend_yield=0.01,
        dividend_rate=1.0,
        dividend_frequency="Quarterly",
        payout_ratio=0.3,
        forward_pe=20.0,
        peg_ratio=2.0,
        price_to_book=3.0,
        price_to_sales=4.0,
        ev_to_ebitda=12.0,
        trailing_eps=4.0,
        forward_eps=5.0,
        free_cash_flow_per_share=7.0,
        gross_margin=0.4,
        operating_margin=0.3,
        profit_margin=0.2,
        return_on_equity=0.5,
        return_on_assets=0.1,
        debt_to_equity=1.5,
        sharpe_ratio=1.1,
        max_drawdown=-0.3,
        day=PriceRange(98.0, 102.0),
        year=PriceRange(80.0, 120.0),
    )
    body = client.get(f"{BASE}/AAPL/stats").json()
    assert body["currency"] == "USD"
    assert body["dividend_frequency"] == "Quarterly"
    assert body["day"] == {"low": 98.0, "high": 102.0}
    assert body["year"] == {"low": 80.0, "high": 120.0}
    expected = InstrumentStats.__dataclass_fields__
    assert set(body) == set(expected)
    for name in expected:
        if name not in {"day", "year"}:
            assert body[name] == getattr(market.results["stats"], name), name


def test_stats_with_nothing_but_a_currency(client: TestClient, market: Any) -> None:
    market.results["stats"] = InstrumentStats(currency="GBP")
    body = client.get(f"{BASE}/AAPL/stats").json()
    assert body["currency"] == "GBP"
    assert body["price"] is None
    assert (body["day"], body["year"]) == (None, None)


# --- profile ------------------------------------------------------------------------------------


def test_profile(client: TestClient, market: Any) -> None:
    market.results["profile"] = CompanyProfile(
        description="Phones.",
        sector="Technology",
        industry="Electronics",
        website="https://www.apple.com",
        address="One Apple Park Way",
        country="United States",
        region="us",
        employees=164000,
        first_trade_date="1980-12-12",
        ceos=(Officer("Tim Cook", "CEO"), Officer("Jane Roe", "Co-CEO")),
    )
    assert client.get(f"{BASE}/AAPL/profile").json() == {
        "description": "Phones.",
        "sector": "Technology",
        "industry": "Electronics",
        "website": "https://www.apple.com",
        "address": "One Apple Park Way",
        "country": "United States",
        "region": "us",
        "employees": 164000,
        "first_trade_date": "1980-12-12",
        "ceos": [{"name": "Tim Cook", "role": "CEO"}, {"name": "Jane Roe", "role": "Co-CEO"}],
    }


def test_an_empty_profile(client: TestClient, market: Any) -> None:
    market.results["profile"] = CompanyProfile()
    body = client.get(f"{BASE}/AAPL/profile").json()
    assert (body["employees"], body["ceos"]) == (None, [])


# --- pressure -----------------------------------------------------------------------------------


def test_pressure(client: TestClient, market: Any) -> None:
    market.results["pressure"] = (0.6, 0.4)
    assert client.get(f"{BASE}/AAPL/pressure").json() == {"buyers": 0.6, "sellers": 0.4}


def test_no_pressure_without_enough_history(client: TestClient) -> None:
    assert client.get(f"{BASE}/AAPL/pressure").json() == {"buyers": None, "sellers": None}


# --- news ---------------------------------------------------------------------------------------


def article(**fields: Any) -> NewsArticle:
    base: dict[str, Any] = {
        "title": "Apple rises",
        "publisher": "Example",
        "url": "https://news.example/a",
        "published": datetime(2026, 3, 2, 14, tzinfo=UTC),
        "summary": "A summary",
        "image": "https://img.example/a.jpg",
    }
    base.update(fields)
    return NewsArticle(**base)


def test_news(client: TestClient, market: Any) -> None:
    market.results["news"] = [article()]
    [item] = client.get(f"{BASE}/AAPL/news").json()["articles"]
    assert item["title"] == "Apple rises"
    assert item["publisher"] == "Example"
    assert item["url"] == "https://news.example/a"
    assert item["published"].startswith("2026-03-02T14:00:00")
    assert (item["summary"], item["image"]) == ("A summary", "https://img.example/a.jpg")


def test_the_days_are_passed_on(client: TestClient, market: Any) -> None:
    client.get(f"{BASE}/AAPL/news", params={"days": 7})
    client.get(f"{BASE}/AAPL/news")
    assert market.called("news") == [("AAPL", 7), ("AAPL", 30)]


def test_a_long_summary_is_cut_to_two_thousand_characters(client: TestClient, market: Any) -> None:
    market.results["news"] = [article(summary="s" * 5000)]
    [item] = client.get(f"{BASE}/AAPL/news").json()["articles"]
    assert len(item["summary"]) == 2000


def test_news_keeps_the_markets_order(client: TestClient, market: Any) -> None:
    market.results["news"] = [article(title="newest"), article(title="older")]
    titles = [a["title"] for a in client.get(f"{BASE}/AAPL/news").json()["articles"]]
    assert titles == ["newest", "older"]


@pytest.mark.parametrize("days", [0, -1, 366])
def test_days_out_of_range_are_422(client: TestClient, market: Any, days: int) -> None:
    assert client.get(f"{BASE}/AAPL/news", params={"days": days}).status_code == 422
    assert market.calls == []


# --- dividends ----------------------------------------------------------------------------------


def test_dividends(client: TestClient, market: Any) -> None:
    market.results["dividends"] = [
        DividendPayment(DAY, 0.25, "USD", 0.19, 0.76),
        DividendPayment(date(2026, 6, 1), 0.3, None),
    ]
    assert client.get(f"{BASE}/AAPL/dividends").json() == {
        "payments": [
            {
                "date": "2026-03-02",
                "amount": 0.25,
                "currency": "USD",
                "converted": 0.19,
                "rate": 0.76,
            },
            {
                "date": "2026-06-01",
                "amount": 0.3,
                "currency": None,
                "converted": None,
                "rate": None,
            },
        ]
    }


def test_the_currency_defaults_to_pounds(client: TestClient, market: Any) -> None:
    client.get(f"{BASE}/AAPL/dividends")
    client.get(f"{BASE}/AAPL/dividends", params={"currency": "USD"})
    assert market.called("dividends") == [("AAPL", "GBP"), ("AAPL", "USD")]


@pytest.mark.parametrize("currency", ["", "US", "USDD"])
def test_a_currency_of_the_wrong_length_is_422(
    client: TestClient, market: Any, currency: str
) -> None:
    assert client.get(f"{BASE}/AAPL/dividends", params={"currency": currency}).status_code == 422
    assert market.calls == []


# --- events -------------------------------------------------------------------------------------


def test_events_of_every_kind(client: TestClient, market: Any) -> None:
    market.results["events"] = [
        SplitEvent(date(2020, 8, 31), 4.0),
        RatingEvent(date(2026, 2, 1), "Acme", "up", "Hold", "Buy", "Raises", 100.0, 120.0),
        EarningsEvent(DAY, 1.5, 1.6, 6.7),
    ]
    events = client.get(f"{BASE}/AAPL/events").json()["events"]
    assert [e["type"] for e in events] == ["split", "rating", "earnings"]
    assert events[0] == {"type": "split", "date": "2020-08-31", "ratio": 4.0}
    assert events[1] == {
        "type": "rating",
        "date": "2026-02-01",
        "firm": "Acme",
        "action": "up",
        "from_grade": "Hold",
        "to_grade": "Buy",
        "price_target_action": "Raises",
        "prior_price_target": 100.0,
        "current_price_target": 120.0,
    }
    assert events[2] == {
        "type": "earnings",
        "date": "2026-03-02",
        "eps_estimate": 1.5,
        "reported_eps": 1.6,
        "surprise_pct": 6.7,
    }


def test_an_earnings_date_not_yet_reported(client: TestClient, market: Any) -> None:
    market.results["events"] = [EarningsEvent(DAY)]
    [event] = client.get(f"{BASE}/AAPL/events").json()["events"]
    assert (event["eps_estimate"], event["reported_eps"], event["surprise_pct"]) == (
        None,
        None,
        None,
    )


def test_no_events_is_an_empty_list(client: TestClient) -> None:
    assert client.get(f"{BASE}/AAPL/events").json() == {"events": []}
