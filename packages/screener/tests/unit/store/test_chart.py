import pytest

from equicast_screener._store._chart import _decode_chart, _encode_chart

YEAR = [100 + 20 * ((week * 7) % 13) / 13 + week * 0.3 for week in range(52)]


def test_a_year_of_weekly_closes_takes_about_a_hundred_bytes() -> None:
    assert len(_encode_chart(YEAR)) == 8 + 2 * 52
    assert len(",".join(f"{value:.6g}" for value in YEAR)) > 3 * len(_encode_chart(YEAR))


def test_the_shape_and_the_ends_come_back() -> None:
    back = _decode_chart(_encode_chart(YEAR))

    assert len(back) == len(YEAR)
    assert back == pytest.approx(YEAR, abs=(max(YEAR) - min(YEAR)) / 65535 + 1e-4)
    assert (min(back), max(back)) == pytest.approx((min(YEAR), max(YEAR)), rel=1e-6)
    assert back[0] == pytest.approx(YEAR[0], abs=1e-3)
    assert back[-1] == pytest.approx(YEAR[-1], abs=1e-3)


def test_rising_and_falling_stay_so_against_the_first_value() -> None:
    back = _decode_chart(_encode_chart(YEAR))

    assert [value > back[0] for value in back[1:]] == [value > YEAR[0] for value in YEAR[1:]]


def test_a_flat_chart_stays_flat() -> None:
    assert _decode_chart(_encode_chart([5.0, 5.0, 5.0])) == (5.0, 5.0, 5.0)


def test_a_single_close() -> None:
    assert _decode_chart(_encode_chart([7.5])) == (7.5,)


def test_no_closes_are_stored_as_nothing_and_read_as_nothing() -> None:
    assert _encode_chart([]) == b""
    assert _decode_chart(b"") == ()
    assert _decode_chart(None) == ()


@pytest.mark.parametrize("data", [b"abc", b"\x00" * 9, b"\x00" * 8])
def test_unreadable_bytes_read_as_no_chart(data: bytes) -> None:
    assert _decode_chart(data) == ()
