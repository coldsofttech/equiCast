import json
from pathlib import Path

import pytest

from equicast import IsinSource, IsinStore, ValidationError
from equicast import isin as isin_module
from equicast.isin import (
    MAX_EXCHANGE_LENGTH,
    MAX_TICKER_LENGTH,
    CommunityIsinList,
    ResolvedIsin,
    normalize_isin,
    report_url,
)

VWRL = "IE00B3RBWM25"
APPLE = "US0378331005"


def _store(tmp_path: Path, overrides: dict[str, str] | None = None) -> IsinStore:
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps({"version": 1, "overrides": overrides or {}}), encoding="utf-8")
    community = CommunityIsinList(tmp_path / "cache.json", seed_path=seed)
    return IsinStore(tmp_path / "test.db", community)


def test_normalize_isin_accepts_a_valid_isin_in_any_case() -> None:
    assert normalize_isin(f" {VWRL.lower()} ") == VWRL


@pytest.mark.parametrize("isin", ["", "IE00B3RBWM26", "IE00B3RBWM2", "1E00B3RBWM25"])
def test_normalize_isin_rejects_malformed_or_miscalculated_isins(isin: str) -> None:
    with pytest.raises(ValidationError):
        normalize_isin(isin)


def test_resolve_prefers_user_then_community_then_provider(tmp_path: Path) -> None:
    store = _store(tmp_path, {"VWRL|LSE": VWRL})

    assert store.resolve(1, "vwrl", "lse", APPLE).source is IsinSource.COMMUNITY
    store.set_override(1, "VWRL", "LSE", APPLE)
    assert store.resolve(1, "VWRL", "LSE", "").isin == APPLE
    assert store.resolve(1, "VWRL", "LSE", "").source is IsinSource.USER
    assert store.resolve(2, "VWRL", "LSE", "").source is IsinSource.COMMUNITY
    assert store.resolve(1, "AAPL", "NMS", APPLE).source is IsinSource.PROVIDER
    assert store.resolve(1, "AAPL", "NMS", "") is None


def test_community_entry_without_exchange_matches_any_exchange(tmp_path: Path) -> None:
    store = _store(tmp_path, {"VWRL|": VWRL})

    assert store.resolve(1, "VWRL", "LSE").isin == VWRL


def test_clear_override_reports_whether_there_was_one(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.set_override(1, "VWRL", "LSE", VWRL)

    assert store.clear_override(1, "VWRL", "LSE") is True
    assert store.clear_override(1, "VWRL", "LSE") is False


def test_failed_refresh_keeps_the_stored_list(tmp_path: Path) -> None:
    community = CommunityIsinList(
        tmp_path / "cache.json", url="https://127.0.0.1:9/none.json", seed_path=tmp_path / "x"
    )

    assert community.refresh() is False
    assert community.lookup("VWRL", "LSE") is None


def test_report_url_names_the_holding(tmp_path: Path) -> None:
    url = report_url("VWRL", "Vanguard | FTSE", "LSE", "ETF", "yahoo_finance")

    assert "title=%5BISIN%5D+VWRL.LSE%3A+missing+ISIN" in url
    assert "labels=isin-missing" in url
    assert "Vanguard+%2F+FTSE" in url


def test_report_url_with_an_isin_marks_it_unverified(tmp_path: Path) -> None:
    store = _store(tmp_path)

    url = store.report_url("VWRL", "Vanguard", "LSE", "ETF", "yahoo_finance", VWRL.lower())

    assert VWRL in url
    assert "not+been+verified" in url
    with pytest.raises(ValidationError):
        store.report_url("VWRL", isin="not-an-isin")


# --- more of normalize_isin, the store and the report -------------------------------------------

BAD_CHECKSUM = "US0378331006"


@pytest.mark.parametrize(
    "valid",
    [VWRL, APPLE, "GB0002634946", "DE000BAY0017", "US5949181045", "AU0000XVGZA3"],
)
def test_normalize_isin_accepts_well_known_isins(valid: str) -> None:
    assert normalize_isin(valid) == valid


@pytest.mark.parametrize(
    "isin",
    [
        BAD_CHECKSUM,
        "us037833100",
        "US03783310055",
        "US0378331 05",
        "U10378331005",
        "US0378331-05",
        "US037833100A",
        " ",
        "ÄÖ0378331005",
    ],
)
def test_normalize_isin_refuses_bad_values(isin: str) -> None:
    with pytest.raises(ValidationError, match="valid 12-character ISIN"):
        normalize_isin(isin)


def test_normalize_isin_strips_and_upper_cases() -> None:
    assert normalize_isin("\t us0378331005\n") == APPLE


def test_the_checksum_catches_every_single_digit_typo() -> None:
    for position in range(2, 11):
        for replacement in "0123456789":
            if replacement == APPLE[position]:
                continue
            typo = APPLE[:position] + replacement + APPLE[position + 1 :]
            with pytest.raises(ValidationError):
                normalize_isin(typo)


def test_constants_come_from_the_configuration() -> None:
    assert isin_module.ISSUES_URL == "https://github.com/coldsofttech/equiCast/issues/new"
    assert isin_module.ISSUE_LABEL == "isin-missing"
    assert (MAX_TICKER_LENGTH, MAX_EXCHANGE_LENGTH) == (20, 20)


def test_sources_are_strings() -> None:
    assert [source.value for source in IsinSource] == ["user", "community", "provider"]
    assert IsinSource.USER == "user"


def test_a_resolved_isin_is_immutable() -> None:
    import dataclasses

    resolved = ResolvedIsin(VWRL, IsinSource.USER)
    with pytest.raises(dataclasses.FrozenInstanceError):
        resolved.isin = APPLE  # type: ignore[misc]


def test_resolve_cleans_the_ticker_and_exchange(tmp_path: Path) -> None:
    store = _store(tmp_path, {"VWRL|LSE": VWRL})
    assert store.resolve(1, "  vwrl  ", "  lse ") == ResolvedIsin(VWRL, IsinSource.COMMUNITY)


def test_resolve_returns_the_provider_isin_as_given(tmp_path: Path) -> None:
    resolved = _store(tmp_path).resolve(1, "AAPL", "NMS", APPLE)
    assert resolved == ResolvedIsin(APPLE, IsinSource.PROVIDER)


def test_resolve_finds_nothing_without_any_source(tmp_path: Path) -> None:
    assert _store(tmp_path).resolve(1, "AAPL") is None


@pytest.mark.parametrize("ticker", ["", "   ", "T" * (MAX_TICKER_LENGTH + 1)])
def test_resolve_refuses_a_bad_ticker(tmp_path: Path, ticker: str) -> None:
    with pytest.raises(ValidationError, match="ticker must be between 1 and 20"):
        _store(tmp_path).resolve(1, ticker)


def test_resolve_refuses_a_long_exchange(tmp_path: Path) -> None:
    with pytest.raises(ValidationError, match="exchange must be at most 20"):
        _store(tmp_path).resolve(1, "VWRL", "E" * (MAX_EXCHANGE_LENGTH + 1))


def test_values_of_exactly_the_limit_are_accepted(tmp_path: Path) -> None:
    store = _store(tmp_path)
    assert store.resolve(1, "T" * MAX_TICKER_LENGTH, "E" * MAX_EXCHANGE_LENGTH) is None


def test_an_override_for_an_exchange_does_not_apply_to_another(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.set_override(1, "VWRL", "LSE", VWRL)
    assert store.resolve(1, "VWRL", "AMS") is None
    assert store.resolve(1, "VWRL") is None


def test_an_override_without_an_exchange_is_its_own_entry(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.set_override(1, "VWRL", "", VWRL)
    assert store.resolve(1, "VWRL").isin == VWRL  # type: ignore[union-attr]
    assert store.resolve(1, "VWRL", "LSE") is None


def test_the_user_override_beats_the_community_for_that_user_only(tmp_path: Path) -> None:
    store = _store(tmp_path, {"VWRL|LSE": VWRL})
    store.set_override(1, "VWRL", "LSE", APPLE)
    assert store.resolve(1, "VWRL", "LSE") == ResolvedIsin(APPLE, IsinSource.USER)
    assert store.resolve(2, "VWRL", "LSE") == ResolvedIsin(VWRL, IsinSource.COMMUNITY)


def test_set_override_returns_the_normalized_isin(tmp_path: Path) -> None:
    assert _store(tmp_path).set_override(1, "VWRL", "LSE", f" {VWRL.lower()} ") == VWRL


def test_set_override_replaces_an_earlier_one(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.set_override(1, "VWRL", "LSE", VWRL)
    store.set_override(1, "VWRL", "LSE", APPLE)
    assert store.resolve(1, "VWRL", "LSE") == ResolvedIsin(APPLE, IsinSource.USER)


def test_set_override_cleans_the_key(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.set_override(1, " VWRL ", " LSE ", VWRL)
    assert store.resolve(1, "VWRL", "LSE") == ResolvedIsin(VWRL, IsinSource.USER)


def test_set_override_refuses_a_bad_isin_and_stores_nothing(tmp_path: Path) -> None:
    store = _store(tmp_path)
    with pytest.raises(ValidationError):
        store.set_override(1, "VWRL", "LSE", BAD_CHECKSUM)
    assert store.resolve(1, "VWRL", "LSE") is None


@pytest.mark.parametrize(
    ("ticker", "exchange"), [("", "LSE"), ("T" * 21, "LSE"), ("VWRL", "E" * 21)]
)
def test_set_override_refuses_a_bad_key(tmp_path: Path, ticker: str, exchange: str) -> None:
    with pytest.raises(ValidationError):
        _store(tmp_path).set_override(1, ticker, exchange, VWRL)


def test_clear_override_removes_only_that_users_entry(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.set_override(1, "VWRL", "LSE", VWRL)
    store.set_override(2, "VWRL", "LSE", APPLE)
    assert store.clear_override(1, "VWRL", "LSE") is True
    assert store.resolve(1, "VWRL", "LSE") is None
    assert store.resolve(2, "VWRL", "LSE") == ResolvedIsin(APPLE, IsinSource.USER)


def test_clear_override_without_an_exchange(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.set_override(1, "VWRL", "", VWRL)
    assert store.clear_override(1, "VWRL") is True
    assert store.clear_override(1, "VWRL") is False


def test_clear_override_refuses_an_empty_ticker(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        _store(tmp_path).clear_override(1, " ")


def test_overrides_are_kept_in_the_database_file(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.set_override(1, "VWRL", "LSE", VWRL)
    again = IsinStore(
        tmp_path / "test.db", CommunityIsinList(tmp_path / "c.json", seed_path=tmp_path / "x")
    )
    assert again.resolve(1, "VWRL", "LSE") == ResolvedIsin(VWRL, IsinSource.USER)


def test_the_default_community_list_is_used_when_none_is_given(tmp_path: Path) -> None:
    store = IsinStore(tmp_path / "test.db")
    assert isinstance(store._community, CommunityIsinList)


def test_refresh_community_reports_the_result_of_the_list(tmp_path: Path) -> None:
    class Fake(CommunityIsinList):
        def __init__(self) -> None:
            self.calls = 0

        def refresh(self) -> bool:
            self.calls += 1
            return True

    fake = Fake()
    store = IsinStore(tmp_path / "test.db", fake)
    assert store.refresh_community() is True
    assert fake.calls == 1


# --- report_url ---------------------------------------------------------------------------------


def _query(url: str) -> dict[str, str]:
    from urllib.parse import parse_qsl, urlparse

    return dict(parse_qsl(urlparse(url).query))


def test_report_url_points_at_the_issue_form() -> None:
    assert report_url("VWRL").startswith("https://github.com/coldsofttech/equiCast/issues/new?")


def test_report_url_title_with_and_without_an_exchange() -> None:
    assert _query(report_url("VWRL", exchange="LSE"))["title"] == "[ISIN] VWRL.LSE: missing ISIN"
    assert _query(report_url("VWRL"))["title"] == "[ISIN] VWRL: missing ISIN"


def test_report_url_carries_the_label() -> None:
    assert _query(report_url("VWRL"))["labels"] == "isin-missing"


def test_report_url_body_lists_the_holding() -> None:
    body = _query(report_url("VWRL", "Vanguard FTSE", "LSE", "ETF", "yahoo_finance"))["body"]
    for expected in (
        "| Ticker | VWRL |",
        "| Name | Vanguard FTSE |",
        "| Exchange | LSE |",
        "| Instrument type | ETF |",
        "| Market provider | yahoo_finance |",
        "| ISIN (if known) | - |",
    ):
        assert expected in body


def test_report_url_body_uses_a_dash_for_blank_values() -> None:
    body = _query(report_url("VWRL"))["body"]
    assert "| Name | - |" in body
    assert "| Exchange | - |" in body


def test_report_url_body_cleans_pipes_and_spaces() -> None:
    body = _query(report_url("VWRL", "Van | guard \n  FTSE"))["body"]
    assert "| Name | Van / guard FTSE |" in body


def test_report_url_without_an_isin_does_not_mention_verification() -> None:
    assert "not been verified" not in _query(report_url("VWRL"))["body"]


def test_report_url_body_with_an_isin_says_it_is_unverified() -> None:
    body = _query(report_url("VWRL", isin=VWRL))["body"]
    assert f"| ISIN (if known) | {VWRL} |" in body
    assert "has not been verified" in body


def test_report_url_ends_with_the_maintainer_hint() -> None:
    assert _query(report_url("VWRL"))["body"].endswith("to use another.")


def test_report_url_cleans_the_ticker_and_exchange() -> None:
    assert (
        _query(report_url(" VWRL ", exchange=" LSE "))["title"] == "[ISIN] VWRL.LSE: missing ISIN"
    )


@pytest.mark.parametrize(("ticker", "exchange"), [("", ""), ("T" * 21, ""), ("VWRL", "E" * 21)])
def test_report_url_refuses_a_bad_key(ticker: str, exchange: str) -> None:
    with pytest.raises(ValidationError):
        report_url(ticker, exchange=exchange)


def test_report_url_is_a_single_line_without_raw_specials() -> None:
    url = report_url("VWRL", "a&b=c#d")
    assert "\n" not in url
    assert url.count("#") == 0
    assert _query(url)["body"].count("a&b=c#d") == 1


def test_store_report_url_normalizes_the_isin(tmp_path: Path) -> None:
    body = _query(_store(tmp_path).report_url("VWRL", isin=f" {VWRL.lower()} "))["body"]
    assert f"| ISIN (if known) | {VWRL} |" in body


def test_store_report_url_without_an_isin(tmp_path: Path) -> None:
    body = _query(_store(tmp_path).report_url("VWRL", "Vanguard", "LSE", "ETF", "yahoo"))["body"]
    assert "| ISIN (if known) | - |" in body
