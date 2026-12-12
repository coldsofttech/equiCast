from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import pytest

from equicast.errors import MarketDataError
from equicast.market import AssetAllocation, FundHolding, FundHoldings, SectorWeight
from equicast.market.providers.yfinance._holdings import _load_fund_holdings

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

pd = pytest.importorskip("pandas")
yfinance = pytest.importorskip("yfinance")


class _Data:
    def __init__(
        self,
        rows: Sequence[tuple[str, str, object]] = (),
        sectors: Mapping[str, object] | None = None,
        classes: Mapping[str, object] | None = None,
    ) -> None:
        self.top_holdings = pd.DataFrame(
            [{"Name": name, "Holding Percent": share} for _, name, share in rows],
            index=[symbol for symbol, _, _ in rows],
        )
        self.sector_weightings = sectors or {}
        self.asset_classes = classes or {}


def _answer(monkeypatch: pytest.MonkeyPatch, result: object) -> None:
    class _Ticker:
        def __init__(self, symbol: str) -> None:
            pass

        @property
        def funds_data(self) -> object:
            if isinstance(result, Exception):
                raise result
            return result

    monkeypatch.setattr(yfinance, "Ticker", _Ticker)


def test_weights_are_percentages_largest_first(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [("MSFT", "Microsoft", 0.05), ("AAPL", "Apple", 0.07)]
    _answer(monkeypatch, _Data(rows, {"realestate": 0.02, "technology": 0.4, "energy": 0.0}))
    found = _load_fund_holdings("VOO")
    assert found is not None
    assert found.top_holdings == (
        FundHolding("AAPL", "Apple", 7.0),
        FundHolding("MSFT", "Microsoft", 5.0),
    )
    assert found.sector_weights == (
        SectorWeight("Technology", 40.0),
        SectorWeight("Real Estate", 2.0),
    )
    assert found.as_of == date.today()


def test_a_bond_fund_has_only_an_allocation(monkeypatch: pytest.MonkeyPatch) -> None:
    classes = {"bondPosition": 0.9, "cashPosition": 0.05, "preferredPosition": 0.03}
    classes["otherPosition"] = 0.02
    _answer(monkeypatch, _Data(classes=classes))
    assert _load_fund_holdings("BND") == FundHoldings(
        asset_allocation=AssetAllocation(bonds=90.0, cash=5.0, other=5.0), as_of=date.today()
    )


@pytest.mark.parametrize(
    "result", [_Data(), yfinance.exceptions.YFDataException("No Fund data found.")]
)
def test_no_data_is_none(monkeypatch: pytest.MonkeyPatch, result: object) -> None:
    _answer(monkeypatch, result)
    assert _load_fund_holdings("AAPL") is None


def test_a_failure_is_a_market_data_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _answer(monkeypatch, OSError("offline"))
    with pytest.raises(MarketDataError):
        _load_fund_holdings("VOO")


def test_fund_sectors_use_the_stock_sector_labels() -> None:
    from equicast.market._settings import _FUND_SECTORS
    from equicast.market.providers.yfinance._holdings import _sector_weights

    found = {sector.sector for sector in _sector_weights(dict.fromkeys(_FUND_SECTORS, 0.1))}
    assert found == set(_FUND_SECTORS.values())
    assert {"Real Estate", "Consumer Cyclical", "Financial Services"} <= found


def test_an_unknown_sector_is_kept_and_logged_once(caplog: pytest.LogCaptureFixture) -> None:
    from equicast.market.providers.yfinance import _holdings

    _holdings._UNKNOWN_SECTORS.discard("space_mining")
    with caplog.at_level("WARNING", logger="equicast.market"):
        first = _holdings._sector_weights({"space_mining": 0.2})
        _holdings._sector_weights({"space_mining": 0.3})
    assert [sector.sector for sector in first] == ["Space Mining"]
    assert len([r for r in caplog.records if "space_mining" in r.getMessage()]) == 1
