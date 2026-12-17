"""Resolving broker tickers, saving the choices and managing them afterwards."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from equicast import (
    TickerMapper,
    UnknownTickerMappingError,
    ValidationError,
)
from equicast.imports._ticker_mapping import ImportInstrument


@pytest.fixture
def mapper(client: Any, db_path: Path) -> TickerMapper:
    return TickerMapper(db_path)


@pytest.fixture
def user_id(session: Any) -> int:
    return int(session.user.id)


def _search(isin: str) -> list[str]:
    return {"GB00BH4HKS39": ["VOD.L", "VOD"], "US0378331005": ["AAPL"]}.get(isin, [])


def test_tickers_resolve_by_isin_then_by_guess(mapper: TickerMapper, user_id: int) -> None:
    found = mapper.resolve(
        user_id,
        "trading212",
        [
            ("VOD", "GB00BH4HKS39", "GBP"),
            ("AAPL", None, "USD"),
            ("VUSA", None, "GBP"),
            ("XYZ", None, None),
        ],
        search=_search,
    )

    assert [(i.symbol, i.match) for i in found] == [
        ("VOD.L", "isin"),
        ("AAPL", "ticker"),
        ("VUSA.L", "ticker"),
        (None, "none"),
    ]


def test_a_failing_isin_lookup_falls_back_to_the_guess(mapper: TickerMapper, user_id: int) -> None:
    def broken(isin: str) -> list[str]:
        raise OSError("offline")

    (found,) = mapper.resolve(user_id, "t212", [("VUSA", "IE00B3XXRP09", "GBP")], search=broken)

    assert (found.symbol, found.match) == ("VUSA.L", "ticker")


def test_a_saved_mapping_wins_next_time_and_is_per_source(
    mapper: TickerMapper, user_id: int
) -> None:
    chosen = ImportInstrument("VOD", "GB00BH4HKS39", "GBP", "VOD.XX", "manual")
    mapper.save(user_id, "trading212", [chosen])

    again = mapper.resolve(user_id, "trading212", [("vod", "gb00bh4hks39", "GBP")], search=_search)
    other = mapper.resolve(user_id, "generic", [("VOD", "GB00BH4HKS39", "GBP")], search=_search)

    assert (again[0].symbol, again[0].match) == ("VOD.XX", "saved")
    assert other[0].match == "isin"


def test_without_suggestions_a_ticker_stands_for_itself(mapper: TickerMapper, user_id: int) -> None:
    (found,) = mapper.resolve(user_id, "generic", [("ABC.L", None, "GBP")], suggest=False)

    assert (found.symbol, found.match) == ("ABC.L", "ticker")


def test_saved_mappings_can_be_searched_changed_and_deleted(
    mapper: TickerMapper, user_id: int
) -> None:
    mapper.save(
        user_id,
        "trading212",
        [
            ImportInstrument("VOD", None, "GBP", "VOD.L", "manual"),
            ImportInstrument("AAPL", None, "USD", "AAPL", "manual"),
        ],
    )
    rows = mapper.mappings(user_id)
    vod = next(r for r in rows if r.source_ticker == "VOD")

    assert len(rows) == 2
    assert [r.source_ticker for r in mapper.mappings(user_id, "aap")] == ["AAPL"]
    assert mapper.update(user_id, vod.id, " VOD.XX ").symbol == "VOD.XX"
    with pytest.raises(ValidationError):
        mapper.update(user_id, vod.id, "  ")
    mapper.delete(user_id, vod.id)
    assert [r.source_ticker for r in mapper.mappings(user_id)] == ["AAPL"]
    with pytest.raises(UnknownTickerMappingError):
        mapper.delete(user_id, vod.id)


def test_mappings_belong_to_one_user(client: Any, mapper: TickerMapper, user_id: int) -> None:
    mapper.save(user_id, "t212", [ImportInstrument("VOD", None, "GBP", "VOD.L", "manual")])
    mapping = mapper.mappings(user_id)[0]
    other = client.register("bob", "battery staple")

    assert mapper.mappings(other.id) == []
    with pytest.raises(UnknownTickerMappingError):
        mapper.update(other.id, mapping.id, "HACK")
    with pytest.raises(UnknownTickerMappingError):
        mapper.delete(other.id, mapping.id)
