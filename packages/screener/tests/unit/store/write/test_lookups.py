import pytest
from sqlalchemy.orm import Session

from equicast_screener.db.models import InstrumentTable
from equicast_screener.models import Lookup
from equicast_screener.store.chart import decode_chart, encode_chart
from equicast_screener.store.write.lookups import (
    has_pending_lookups,
    lookups_due,
    set_cagr,
    set_fund_facts,
    set_website,
    shorten_growth,
)

from ..conftest import instrument


def _row(session: Session, symbol: str) -> InstrumentTable:
    session.expire_all()
    row = session.get(InstrumentTable, symbol)
    assert row is not None
    return row


def _stocked(session: Session) -> Session:
    session.add_all(
        [
            instrument("A", market_cap_usd=5.0, profiled_at=None, cagr_at=None),
            instrument(
                "B", market_cap_usd=7.0, profiled_at=100.0, cagr_at=100.0, chart=encode_chart([1.0])
            ),
            instrument(
                "C", market_cap_usd=9.0, profiled_at=10.0, cagr_at=100.0, chart=encode_chart([1.0])
            ),
            instrument("D", type="CRYPTOCURRENCY", cagr_at=None),
            instrument("E", price=None, profiled_at=None, cagr_at=None),
        ]
    )
    session.commit()
    return session


def test_due_lookups_are_those_never_done_or_stale(session: Session) -> None:
    due = lookups_due(_stocked(session), website_before=50.0, growth_before=50.0)

    assert [item.symbol for item in due] == ["C", "A", "D"]


def test_each_lookup_says_what_is_missing(session: Session) -> None:
    due = {item.symbol: item for item in lookups_due(_stocked(session), 50.0, 50.0)}

    assert due["A"] == Lookup("A", website=True, growth=True, sized=True)
    assert due["C"] == Lookup("C", website=True, growth=False, sized=True)
    assert due["D"] == Lookup("D", website=False, growth=True, sized=False)


def test_securities_without_figures_are_not_looked_up(session: Session) -> None:
    assert "E" not in {item.symbol for item in lookups_due(_stocked(session), 50.0, 50.0)}


def test_a_missing_trend_makes_growth_due(session: Session) -> None:
    session.add(instrument("T", profiled_at=100.0, cagr_at=100.0, chart=None))
    session.commit()

    due = lookups_due(session, 50.0, 50.0)

    assert due == [Lookup("T", website=False, growth=True, sized=False)]


def test_nothing_is_due_in_an_empty_store(session: Session) -> None:
    assert lookups_due(session, 50.0, 50.0) == []


def test_pending_lookups_exist_for_a_priced_security_never_looked_up(session: Session) -> None:
    session.add(instrument("A", cagr_at=None))
    session.commit()

    assert has_pending_lookups(session) is True


def test_no_pending_lookups_when_everything_was_looked_up(session: Session) -> None:
    session.add(instrument("A", cagr_at=1.0, chart=encode_chart([1.0]), profiled_at=1.0))
    session.commit()

    assert has_pending_lookups(session) is False


def test_a_website_type_never_profiled_is_pending(session: Session) -> None:
    session.add(instrument("A", cagr_at=1.0, chart=encode_chart([1.0]), profiled_at=None))
    session.commit()

    assert has_pending_lookups(session) is True


def test_a_type_without_websites_is_not_pending_for_its_profile(session: Session) -> None:
    session.add(
        instrument(
            "A", type="CRYPTOCURRENCY", cagr_at=1.0, chart=encode_chart([1.0]), profiled_at=None
        )
    )
    session.commit()

    assert has_pending_lookups(session) is False


def test_securities_without_figures_are_never_pending(session: Session) -> None:
    session.add(instrument("A", price=None, cagr_at=None))
    session.commit()

    assert has_pending_lookups(session) is False


def test_set_website_stores_the_site_and_when(session: Session) -> None:
    session.add(instrument("A"))
    session.commit()

    set_website(session, "A", "https://a.example", 50.0)

    row = _row(session, "A")
    assert (row.website, row.profiled_at) == ("https://a.example", 50.0)


def test_set_website_keeps_the_stored_site_when_there_is_none(session: Session) -> None:
    session.add(instrument("A", website="https://old.example"))
    session.commit()

    set_website(session, "A", "", 50.0)

    row = _row(session, "A")
    assert (row.website, row.profiled_at) == ("https://old.example", 50.0)


def test_set_cagr_stores_growth_and_the_trend_oldest_first(session: Session) -> None:
    session.add(instrument("A"))
    session.commit()

    set_cagr(session, "A", 12.5, 60.0, trend=[1.0, 2.5, 1.234567])

    row = _row(session, "A")
    assert (row.cagr, row.cagr_at) == (12.5, 60.0)
    assert row.chart == encode_chart([1.0, 2.5, 1.234567])
    assert decode_chart(row.chart) == pytest.approx((1.0, 2.5, 1.234567), abs=1e-4)


def test_set_cagr_without_history_stores_an_empty_trend(session: Session) -> None:
    session.add(instrument("A", cagr=3.0))
    session.commit()

    set_cagr(session, "A", None, 60.0)

    row = _row(session, "A")
    assert (row.cagr, row.cagr_at, row.chart) == (None, 60.0, b"")


def test_lookups_due_wants_growth_again_when_it_reaches_back_too_few_years(
    session: Session,
) -> None:
    session.add_all(
        [
            instrument(
                "A", profiled_at=100.0, cagr_at=100.0, cagr_years=1, chart=encode_chart([1.0])
            ),
            instrument(
                "B", profiled_at=100.0, cagr_at=100.0, cagr_years=3, chart=encode_chart([1.0])
            ),
        ]
    )
    session.commit()

    assert [item.symbol for item in lookups_due(session, 0.0, 0.0, growth_years=3)] == ["A"]
    assert lookups_due(session, 0.0, 0.0, growth_years=1) == []


def test_set_cagr_remembers_how_many_years_it_reaches_back(session: Session) -> None:
    session.add(instrument("A"))
    session.commit()

    set_cagr(session, "A", 5.0, 60.0, [1.0, 2.0], years=4)

    assert _row(session, "A").cagr_years == 4


def test_shorten_growth_works_out_growth_from_the_kept_weeks(session: Session) -> None:
    weeks = [100.0 * 1.1 ** (week / 52) for week in range(52 * 3 + 1)]
    session.add_all(
        [
            instrument("A", cagr=9.0, cagr_at=1.0, cagr_years=3, chart=encode_chart(weeks)),
            instrument("B", cagr=2.0, cagr_at=1.0, cagr_years=1, chart=encode_chart([1.0])),
        ]
    )
    session.commit()

    shorten_growth(session, 1)

    first, second = _row(session, "A"), _row(session, "B")
    assert first.cagr_years == 1
    assert first.cagr == pytest.approx(10.0, abs=0.1)
    assert len(decode_chart(first.chart)) == 53
    assert (second.cagr, second.cagr_years) == (2.0, 1)


def test_a_stock_is_due_for_its_beta_until_looked_up(session: Session) -> None:
    session.add(
        instrument("S", profiled_at=100.0, cagr_at=100.0, chart=encode_chart([1.0]), fund_at=None)
    )
    session.commit()

    assert [item.fund for item in lookups_due(session, 50.0, 50.0)] == [True]
    set_fund_facts(session, "S", "", "", None, None, 200.0, beta=1.3)
    session.commit()

    assert lookups_due(session, 50.0, 50.0) == []
    assert _row(session, "S").beta == 1.3
