from datetime import date

from equicast_market._models import Dividend


def test_dividend_holds_date_and_amount() -> None:
    dividend = Dividend(date(2026, 3, 1), 0.25)
    assert dividend.date == date(2026, 3, 1)
    assert dividend.amount == 0.25
