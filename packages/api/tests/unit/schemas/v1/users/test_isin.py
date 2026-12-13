import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1._users._isin import (
    CommunityRefreshResponse,
    IsinOverride,
    IsinResponse,
)


def test_an_unknown_isin_is_all_none() -> None:
    assert IsinResponse().model_dump() == {"isin": None, "source": None, "report_url": None}


def test_a_known_isin() -> None:
    body = IsinResponse(isin="IE00B3RBWM25", source="community")
    assert (body.isin, body.source, body.report_url) == ("IE00B3RBWM25", "community", None)


def test_the_response_limits_the_isin_and_the_link() -> None:
    IsinResponse(isin="I" * 12, report_url="u" * 8000)
    with pytest.raises(ValidationError):
        IsinResponse(isin="I" * 13)
    with pytest.raises(ValidationError):
        IsinResponse(report_url="u" * 8001)


def test_an_override_needs_only_an_isin() -> None:
    body = IsinOverride(isin="IE00B3RBWM25")
    assert body.model_dump() == {
        "isin": "IE00B3RBWM25",
        "exchange": "",
        "report": False,
        "name": "",
        "instrument_type": "",
    }


def test_an_override_without_an_isin_is_refused() -> None:
    with pytest.raises(ValidationError):
        IsinOverride()  # type: ignore[call-arg]


@pytest.mark.parametrize(
    ("field", "limit"), [("isin", 12), ("exchange", 20), ("name", 200), ("instrument_type", 50)]
)
def test_an_override_is_limited(field: str, limit: int) -> None:
    IsinOverride(**{"isin": "I", field: "x" * limit})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        IsinOverride(**{"isin": "I", field: "x" * (limit + 1)})  # type: ignore[arg-type]


def test_the_refresh_response() -> None:
    assert CommunityRefreshResponse(updated=True).updated is True
    with pytest.raises(ValidationError):
        CommunityRefreshResponse()  # type: ignore[call-arg]
