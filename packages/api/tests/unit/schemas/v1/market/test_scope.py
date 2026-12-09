import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    ScopeFieldResponse,
    ScopeImpactResponse,
    ScopeOptionsResponse,
    ScopeRequest,
    ScopeResponse,
    ScopeRuleModel,
    ScopeValueResponse,
)


def test_a_request_defaults_to_selected_with_no_rules_and_no_limit() -> None:
    assert ScopeRequest().model_dump() == {
        "everything": False,
        "rules": [],
        "limit": None,
        "growth_years": 1,
    }


def test_a_rule_names_a_known_field_and_at_least_one_value() -> None:
    assert ScopeRuleModel(field="tickers", values=["AAPL"]).values == ["AAPL"]
    with pytest.raises(ValidationError):
        ScopeRuleModel(field="colour", values=["red"])  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        ScopeRuleModel(field="region", values=[])


def test_a_value_has_a_maximum_length() -> None:
    with pytest.raises(ValidationError):
        ScopeRuleModel(field="region", values=["x" * 101])


@pytest.mark.parametrize("limit", [0, -1, 1_000_001])
def test_the_limit_is_kept_in_range(limit: int) -> None:
    with pytest.raises(ValidationError):
        ScopeRequest(limit=limit)


def test_a_response_says_whether_the_user_chose_it() -> None:
    assert ScopeResponse(saved=True).saved is True


def test_the_options_and_the_impact_are_plain_counts() -> None:
    options = ScopeOptionsResponse(
        total=4,
        details_ready=False,
        fields=[
            ScopeFieldResponse(field="region", values=[ScopeValueResponse(value="us", count=3)])
        ],
    )
    impact = ScopeImpactResponse(total=4, in_scope=3, to_download=2, seconds=1)

    assert options.fields[0].values[0].count == 3
    assert impact.model_dump() == {"total": 4, "in_scope": 3, "to_download": 2, "seconds": 1}
