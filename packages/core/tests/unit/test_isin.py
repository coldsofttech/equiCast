from __future__ import annotations

import json
from pathlib import Path

import pytest

from equicast import IsinSource, IsinStore, ResolvedIsin, ValidationError
from equicast.community._isin import CommunityIsinList
from equicast.market._isin import _normalize_isin, report_url

VWRL = "IE00B3RBWM25"
APPLE = "US0378331005"


def _store(tmp_path: Path, overrides: dict[str, str] | None = None) -> IsinStore:
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps({"version": 1, "overrides": overrides or {}}), encoding="utf-8")
    community = CommunityIsinList(tmp_path / "cache.json", seed_path=seed)
    return IsinStore(tmp_path / "test.db", community)


def test_normalize_isin_accepts_a_valid_isin_in_any_case() -> None:
    assert _normalize_isin(f" {VWRL.lower()} ") == VWRL


@pytest.mark.parametrize("isin", ["", "IE00B3RBWM26", "IE00B3RBWM2", "1E00B3RBWM25"])
def test_normalize_isin_rejects_malformed_or_miscalculated_isins(isin: str) -> None:
    with pytest.raises(ValidationError):
        _normalize_isin(isin)


def _found(store: IsinStore, *args: object) -> ResolvedIsin:
    result = store.resolve(*args)  # type: ignore[arg-type]
    assert result is not None
    return result


def test_resolve_prefers_user_then_community_then_provider(tmp_path: Path) -> None:
    store = _store(tmp_path, {"VWRL|LSE": VWRL})

    assert _found(store, 1, "vwrl", "lse", APPLE).source is IsinSource.COMMUNITY
    store.set_override(1, "VWRL", "LSE", APPLE)
    assert _found(store, 1, "VWRL", "LSE", "").isin == APPLE
    assert _found(store, 1, "VWRL", "LSE", "").source is IsinSource.USER
    assert _found(store, 2, "VWRL", "LSE", "").source is IsinSource.COMMUNITY
    assert _found(store, 1, "AAPL", "NMS", APPLE).source is IsinSource.PROVIDER
    assert store.resolve(1, "AAPL", "NMS", "") is None


def test_community_entry_without_exchange_matches_any_exchange(tmp_path: Path) -> None:
    store = _store(tmp_path, {"VWRL|": VWRL})

    assert _found(store, 1, "VWRL", "LSE").isin == VWRL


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
