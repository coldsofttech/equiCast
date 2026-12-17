"""The exchange rates queued with a portfolio's history."""

from types import SimpleNamespace

from equicast_api._routers._v1._users._accounts._prefetch_history import _get_history_queue


class Prefetch:
    def __init__(self) -> None:
        self.asked: list[tuple[str, list[str]]] = []

    def request(self, scope: str, symbols: list[str], fetch: object) -> int:
        self.asked.append((scope, list(symbols)))
        return len(self.asked[-1][1])


def _queue(currencies: dict[str, str | None], base: str = "GBP") -> Prefetch:
    prefetch = Prefetch()
    valuer = SimpleNamespace(currency=base, quoted_currency=currencies.get)
    queue = _get_history_queue(prefetch, SimpleNamespace(history=print), "guid", valuer)  # type: ignore[arg-type]
    queue(list(currencies))
    return prefetch


def test_a_foreign_holding_queues_its_exchange_rate_too() -> None:
    assert _queue({"AAPL": "USD"}).asked == [("guid", ["AAPL", "USDGBP=X"])]


def test_each_rate_is_queued_once() -> None:
    asked = _queue({"AAPL": "USD", "KO": "USD", "SAP.DE": "EUR"}).asked
    assert asked[0][1][3:] == ["EURGBP=X", "USDGBP=X"]


def test_pence_and_the_users_own_currency_need_no_rate() -> None:
    assert _queue({"VOD.L": "GBp", "ULVR.L": "GBP"}).asked[0][1] == ["VOD.L", "ULVR.L"]


def test_a_symbol_with_no_known_currency_needs_no_rate() -> None:
    assert _queue({"X": None}).asked[0][1] == ["X"]
