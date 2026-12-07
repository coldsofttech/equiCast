import dataclasses

import pytest

from equicast_market._models import Snapshot


def test_snapshot_requires_symbol() -> None:
    with pytest.raises(TypeError):
        Snapshot()  # type: ignore[call-arg]


def test_snapshot_defaults() -> None:
    snapshot = Snapshot("AAPL")
    assert snapshot.symbol == "AAPL"
    for field in ("name", "exchange", "currency", "sector", "industry"):
        assert getattr(snapshot, field) == ""
    for field in (
        "price",
        "change_percent",
        "market_cap",
        "pe_ratio",
        "dividend_yield",
        "average_volume",
    ):
        assert getattr(snapshot, field) is None


def test_snapshot_positional_order() -> None:
    snapshot = Snapshot("AAPL", "Apple Inc.", "NMS", "USD", 200.0, 1.0)
    assert (snapshot.name, snapshot.exchange, snapshot.currency) == ("Apple Inc.", "NMS", "USD")
    assert (snapshot.price, snapshot.change_percent) == (200.0, 1.0)


def test_snapshot_is_immutable_and_hashable() -> None:
    snapshot = Snapshot("AAPL", price=1.0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        snapshot.price = 2.0  # type: ignore[misc]
    assert hash(snapshot) == hash(Snapshot("AAPL", price=1.0))
